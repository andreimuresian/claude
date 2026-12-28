"""
Offline check of the generated history - no CST needed.

It replays the VBA blocks the way CST would (bricks, translate/mirror with
copies and repetitions, local WCS moves, Boolean add/insert, material changes,
groups, ports) on axis-aligned boxes, then checks:
  * every solid a block refers to exists when that block runs;
  * no two simulated solids overlap;
  * port points sit on the edges of their port sheets;
  * a few design-rule sanity checks.

Usage:  python check.py          (prints a report, writes generated_history.txt)
"""
import math
import os
import re
import sys

from expr import ev, evaluate_all
import params as P

_ARG = re.compile(r'"([^"]*)"|([^,\s]+)')


def _args(s):
    return [m.group(1) if m.group(1) is not None else m.group(2) for m in _ARG.finditer(s or "")]


def _sub(a, b):
    """Box a minus box b -> list of boxes. Box = [x0,x1,y0,y1,z0,z1]."""
    for i in range(3):
        if a[2 * i + 1] <= b[2 * i] or b[2 * i + 1] <= a[2 * i]:
            return [a]
    out, r = [], list(a)
    for i in range(3):
        if r[2 * i] < b[2 * i]:
            p = list(r); p[2 * i + 1] = b[2 * i]; out.append(p); r[2 * i] = b[2 * i]
        if r[2 * i + 1] > b[2 * i + 1]:
            p = list(r); p[2 * i] = b[2 * i + 1]; out.append(p); r[2 * i + 1] = b[2 * i + 1]
    return out


def _vol(b):
    return (b[1] - b[0]) * (b[3] - b[2]) * (b[5] - b[4])


def _solid(mat, boxes=None, prisms=None):
    return {"mat": mat, "boxes": boxes or [], "prisms": prisms or [], "holes": set()}


def prism_box(q):
    xs = [p[0] for p in q["poly"]]
    ys = [p[1] for p in q["poly"]]
    return [min(xs), max(xs), min(ys), max(ys), q["z0"], q["z1"]]


def pieces(s):
    """Boxes of a solid plus the bounding boxes of its prisms."""
    return s["boxes"] + [prism_box(q) for q in s["prisms"]]


def _prism_vol(q):
    p = q["poly"]
    a = 0.5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p))))
    return a * abs(q["z1"] - q["z0"])


def _torus_boxes(xc, yc, zc, R, r, h=0.002):
    """Inscribed staircase of a torus with axis y: columns h x h in (x, z), each as wide in y
    as the tube is at the column's worst point."""
    import math
    out = []
    n = int(math.ceil((R + r) / h))
    for i in range(-n, n):
        for k in range(-n, n):
            x0, x1, z0, z1 = i * h, (i + 1) * h, k * h, (k + 1) * h
            cx = [x0, x1]; cz = [z0, z1]
            dmax = max(math.hypot(a, b) for a in cx for b in cz)
            nx = 0.0 if x0 <= 0 <= x1 else min(abs(x0), abs(x1))
            nz = 0.0 if z0 <= 0 <= z1 else min(abs(z0), abs(z1))
            dmin = math.hypot(nx, nz)
            worst = max(abs(dmin - R), abs(dmax - R))
            if dmin <= R <= dmax:
                worst = max(R - dmin, dmax - R)
            if worst < r:
                w = math.sqrt(r * r - worst * worst)
                out.append([xc + x0, xc + x1, yc - w, yc + w, zc + z0, zc + z1])
    return out


def _torus_exact(t):
    """Exact volume (numerical, polar grid) of a torus with axis y minus its cut boxes."""
    if "exact" in t:
        return t["exact"]
    import numpy as np
    xc, yc, zc, R, r = t["c"][0], t["c"][1], t["c"][2], t["R"], t["r"]
    nr, nt = 300, 7200
    rho = R - r + (np.arange(nr) + 0.5) * (2 * r / nr)
    th = (np.arange(nt) + 0.5) * (2 * np.pi / nt)
    P, T = np.meshgrid(rho, th, indexing="ij")
    X, Z = xc + P * np.cos(T), zc + P * np.sin(T)
    W = np.sqrt(np.maximum(r * r - (P - R) ** 2, 0.0))
    keep = np.ones_like(W, dtype=bool)
    for b in t["cuts"]:
        inside = (X > b[0]) & (X < b[1]) & (Z > b[4]) & (Z < b[5])
        full = b[2] <= yc - r and b[3] >= yc + r
        if not full and np.any(inside & (W > 0) & (b[2] < yc + W) & (b[3] > yc - W)):
            raise ValueError("checker: only cuts spanning the whole torus tube in y are supported")
        keep &= ~inside
    t["exact"] = float(np.sum(2 * W * P * keep) * (2 * r / nr) * (2 * np.pi / nt))
    return t["exact"]


