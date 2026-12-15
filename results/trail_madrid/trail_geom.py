# Dual-layer T-rail cross-section on the Madrid stack (injected before `polygons, Y_TOP = build_polygons()`).
# Section A (T-cell): bottom Au strips on the slab (gap GBOT, width W1, height H1) inside SiO2 cladding H1,
# top Au (H2) on the cladding with inner edges at +-GTOP/2, joined to the strips. Section B: bare CPW, top edges at +-XEB.
import os
SEC = os.environ.get("SEC", "A")
GAP = T_GBOT; BUFFER_H = T_H1; CAP_W = T_GBOT; CAP_H = 0.0
_xg = T_GBOT / 2.0
EL_EXT = 15.0
X_EL_OUT = T_GTOP / 2.0 + EL_EXT if SEC == "A" else T_XEB + EL_EXT
DEV_W = 2.0 * X_EL_OUT + 2.0 * MARGIN
ETCHED = False

def build_polygons():
    ys = SLAB_H; x_dev = DEV_W / 2.0; y1 = round(ys + T_H1, 6); y2 = round(y1 + T_H2, 6); y_top = y2 + 2.0
    core = Polygon([(-WG_BOTTOM / 2, ys), (-WG_TOP / 2, ys + WG_H), (WG_TOP / 2, ys + WG_H), (WG_BOTTOM / 2, ys)])
    slab = box(-x_dev, 0.0, x_dev, ys)
    if SEC == "A":
        sR = box(_xg, ys, _xg + T_W1, y1); tR = box(T_GTOP / 2, y1, T_GTOP / 2 + EL_EXT, y2)
        elR = Polygon(unary_union([sR, tR]).exterior); elL = mirror(elR)
        xin = T_GTOP / 2; strips = unary_union([sR, mirror(sR)])
    else:
        elR = box(T_XEB, y1, T_XEB + EL_EXT, y2); elL = mirror(elR); xin = T_XEB; strips = Polygon()
    capreg = box(-_xg, ys, _xg, y1)
    cap = _areal(capreg.difference(core))
    near_b = box(-(_xg + T_W1 + 1.0), ys, _xg + T_W1 + 1.0, y1)
    bufall = box(-x_dev, ys, x_dev, y1).difference(capreg).difference(strips)
    buf_fine = _areal(bufall.intersection(near_b)); buf_far = _areal(bufall.difference(near_b))
    solids = unary_union([core, slab, cap, buf_fine, buf_far, elR, elL])
    clad = box(-x_dev, 0.0, x_dev, y_top).difference(solids)
    near = box(-xin, y1, xin, y1 + 0.6)
    base = OrderedDict()
    base["core"] = core; base["cap"] = cap; base["buf_fine"] = buf_fine
    if not buf_far.is_empty: base["buf_far"] = buf_far
    base["elR_bulk"] = elR; base["elL_bulk"] = elL
    base["slab_fine"] = slab
    base["box_near"] = box(-(_xg + 1.0), -0.5, _xg + 1.0, 0.0)
    base["box_mid"] = box(-(_xg + 1.0), -1.5, _xg + 1.0, -0.5)
    base["box_far"] = box(-x_dev, -BOX_H, x_dev, 0.0).difference(box(-(_xg + 1.0), -1.5, _xg + 1.0, 0.0))
    base["clad_gap_up"] = _areal(clad.intersection(near)); base["clad_far"] = _areal(clad.difference(near))
    r_c = CORNER_R
    pts = [(s * xin, y1) for s in (1, -1)]
    if SEC == "A": pts += [(s * _xg, ys) for s in (1, -1)] + [(s * (_xg + T_W1), ys) for s in (1, -1)]
    patches = unary_union([box(px - r_c, py - r_c, px + r_c, py + r_c) for px, py in pts])
    sk = []
    for s in (1, -1):
        def B(x0, y0, x1, y1_): return box(min(s * x0, s * x1), y0, max(s * x0, s * x1), y1_)
        sk.append(B(xin, y1, xin + SKIN_T, y2)); sk.append(B(xin, y1, xin + 3.0, y1 + SKIN_T))
        if SEC == "A":
            sk.append(B(_xg, ys, _xg + SKIN_T, y1)); sk.append(B(_xg, ys, _xg + T_W1, ys + SKIN_T))
    skin = unary_union(sk)
    polys = OrderedDict()
    for name, reg in base.items():
        if reg.is_empty: continue
        pc = _areal(reg.intersection(patches))
        if not pc.is_empty: polys[name + "_corner"] = pc
        reg = _areal(reg.difference(patches))
        if name.startswith("el"):
            s_ = _areal(reg.intersection(skin))
            if not s_.is_empty: polys[name.replace("bulk", "skin")] = s_
            reg = _areal(reg.difference(skin))
        if not reg.is_empty: polys[name] = reg
    import shapely
    out = OrderedDict()
    for k, p in polys.items():
        q = _areal(shapely.set_precision(p, 1e-6))
        if not q.is_empty: out[k] = q
    return out, y_top
