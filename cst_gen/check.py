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
import os
import re
import sys

from expr import ev, evaluate_all
import model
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
        self.groups = {}
        self.ports = []
        self.errors = []
        self.wcs_on = False
        self.org = [0.0, 0.0, 0.0]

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
        if obj == "Brick" and meth == "Create":
            o = self.o()
            X = [self.e(x) + o[0] for x in p["Xrange"]]
            Y = [self.e(x) + o[1] for x in p["Yrange"]]
            Z = [self.e(x) + o[2] for x in p["Zrange"]]
            name = f'{p["Component"][0]}:{p["Name"][0]}'
            if name in self.S:
                raise ValueError(f"brick {name} already exists")
            if p["Material"][0] not in self.mats:
                raise ValueError(f'material {p["Material"][0]} not defined')
            self.S[name] = {"mat": p["Material"][0], "boxes": [X + Y + Z]}
        elif obj == "Transform" and meth == "Transform":
            self._transform(p, a[1])
        elif obj == "Material" and meth == "Create":
            if "Name" in p:
                self.mats.add(p["Name"][0])
        elif obj == "Solid" and meth == "Insert":
            self._insert(a[0], a[1])
        elif obj == "DiscreteFacePort" and meth == "Create":
            self.ports.append({"n": p["PortNumber"][0],
                               "p1": [float(x) for x in p["SetP1"][1:]],
                               "p2": [float(x) for x in p["SetP2"][1:]]})
        else:
            p[meth] = a

    def _transform(self, p, kind):
        name = p["Name"][0]
        s = self.get(name)
        copy = p.get("MultipleObjects", ["False"])[0] == "True"
        reps = round(self.e(p.get("Repetitions", ["1"])[0]))
        if kind == "Translate":
            vec = [self.e(x) for x in p["Vector"]]
            f = lambda b, k: [b[0] + k * vec[0], b[1] + k * vec[0], b[2] + k * vec[1],
                              b[3] + k * vec[1], b[4] + k * vec[2], b[5] + k * vec[2]]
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
            reps = 1
        else:
            raise ValueError(f"transform {kind} not supported by the checker")
        if copy:
            for k in range(1, reps + 1):
                self.S[self.next_name(name)] = {"mat": s["mat"], "boxes": [f(b, k) for b in s["boxes"]]}
        else:
            s["boxes"] = [f(b, 1) for b in s["boxes"]]

    def _insert(self, a, b):
        A, B = self.get(a), self.get(b)
        boxes = A["boxes"]
        for bb in B["boxes"]:
            if _vol(bb) <= 0:
                continue
            boxes = [piece for x in boxes for piece in _sub(x, bb)]
        A["boxes"] = boxes

    def _statement(self, cmd, a):
        if cmd == "Solid.Add":
            A, B = self.get(a[0]), self.get(a[1])
            A["boxes"] += B["boxes"]
            del self.S[a[1]]
        elif cmd == "Solid.ChangeMaterial":
            s = self.get(a[0])
            if a[1] not in self.mats:
                raise ValueError(f"material {a[1]} not defined")
            s["mat"] = a[1]
        elif cmd == "Solid.Insert":
            self._insert(a[0], a[1])
        elif cmd == "WCS.ActivateWCS":
            self.wcs_on = a[0] == "local"
        elif cmd == "WCS.MoveWCS":
            self.org = [self.org[i] + self.e(a[1 + i]) for i in range(3)]
        elif cmd == "Group.Add":
            self.groups.setdefault(a[0], set())
        elif cmd == "Group.AddItem":
            self.groups.setdefault(a[1], set()).add(a[0].replace("solid$", ""))
        elif cmd == "Group.RemoveItem":
            self.groups.get(a[1], set()).discard(a[0].replace("solid$", ""))
        elif cmd == "Pick.PickEdgeFromId":
            self.get(a[0])
        # all other commands (mesh, solver, boundaries, ...) do not change geometry


def run_checks(params=None, sim=None, verbose=True):
    params = params or P.PARAMS
    sim = sim or P.SIM
    values = evaluate_all(params)
    hist = model.build_history(params, sim)
    R = Replay(values)
    for cap, code in hist:
        R.run_block(cap, code)

    problems = list(R.errors)
    excluded = R.groups.get("Excluded from Simulation", set())
    real = [(n, s) for n, s in R.S.items() if s["mat"] != "Vacuum" and n not in excluded]
    for i in range(len(real)):
        for j in range(i + 1, len(real)):
            vol = 0.0
            for a in real[i][1]["boxes"]:
                for b in real[j][1]["boxes"]:
                    d = [min(a[2 * k + 1], b[2 * k + 1]) - max(a[2 * k], b[2 * k]) for k in range(3)]
                    if all(x > 0 for x in d):
                        vol += d[0] * d[1] * d[2]
            if vol > 1e-15:
                problems.append(f"overlap: {real[i][0]} and {real[j][0]}")
    for p in R.ports:
        rect = "component1:PORT RECT" + ("" if p["n"] == "1" else "_1")
        if rect not in R.S:
            continue
        b = bbox(R.S[rect]["boxes"])
        e1 = [b[0], (b[2] + b[3]) / 2, b[4]]
        e2 = [b[1], (b[2] + b[3]) / 2, b[4]]
        if max(abs(x - y) for x, y in zip(e1 + e2, p["p1"] + p["p2"])) > 1e-9:
            problems.append(f"port {p['n']} points {p['p1']}->{p['p2']} not on PORT RECT edges {e1}->{e2}")
    for name in model.expected_solids(params):
        if name not in R.S:
            problems.append(f"expected solid missing: {name}")

    v = values
    if v["W1"] + v["W2"] >= v["WG"]:
        problems.append("design: W1 + W2 >= WG (notch cuts through the ground)")
    if max(v["L1"], v["L2"]) >= v["PITCH"]:
        problems.append("design: L1 or L2 >= PITCH (notches merge)")
    if v["CAP_W"] > v["GAP"]:
        problems.append("design: CAP_W > GAP (cap overlaps electrodes)")
    last = v["PITCH"] / 2 + round(v["N_CELL"]) * v["PITCH"] + v["L2"] / 2
    if last > v["EL_L"]:
        problems.append(f"design: last notch ends at z = {last:.4f} mm > EL_L")
    if v["EL_L"] > v["DEV_L"]:
        problems.append("design: EL_L > DEV_L (electrodes longer than the chip)")
    edge = v["BEND_RADIUS"] + v["WS"] / 2 + v["GAP"] + v["WG"]
    if edge > v["DEV_W"] / 2:
        problems.append("design: electrodes extend beyond DEV_W/2")

    if verbose:
        print(f"Blocks generated : {len(hist)}")
        print(f"Solids after build: {len(R.S)}  (vacuum T-notches included)")
        for n, s in R.S.items():
            if "TEE" in n:
                continue
            b = bbox(s["boxes"])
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
    hist, problems, _ = run_checks()
    out = os.path.join(P.HERE, "generated_history.txt")
    write_history(hist, out)
    print(f"History written to {out}")
    sys.exit(1 if problems else 0)