def solid_volume(R, name):
    """Volume (mm^3) of a replayed solid: boxes + prisms, minus prisms inserted into it."""
    s = R.S[name]
    v = sum(_vol(b) for b in s["boxes"]) + sum(_prism_vol(q) for q in s["prisms"]) + s.get("vcorr", 0.0)
    v += sum(_torus_exact(t) - sum(_vol(b) for b in t["boxes"]) for t in s.get("tori", []))
    for h in s["holes"]:
        if h in R.S:
            v -= sum(_prism_vol(q) for q in R.S[h]["prisms"])
    return v


def bbox(boxes):
    r = [float("inf"), float("-inf")] * 3
    for b in boxes:
        for i in range(0, 6, 2):
            r[i] = min(r[i], b[i]); r[i + 1] = max(r[i + 1], b[i + 1])
    return r


class Replay:
    def __init__(self, values):
        self.v = values
        self.S = {}                 # name -> {"mat":..., "boxes":[...]}
        self.mats = {"PEC", "Vacuum"}
        self.mats_type = {"PEC": "PEC", "Vacuum": "diel"}
        self.mats_eps = {"PEC": 1.0, "Vacuum": 1.0}
        self.groups = {}
        self.ports = []
        self.boundary = {}
        self.background = {}
        self.mesh_steps = {}        # mesh group -> [nx, ny, nz] (STEPS_PER_DIM)
        self.mesh_global = {}       # global MeshSettings .Set values
        self.steady_db = None
        self.freq = None
        self.errors = []
        self.wcs_on = False
        self.org = [0.0, 0.0, 0.0]
        self.wcs_n = [0.0, 0.0, 1.0]   # local WCS normal (w) and u axis, global coordinates
        self.wcs_u = [1.0, 0.0, 0.0]
        self.wires = []             # CST bond wires: {"name", "p1", "p2" (global), "height", ...}

    def _rotated(self):
        return self.wcs_on and (self.wcs_n != [0.0, 0.0, 1.0] or self.wcs_u != [1.0, 0.0, 0.0])

    def to_global(self, uvw):
        """Local (u, v, w) -> global (x, y, z); v = w x u."""
        if not self.wcs_on:
            return list(uvw)
        n, u = self.wcs_n, self.wcs_u
        v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]
        return [self.org[i] + uvw[0] * u[i] + uvw[1] * v[i] + uvw[2] * n[i] for i in range(3)]

    def e(self, s):
        return ev(s, self.v)

    def o(self):
        return self.org if self.wcs_on else [0.0, 0.0, 0.0]

    def get(self, n):
        if n not in self.S:
            raise KeyError(f'solid "{n}" does not exist')
        return self.S[n]

    def next_name(self, base):
        k = 1
        while f"{base}_{k}" in self.S:
            k += 1
        return f"{base}_{k}"

    # ----------------------------------------------------------- blocks
    def run_block(self, caption, code):
        try:
            self._run(code)
        except Exception as ex:                          # noqa: BLE001
            self.errors.append(f"[{caption}] {ex}")

    def _run(self, code):
        stack = []                                       # nested With blocks
        for raw in code.splitlines():
            t = raw.strip()
            if not t or t.startswith("'"):
                continue
            if re.match(r"^With\s", t, re.I):
                stack.append({"obj": t[5:].strip(), "p": {}})
                continue
            if re.match(r"^End With", t, re.I):
                stack.pop()
                continue
            if stack and t.startswith("."):
                m = re.match(r"^\.(\w+)\s*(.*)$", t)
                self._member(stack[-1], m.group(1), _args(m.group(2)))
                continue
            m = re.match(r"^([\w.]+)\s*(.*)$", t)
            self._statement(m.group(1), _args(m.group(2)))
        if stack:
            raise SyntaxError("unclosed With block")

    def _member(self, blk, meth, a):
        obj, p = blk["obj"], blk["p"]
        if meth in ("Reset", "ResetBackground"):
            blk["p"] = {}
            return
        if meth in ("Create", "Add") and obj != "Wire" and self._rotated():
            raise ValueError("checker: only bond wires may be created in a rotated local WCS")
        if obj == "Wire" and meth == "Add":
            g1 = self.to_global([self.e(x) for x in p["Point1"][:3]])
            g2 = self.to_global([self.e(x) for x in p["Point2"][:3]])
            name = p["Name"][0]
            if any(w["name"] == name for w in self.wires):
                raise ValueError(f"wire {name} already exists")
            if p.get("Material", [""])[0] not in self.mats:
                raise ValueError(f'material {p.get("Material", ["?"])[0]} not defined')
            self.wires.append({"name": name, "folder": p.get("Folder", [""])[0], "p1": g1, "p2": g2,
                               "height": self.e(p["Height"][0]), "radius": self.e(p["Radius"][0]),
                               "rel": self.e(p.get("RelativeCenterPosition", ["0.5"])[0]),
                               "type": p.get("BondWireType", [""])[0], "term": p.get("Termination", [""])[0],
                               "solid": p.get("SolidWireModel", ["False"])[0], "up": list(self.wcs_n) if self.wcs_on else [0.0, 0.0, 1.0],
                               "mat": p["Material"][0]})
        elif obj == "Brick" and meth == "Create":
            o = self.o()
            X = [self.e(x) + o[0] for x in p["Xrange"]]
            Y = [self.e(x) + o[1] for x in p["Yrange"]]
            Z = [self.e(x) + o[2] for x in p["Zrange"]]
            name = f'{p["Component"][0]}:{p["Name"][0]}'
            if name in self.S:
                raise ValueError(f"brick {name} already exists")
            if p["Material"][0] not in self.mats:
                raise ValueError(f'material {p["Material"][0]} not defined')
            if not (X[1] > X[0] and Y[1] > Y[0] and Z[1] >= Z[0]):
                raise ValueError(f"brick {name} has a negative or zero size")
            self.S[name] = _solid(p["Material"][0], [X + Y + Z])
        elif obj == "Extrude" and meth == "Create":
            self._extrude(p)
        elif obj == "Cylinder" and meth == "Create":
            self._cylinder(p)
        elif obj == "Torus" and meth == "Create":
            self._torus(p)
        elif obj == "Port" and meth == "Create":
            self.ports.append({"n": p["PortNumber"][0], "wg": True,
                               "X": [self.e(x) for x in p["Xrange"]], "Y": [self.e(x) for x in p["Yrange"]],
                               "Z": [self.e(x) for x in p["Zrange"]], "ori": p["Orientation"][0]})
        elif obj == "Boundary":
            self.boundary[meth] = a[0]
        elif obj == "Background" and meth.endswith("Space"):
            self.background[meth] = self.e(a[0])
        elif meth == "Set" and obj.startswith(".ItemMeshSettings"):
            grp = re.search(r'"group\$([^"]+)"', obj)
            if grp and a and a[0] == "VolumeRefinementNumSteps":
                self.mesh_steps[grp.group(1)] = [int(float(x)) for x in a[1:4]]
        elif meth == "Set" and obj == "MeshSettings" and len(a) >= 2:
            self.mesh_global[a[0]] = a[1]
        elif obj == "Solver" and meth == "SteadyStateLimit":
            self.steady_db = float(a[0])
        elif meth in ("Point", "LineTo"):
            p.setdefault("_pts", []).append(a)
        elif obj == "Transform" and meth == "Transform":
            self._transform(p, a[1])
        elif obj == "Material" and meth == "Create":
            if "Name" in p:
                n = p["Name"][0]
                self.mats.add(n)
                t = p.get("Type", ["Normal"])[0]
                kappa = self.e(p["Kappa"][0]) if "Kappa" in p else 0.0
                good = "metal" in t.lower() or t == "PEC" or kappa > 1e5   # volume conductor
                self.mats_type[n] = "metal" if good else "diel"
                eps = [self.e(p[k][0]) for k in ("Epsilon", "EpsilonX", "EpsilonY", "EpsilonZ") if k in p]
                self.mats_eps[n] = max(eps) if eps else 1.0
        elif obj == "Solid" and meth == "Insert":
            self._insert(a[0], a[1])
        elif obj == "DiscreteFacePort" and meth == "Create":
            self.ports.append({"n": p["PortNumber"][0],
                               "p1": [float(x) for x in p["SetP1"][1:]],
                               "p2": [float(x) for x in p["SetP2"][1:]]})
        else:
            p[meth] = a

    def _extrude(self, p):
        if p["Mode"][0] != "Pointlist":
            raise ValueError("only Pointlist extrusions are supported by the checker")
        U = [self.e(x) for x in p["Uvector"]]
        V = [self.e(x) for x in p["Vvector"]]
        if U == [0.0, 1.0, 0.0] and V == [0.0, 0.0, 1.0]:
            return self._extrude_plane(p, 1, 2, 0)
        if U == [0.0, 0.0, 1.0] and V == [1.0, 0.0, 0.0]:
            return self._extrude_plane(p, 2, 0, 1)
        if U != [1.0, 0.0, 0.0] or V != [0.0, 1.0, 0.0]:
            raise ValueError("checker supports extrusions with (U, V) = (x, y), (y, z) or (z, x) only")
        o, o0 = self.o(), [self.e(x) for x in p["Origin"]]
        poly = [[self.e(u) + o0[0] + o[0], self.e(v) + o0[1] + o[1]] for u, v in p.get("_pts", [])]
        if len(poly) > 1 and max(abs(poly[0][i] - poly[-1][i]) for i in (0, 1)) < 1e-12:
            poly.pop()
        if len(poly) < 3:
            raise ValueError("extrusion needs at least 3 points")
        area = sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))) / 2
        if abs(area) < 1e-15:
            raise ValueError("extrusion profile has zero area")
        h, z0 = self.e(p["Height"][0]), o0[2] + o[2]
        name = f'{p["Component"][0]}:{p["Name"][0]}'
        if name in self.S:
            raise ValueError(f"solid {name} already exists")
        if p["Material"][0] not in self.mats:
            raise ValueError(f'material {p["Material"][0]} not defined')
        self.S[name] = _solid(p["Material"][0], prisms=[{"poly": poly, "z0": min(z0, z0 + h), "z1": max(z0, z0 + h)}])

    def _extrude_plane(self, p, iu, iv, inn):
        """Profile in the (U, V) plane (axes iu, iv) extruded along +normal (axis inn = U x V):
        pads/tapers (U = y, V = z) and bond wires (U = z, V = x). Drawn as an inscribed
        staircase of boxes in V slices (cut at every vertex, so each slice is exact up to the
        linear edges; never larger than the true shape, so a reported overlap is real; any
        number of intervals per slice); the exact volume is kept in vcorr for the solid audit."""
        o, o0 = self.o(), [self.e(x) for x in p["Origin"]]
        poly = [[self.e(u) + o0[iu] + o[iu], self.e(v) + o0[iv] + o[iv]] for u, v in p.get("_pts", [])]
        if len(poly) > 1 and max(abs(poly[0][i] - poly[-1][i]) for i in (0, 1)) < 1e-12:
            poly.pop()
        if len(poly) < 3:
            raise ValueError("extrusion needs at least 3 points")
        area = abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly)))) / 2
        if area < 1e-15:
            raise ValueError("extrusion profile has zero area")
        h, n0 = self.e(p["Height"][0]), o0[inn] + o[inn]
        na, nb = min(n0, n0 + h), max(n0, n0 + h)

        def spans(v):          # sorted u-intervals of the profile at height v (even-odd rule)
            us = []
            for i in range(len(poly)):
                (u1, v1), (u2, v2) = poly[i - 1], poly[i]
                if (v1 <= v < v2) or (v2 <= v < v1):
                    us.append(u1 + (u2 - u1) * (v - v1) / (v2 - v1))
            us.sort()
            return [(us[k], us[k + 1]) for k in range(0, len(us) - 1, 2)]
        vs = sorted({q[1] for q in poly})
        cuts = sorted(set(vs) | {vs[0] + (vs[-1] - vs[0]) * k / 400 for k in range(401)})
        boxes = []
        for va, vb in zip(cuts[:-1], cuts[1:]):
            if vb - va < 1e-15:
                continue
            A, B = spans(va + 1e-9 * (vb - va)), spans(vb - 1e-9 * (vb - va))
            if len(A) != len(B):
                continue
            for (a0, a1), (b0, b1) in zip(A, B):
                lo, hi = max(a0, b0), min(a1, b1)
                if hi > lo:
                    r = [0.0] * 6
                    r[2 * iu], r[2 * iu + 1] = lo, hi
                    r[2 * iv], r[2 * iv + 1] = va, vb
                    r[2 * inn], r[2 * inn + 1] = na, nb
                    boxes.append(r)
        name = f'{p["Component"][0]}:{p["Name"][0]}'
        if name in self.S:
            raise ValueError(f"solid {name} already exists")
        if p["Material"][0] not in self.mats:
            raise ValueError(f'material {p["Material"][0]} not defined')
        s = _solid(p["Material"][0], boxes=boxes)
        s["vcorr"] = area * (nb - na) - sum(_vol(b) for b in boxes)
        self.S[name] = s

    def _torus(self, p):
        """Torus with axis y (OuterRadius / InnerRadius = outer / inner edge of the ring)."""
        if p["Axis"][0] != "y":
            raise ValueError("checker supports tori with axis y only")
        o = self.o()
        c = [self.e(p[k][0]) + o[i] for i, k in enumerate(("Xcenter", "Ycenter", "Zcenter"))]
        ro, ri = self.e(p["OuterRadius"][0]), self.e(p["InnerRadius"][0])
        if not ro > ri > 0:
            raise ValueError("torus: need OuterRadius > InnerRadius > 0")
        name = f'{p["Component"][0]}:{p["Name"][0]}'
        if name in self.S:
            raise ValueError(f"solid {name} already exists")
        if p["Material"][0] not in self.mats:
            raise ValueError(f'material {p["Material"][0]} not defined')
        R, r = (ro + ri) / 2, (ro - ri) / 2
        bx = _torus_boxes(c[0], c[1], c[2], R, r)
        s = _solid(p["Material"][0], boxes=list(bx))
        s["tori"] = [{"c": c, "R": R, "r": r, "cuts": [], "boxes": [list(b) for b in bx]}]
        self.S[name] = s

    def _cylinder(self, p):
        """Ring with axis x, drawn as an inscribed staircase of boxes (never larger than
        the true ring, so a reported overlap is real; slices touch, so a ring is one body)."""
        if p["Axis"][0] != "x":
            raise ValueError("checker supports cylinders with axis x only")
        o = self.o()
        X = [self.e(x) + o[0] for x in p["Xrange"]]
        yc, zc = self.e(p["Ycenter"][0]) + o[1], self.e(p["Zcenter"][0]) + o[2]
        ro, ri = self.e(p["OuterRadius"][0]), self.e(p.get("InnerRadius", ["0"])[0])
        if not (ro > ri >= 0 and X[1] > X[0]):
            raise ValueError("cylinder: need OuterRadius > InnerRadius >= 0 and a positive height")
        name = f'{p["Component"][0]}:{p["Name"][0]}'
        if name in self.S:
            raise ValueError(f"solid {name} already exists")
        n = 400
        zs = sorted({round(-ro + 2 * ro * k / n, 15) for k in range(n + 1)} | {0.0, ri, -ri})
        boxes = []
        for z0, z1 in zip(zs, zs[1:]):
            zin = 0.0 if z0 < 0 < z1 else min(abs(z0), abs(z1))
            zout = max(abs(z0), abs(z1))
            if zout >= ro:
                continue
            yo = (ro * ro - zout * zout) ** 0.5
            if zin < ri:
                yi = (ri * ri - zin * zin) ** 0.5
                if yo > yi:
                    boxes += [X + [yc - yo, yc - yi, zc + z0, zc + z1], X + [yc + yi, yc + yo, zc + z0, zc + z1]]
            else:
                boxes.append(X + [yc - yo, yc + yo, zc + z0, zc + z1])
        s = _solid(p["Material"][0], boxes)          # exact volume for the solid audit
        s["vcorr"] = math.pi * (ro * ro - ri * ri) * (X[1] - X[0]) - sum(_vol(b) for b in boxes)
        self.S[name] = s

    def _transform(self, p, kind):
        name = p["Name"][0]
        s = self.get(name)
        copy = p.get("MultipleObjects", ["False"])[0] == "True"
        group = p.get("GroupObjects", ["False"])[0] == "True"
        reps = round(self.e(p.get("Repetitions", ["1"])[0]))
        if kind == "Translate":
            vec = [self.e(x) for x in p["Vector"]]
            f = lambda b, k: [b[0] + k * vec[0], b[1] + k * vec[0], b[2] + k * vec[1],
                              b[3] + k * vec[1], b[4] + k * vec[2], b[5] + k * vec[2]]
            g = lambda q, k: {"poly": [[x + k * vec[0], y + k * vec[1]] for x, y in q["poly"]],
                              "z0": q["z0"] + k * vec[2], "z1": q["z1"] + k * vec[2]}
        elif kind == "Mirror":
            o = self.o()
            c = [self.e(x) + o[i] for i, x in enumerate(p["Center"])]
            nrm = [self.e(x) for x in p["PlaneNormal"]]
            axes = [i for i, x in enumerate(nrm) if abs(x) > 0]
            if len(axes) != 1:
                raise ValueError("only axis-aligned mirror planes are supported")
            ax = axes[0]

            def f(b, k):
                r = list(b); r[2 * ax] = 2 * c[ax] - b[2 * ax + 1]; r[2 * ax + 1] = 2 * c[ax] - b[2 * ax]
                return r

            def g(q, k):
                if ax == 2:
                    return {"poly": q["poly"], "z0": 2 * c[2] - q["z1"], "z1": 2 * c[2] - q["z0"]}
                poly = [list(pt) for pt in q["poly"]]
                for pt in poly:
                    pt[ax] = 2 * c[ax] - pt[ax]
                return {"poly": poly[::-1], "z0": q["z0"], "z1": q["z1"]}
            reps = 1
        else:
            raise ValueError(f"transform {kind} not supported by the checker")
        if s.get("tori") and (group or not copy):
            raise ValueError("checker: only plain copies of solids with tori are supported")
        if copy and group:                     # copies united with the original
            b0, p0 = list(s["boxes"]), list(s["prisms"])
            for k in range(1, reps + 1):
                s["boxes"] += [f(b, k) for b in b0]
                s["prisms"] += [g(q, k) for q in p0]
            s["vcorr"] = s.get("vcorr", 0.0) * (reps + 1)
        elif copy:
            for k in range(1, reps + 1):
                c = _solid(s["mat"], [f(b, k) for b in s["boxes"]], [g(q, k) for q in s["prisms"]])
                c["vcorr"] = s.get("vcorr", 0.0)
                c["tori"] = [dict(t, moved=True, cuts=list(t["cuts"]), boxes=list(t["boxes"])) for t in s.get("tori", [])]
                self.S[self.next_name(name)] = c
        else:
            s["boxes"] = [f(b, 1) for b in s["boxes"]]
            s["prisms"] = [g(q, 1) for q in s["prisms"]]

    def _insert(self, a, b):
        A, B = self.get(a), self.get(b)
        boxes = A["boxes"]
        for bb in B["boxes"]:
            if _vol(bb) <= 0:
                continue
            boxes = [piece for x in boxes for piece in _sub(x, bb)]
        A["boxes"] = boxes
        for t in A.get("tori", []):
            if t.get("moved"):
                raise ValueError("checker: cutting a moved torus copy is not supported")
            for bb in B["boxes"]:
                if _vol(bb) > 0:
                    t["cuts"].append(bb)
                    t["boxes"] = [piece for x in t["boxes"] for piece in _sub(x, bb)]
            t.pop("exact", None)
        A["holes"].add(b)          # prisms of b are cut too (not tracked as geometry)

    def _statement(self, cmd, a):
        if cmd == "Solid.Add":
            A, B = self.get(a[0]), self.get(a[1])
            # overlap counted once (box parts): keep of A only what B does not already fill
            near = bbox(pieces(A)) if A["boxes"] else None
            for bb in [b for b in B["boxes"] if near and all(
                    min(b[2 * k + 1], near[2 * k + 1]) > max(b[2 * k], near[2 * k]) for k in range(3))]:
                A["boxes"] = [q for x in A["boxes"] for q in _sub(x, bb)]
            A["boxes"] += B["boxes"]
            A["prisms"] += B["prisms"]
            A["vcorr"] = A.get("vcorr", 0.0) + B.get("vcorr", 0.0)
            A["tori"] = A.get("tori", []) + B.get("tori", [])
            del self.S[a[1]]
        elif cmd == "Solid.ChangeMaterial":
            s = self.get(a[0])
            if a[1] not in self.mats:
                raise ValueError(f"material {a[1]} not defined")
            s["mat"] = a[1]
        elif cmd == "Solid.Insert":
            self._insert(a[0], a[1])
        elif cmd == "Solid.Subtract":
            self._insert(a[0], a[1])
            self.get(a[0])["holes"].discard(a[1])
            del self.S[a[1]]
        elif cmd == "WCS.ActivateWCS":
            self.wcs_on = a[0] == "local"
        elif cmd in ("WCS.SetNormal", "WCS.SetUVector", "WCS.SetOrigin"):
            vec = [self.e(x) for x in a[:3]]
            if cmd == "WCS.SetOrigin":
                self.org = vec
            else:
                nrm = sum(x * x for x in vec) ** 0.5
                vec = [x / nrm for x in vec]
                if cmd == "WCS.SetNormal":
                    self.wcs_n = vec
                else:
                    self.wcs_u = vec
        elif cmd == "WCS.MoveWCS":
            self.org = [self.org[i] + self.e(a[1 + i]) for i in range(3)]
        elif cmd == "Group.Add":
            self.groups.setdefault(a[0], set())
        elif cmd == "Group.AddItem":
            self.groups.setdefault(a[1], set()).add(a[0].replace("solid$", ""))
        elif cmd == "Group.RemoveItem":
            self.groups.get(a[1], set()).discard(a[0].replace("solid$", ""))
        elif cmd == "Solver.FrequencyRange":
            self.freq = [self.e(x) for x in a[:2]]
        elif cmd == "Pick.PickEdgeFromId":
            self.get(a[0])
        # all other commands (mesh, solver, boundaries, ...) do not change geometry


def domain_box(R):
    """Bounding box of everything simulated, plus the background spaces."""
    excluded = R.groups.get("Excluded from Simulation", set())
    sol = [x for n, x in R.S.items() if n not in excluded and x["mat"] != "Vacuum"]
    b = bbox([pc for x in sol for pc in pieces(x)])
    bg = R.background
    for i, ax in enumerate("XYZ"):
        b[2 * i] -= bg.get(f"{ax}minSpace", 0.0)
        b[2 * i + 1] += bg.get(f"{ax}maxSpace", 0.0)
    return b


def sim_with(design, metal=None):
    """design.SIM with the --metal choice applied (only designs that define METAL)."""
    sim = dict(design.SIM)
    if metal:
        if "METAL" not in sim:
            sys.exit(f"--metal: design '{design.NAME}' has no metal option")
        sim["METAL"] = metal
    return sim


def run_checks(design=None, params=None, sim=None, profile="normal", verbose=True):
    """Build the history of `design` and replay it offline. Returns (hist, problems, replay)."""
    import designs
    design = design or designs.get("trail")
    params = params or design.PARAMS
    sim = sim or design.SIM
    values = evaluate_all(params)
    hist = design.build_history(params, sim, profile)
    R = Replay(values)
    for cap, code in hist:
        R.run_block(cap, code)

    problems = list(R.errors)
    excluded = R.groups.get("Excluded from Simulation", set())
    real = [(n, s) for n, s in R.S.items() if s["mat"] != "Vacuum" and n not in excluded]
    bbs = [bbox(pieces(s)) for _, s in real]
    for i in range(len(real)):
        for j in range(i + 1, len(real)):
            (na, sa), (nb, sb) = real[i], real[j]
            if nb in sa["holes"] or na in sb["holes"]:
                continue                       # joined by Solid.Insert
            if any(min(bbs[i][2*k+1], bbs[j][2*k+1]) - max(bbs[i][2*k], bbs[j][2*k]) <= 0 for k in range(3)):
                continue
            vol = 0.0
            for a in pieces(sa):
                for b in pieces(sb):
                    d = [min(a[2 * k + 1], b[2 * k + 1]) - max(a[2 * k], b[2 * k]) for k in range(3)]
                    if all(x > 0 for x in d):
                        vol += d[0] * d[1] * d[2]
            if vol > 1e-15:
                problems.append(f"overlap: {na} and {nb}")
    for name in design.expected_solids(params):
        if name not in R.S:
            problems.append(f"expected solid missing: {name}")
    # waveguide ports: on a face of the computational domain, covering all metal
    if any(p.get("wg") for p in R.ports):
        dom = domain_box(R)
        metal = bbox([pc for n, x in real if R.mats_type.get(x["mat"]) in ("metal", "PEC") for pc in pieces(x)])
        for p in R.ports:
            if not p.get("wg"):
                continue
            z = p["Z"][0]
            want = dom[4] if p["ori"] == "zmin" else dom[5]
            if abs(z - want) > 1e-9:
                problems.append(f"port {p['n']}: at z = {z} mm, not on the domain face z = {want} mm")
            if not (p["X"][0] <= metal[0] and p["X"][1] >= metal[1] and p["Y"][0] <= metal[2] and p["Y"][1] >= metal[3]):
                problems.append(f"port {p['n']}: does not cover all electrodes")
            if p["X"][0] < dom[0] - 1e-9 or p["X"][1] > dom[1] + 1e-9 or p["Y"][0] < dom[2] - 1e-9 or p["Y"][1] > dom[3] + 1e-9:
                problems.append(f"port {p['n']}: extends outside the computational domain")
    for grp in R.mesh_steps:
        if not R.groups.get(grp):
            problems.append(f"mesh group {grp} has local settings but no solids")
    problems += design.design_checks(values, R)

    if verbose:
        print(f"Design           : {design.NAME}  (profile {profile})")
        print(f"Blocks generated : {len(hist)}")
        print(f"Solids after build: {len(R.S)}")
        for n, s in R.S.items():
            if "TEE" in n:
                continue
            b = bbox(pieces(s))
            print(f"  {n:34s} {s['mat']:16s} x {b[0]*1e3:9.2f}..{b[1]*1e3:9.2f}  "
                  f"y {b[2]*1e3:9.2f}..{b[3]*1e3:9.2f}  z {b[4]*1e3:8.1f}..{b[5]*1e3:8.1f} um")
        print("RESULT:", "OK - no problems found" if not problems else f"{len(problems)} PROBLEM(S)")
        for x in problems:
            print("  -", x)
    return hist, problems, R


def write_history(hist, path):
    with open(path, "w", encoding="utf-8") as f:
        for cap, code in hist:
            f.write(f"' ===== {cap}\n{code}\n\n")


if __name__ == "__main__":
    import argparse
    import designs
    ap = argparse.ArgumentParser(description="Offline check of a design (no CST needed).")
    ap.add_argument("--design", default="trail", choices=designs.NAMES)
    ap.add_argument("--profile", default="normal")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=EXPR")
    ap.add_argument("--metal", choices=["surface", "volume"])
    a = ap.parse_args()
    d = designs.get(a.design)
    params = dict(d.PARAMS)
    for s in a.set:
        n, _, x = s.partition("=")
        params[n.strip()] = (x.strip(), params[n.strip()][1])
    hist, problems, _ = run_checks(d, params, sim_with(d, a.metal), profile=a.profile)
    out = os.path.join(P.HERE, f"generated_history_{a.design}.txt")
    write_history(hist, out)
    print(f"History written to {out}")
    sys.exit(1 if problems else 0)
