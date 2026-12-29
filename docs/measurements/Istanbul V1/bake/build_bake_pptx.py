"""Before / after bake deck: every plot is a separate native PowerPoint chart (XY scatter or bar) with its data sheet.
Bands (lowest-highest device) are one scatter series each: a dense zigzag between the two extremes drawn with a
semi-transparent line, because PowerPoint cannot fill between two scatter curves. This keeps one pair of axes per
chart, in GHz, so that ranges stay editable. Output: ../Istanbul_V1_before_after_bake.pptx"""
import sys, copy
from bake_data import *
sys.path.insert(0, os.path.join(H, "..", "deck"))
from deck_helpers import *
from pptx.chart.data import XyChartData, CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_AXIS_CROSSES, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from lxml import etree
D = load_all(); f = GRID; at = at_; delta = lambda w, ln, k: delta_(D, w, ln, k)
C = lambda h: RGBColor.from_string(h)
BLUE, REDC, GREY = C("1F4FD1"), C("D62222"), C("7F7F7F"); WC = dict(zip(WAFERS, (C("7B3FA0"), C("0E8A7D"), C("E08A00"))))
GRIDC, BLACK = C("E3E5EA"), C("000000"); GOLD, STEEL = C("C9A227"), C("4A6FA5")
LAB = dict(S21="|S_{21}| (dB)", S11="|S_{11}| (dB)", alpha="RF attenuation α (dB/cm)", nm="n_{m}", Zc="Re Z_{0} (Ω)")
DLAB = dict(S21="Δ|S_{21}| (dB)", S11="Δ|S_{11}| (linear)", alpha="Δα (dB/cm)", nm="Δn_{m}", Zc="ΔRe Z_{0} (Ω)")
RNG = {"D1": dict(S21=(-5, 0, 1), S11=(-50, 0, 10), alpha=(0, 7, 1), nm=(2.2, 2.6, .1), Zc=(40, 50, 2)),
       "D2": dict(S21=(-8, 0, 2), S11=(-50, 0, 10), alpha=(0, 10, 2), nm=(2.2, 2.6, .1), Zc=(50, 70, 5))}
DRNG = dict(S21=(-.4, .4, .2), S11=(-.06, .06, .02), alpha=(-.4, .4, .2), nm=(-.02, .02, .01), Zc=(-1, 1, .5))
FMT = dict(S21="0", S11="0", alpha="0", nm="0.00", Zc="0"); DFMT = dict(S21="0.0", S11="0.00", alpha="0.0", nm="0.00", Zc="0.0")
FIT = ("alpha", "nm", "Zc"); NAME = {"pre": "before bake", "post": "after bake"}

def title(s, t, sub=None):                       # below the template's accent line, one line of text
    text(s, 0.55, 0.52, 10.7, 0.5, t, size=23, anchor=MSO_ANCHOR.MIDDLE)
    if sub: text(s, 0.55, 1.02, 10.7, 0.35, sub, size=13, color=NAVY, bold=True)

# ---------------------------------------------------------------- chart helpers
def rich_title(axis, t, size=11):
    axis.has_title = True; tf = axis.axis_title.text_frame; p = tf.paragraphs[0]; runs(p, t, size, INK)

def style_axis(ax, label, rng, fmt, grid=True):
    ax.minimum_scale, ax.maximum_scale, ax.major_unit = rng; ax.has_major_gridlines = grid
    if grid: ax.major_gridlines.format.line.color.rgb = GRIDC; ax.major_gridlines.format.line.width = Pt(0.5)
    ax.tick_labels.font.size = Pt(10); ax.tick_labels.font.name = FONT; ax.tick_labels.font.color.rgb = INK
    ax.tick_labels.number_format, ax.tick_labels.number_format_is_linked = fmt, False
    ax.format.line.color.rgb = GREY; ax.format.line.width = Pt(0.75); ax.major_tick_mark = XL_TICK_MARK.OUTSIDE
    rich_title(ax, label)

def line(ser, color, width, alpha=None, dash=None):
    ser.smooth = False; ser.marker.style = None
    ln = ser.format.line; ln.color.rgb = color; ln.width = Pt(width)
    if dash: ln.dash_style = dash
    from pptx.enum.chart import XL_MARKER_STYLE
    ser.marker.style = XL_MARKER_STYLE.NONE
    if alpha is not None:
        clr = ser._element.spPr.find(qn("a:ln")).find(qn("a:solidFill"))[0]; a = etree.SubElement(clr, qn("a:alpha")); a.set("val", str(int(alpha * 1000)))

def xy(s, x, y, w, h, series, xl, xr, yl, yr, yfmt, name, xfmt="0"):
    """series: (name, X, Y, dict(color, width, alpha, dash, marker))"""
    cd = XyChartData()
    for nm_, X, Y, _ in series:
        se = cd.add_series(nm_)
        for a, b in zip(X, Y): se.add_data_point(round(float(a), 4), round(float(b), 5))
    gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES_NO_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd); gf.name = name
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
    style_axis(ch.category_axis, xl, xr, xfmt); style_axis(ch.value_axis, yl, yr, yfmt)
    # axes meet at the lower left corner whatever the range
    ch.value_axis.crosses = XL_AXIS_CROSSES.MINIMUM; ch.category_axis.crosses = XL_AXIS_CROSSES.MINIMUM
    for se, (_, _, _, o) in zip(ch.plots[0].series, series):
        if o.get("marker"):
            se.format.line.fill.background(); se.marker.style = o["marker"]; se.marker.size = 7
            se.marker.format.fill.solid(); se.marker.format.fill.fore_color.rgb = o["color"]; se.marker.format.line.color.rgb = WHITE
        else: line(se, o["color"], o["width"], o.get("alpha"), o.get("dash"))
    return ch

def bars(s, x, y, w, h, cats, series, yl, yr, yfmt, name):
    cd = CategoryChartData(); cd.categories = cats
    for n, v, _ in series: cd.add_series(n, [round(float(q), 4) for q in v])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd); gf.name = name
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.font.name = FONT
    style_axis(ch.value_axis, yl, yr, yfmt); a = ch.category_axis
    a.tick_label_position = XL_TICK_LABEL_POSITION.LOW; a.tick_labels.font.size = Pt(10); a.format.line.color.rgb = GREY; a.has_major_gridlines = False
    pl = ch.plots[0]; pl.gap_width = 60; pl.overlap = 0
    for se, (_, _, c) in zip(pl.series, series): se.format.fill.solid(); se.format.fill.fore_color.rgb = c; se.invert_if_negative = False
    return ch

N3 = 3; K = len(f) // N3 * N3
dec = lambda v: np.asarray(v)[::N3]
def zigzag(X, mk):
    """lowest / highest device in bins of 3 frequencies (no extreme lost), as one polyline lo-hi-hi-lo-..."""
    lo = X.min(0)[:K].reshape(-1, N3).min(1); hi = X.max(0)[:K].reshape(-1, N3).max(1); x = f[:K].reshape(-1, N3).mean(1); m = mk[:K].reshape(-1, N3).all(1)
    lo, hi, x = lo[m], hi[m], x[m]; Y = np.empty(2 * len(x)); Y[0::4] = lo[0::2]; Y[1::4] = hi[0::2]; Y[2::4] = hi[1::2]; Y[3::4] = lo[1::2]
    return np.repeat(x, 2), Y

def legend(s, y, items, x0=0.6, size=11):
    x = x0
    for kind, color, t, o in items:
        if kind == "band":
            r = rect(s, x, y + 0.07, 0.4, 0.15, fill=color, shape=MSO_SHAPE.RECTANGLE); clr = r._element.spPr.find(qn("a:solidFill"))[0]; a = etree.SubElement(clr, qn("a:alpha")); a.set("val", str(int(o.get("alpha", 30) * 1000)))
        elif kind == "dot": rect(s, x + 0.13, y + 0.075, 0.14, 0.14, fill=color, shape=o.get("shape", MSO_SHAPE.OVAL))
        else:
            c = s.shapes.add_connector(1, Inches(x), Inches(y + 0.145), Inches(x + 0.4), Inches(y + 0.145)); c.line.color.rgb = color; c.line.width = Pt(o.get("width", 2.25))
            if o.get("dash"): c.line.dash_style = o["dash"]
        w = 0.22 + 0.071 * len(re.sub(r"[_{}]", "", t)) * size / 11; text(s, x + 0.44, y, w, 0.29, t, size=size, anchor=MSO_ANCHOR.MIDDLE); x += 0.44 + w + 0.02

from pptx.enum.dml import MSO_LINE
from pptx.enum.chart import XL_MARKER_STYLE
ZERO = ("zero line", list(range(0, 61, 10)), [0] * 7, dict(color=BLACK, width=1))
FX = ("Frequency (GHz)", (0, 60, 10))
HOWTO = ("Each plot is a separate PowerPoint chart. Range: double-click an axis, Axis Options, Minimum / Maximum. Label: click the axis title and type. "
         "Data: right-click, Edit Data. Bands are dense zigzag series between the lowest and highest device: when zooming in a lot, raise their line width.")

# the template file carries the user's introductory slides: not used here
for sid in list(prs.slides._sldIdLst): prs.part.drop_rel(sid.rId); prs.slides._sldIdLst.remove(sid)

# ---------------------------------------------------------------- 1. wafer by wafer
m5 = f >= 0.5; POS = [(0.35 + 4.25 * i, 1.78 + 2.78 * j) for j in range(2) for i in range(3)]; CW, CH = 4.15, 2.72
for w in WAFERS:
    for ln in LINES:
        s = new(); n0, n1 = len(D[w, ln, "pre"]), len(D[w, ln, "post"]); d40 = np.median(at(delta(w, ln, "alpha"), 40))
        ex = {("6IS0001", "D2"): "excluded: F8 (shorted before and after), F3 before (+6 Ω)", ("6IS0002", "D2"): "excluded: F0 after (shorted after the bake)"}.get((w, ln))
        title(s, f"{w}, line {ln}: loss {d40:+.2f} dB/cm at 40 GHz after the bake".replace("-", "−"), f"8 mm line, probe pads included; {n0} devices before, {n1} after" + (f"; {ex}" if ex else ""))
        legend(s, 1.42, [("line", BLUE, f"before bake, median ({n0})", {}), ("band", BLUE, "lowest to highest device", {}), ("line", REDC, f"after bake, median ({n1})", {}), ("band", REDC, "lowest to highest device", {}), ("line", GREY, "α, n_{m}, Z_{0}: raw median (thick: fit)", {"width": 0.75})], size=10.5)
        for (x, y), key in zip(POS, LAB):
            mk = m5 if key in FIT else f > 0; ser = []
            for st, c in (("pre", BLUE), ("post", REDC)):
                ser.append((f"{NAME[st]}: lowest-highest", *zigzag(stack(D[w, ln, st], key), mk), dict(color=c, width=1.25, alpha=30)))
            if key in FIT:
                for st, c in (("pre", BLUE), ("post", REDC)):
                    v = np.median(stack(D[w, ln, st], key + "_raw"), 0); ser.append((f"{NAME[st]}: raw median", dec(f)[dec(mk)], dec(v)[dec(mk)], dict(color=c, width=0.5, alpha=55)))
            for st, c in (("pre", BLUE), ("post", REDC)):
                v = np.median(stack(D[w, ln, st], key), 0); ser.append((f"{NAME[st]}: median", dec(f)[dec(mk)], dec(v)[dec(mk)], dict(color=c, width=1.75 if key in FIT else 1.0)))
            xy(s, x, y, CW, CH, ser, *FX, LAB[key], RNG[ln][key], FMT[key], f"{w} {ln} {key}")
        rows = [["40 GHz", "before", "after", "same-site Δ"]]
        for key in LAB:
            p0, p1, dd = (np.median(at(stack(D[w, ln, "pre"], key), 40)), np.median(at(stack(D[w, ln, "post"], key), 40)), np.median(at(delta(w, ln, key), 40)))
            fm, fd = {"S21": ("%.2f", "%+.2f"), "S11": ("%.1f", "%+.3f*"), "alpha": ("%.2f", "%+.2f"), "nm": ("%.3f", "%+.3f"), "Zc": ("%.1f", "%+.2f")}[key]
            rows.append([LAB[key].replace("RF attenuation ", ""), *[(q).replace("-", "−") for q in (fm % p0, fm % p1, fd % dd)]])
        x, y = POS[5]; table(s, x + 0.15, y + 0.12, CW - 0.35, rows, [1.35, .9, .9, 1.15], size=10.5, row_h=0.32)
        text(s, x + 0.13, y + 2.12, CW - 0.3, 0.55, ["before, after: median of all devices, ±1 GHz average", "same-site Δ: median over the sites measured twice; * linear |S_{11}|"], size=9, color=MUTED, sa=1)
        note(s, HOWTO)

# ---------------------------------------------------------------- 2. one slide per parameter
HEAD = dict(S21="|S_{21}|: better transmission from 20 to 50 GHz on every wafer", S11="|S_{11}|: small changes, with opposite sign from wafer to wafer",
            alpha="Attenuation: lower above 20 GHz on every wafer", nm="Microwave index: unchanged within 0.01", Zc="Impedance: unchanged within 0.7 Ω above 5 GHz")
for key in LAB:
    s = new(); title(s, HEAD[key], "Top: medians before and after. Bottom: change of the same site, median over 7–8 sites")
    legend(s, 1.42, [("line", WC[w], w, {}) for w in WAFERS] + [("line", GREY, "before (top)", {"dash": MSO_LINE.DASH}), ("line", GREY, "after (top)", {}), ("band", GREY, "middle half of sites (bottom)", {})])
    text(s, 9.55, 1.42, 3.5, 0.3, "D2 of 6IS0002: other design (lateral walls)", size=10.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    for j, ln in enumerate(LINES):
        x = 0.4 + 6.35 * j; mk = m5 if key in FIT else f > 0; md = f >= 2 if key in FIT else f > 0; ser = []
        for w in WAFERS:
            for st in ("pre", "post"):
                v = np.median(stack(D[w, ln, st], key), 0); v = smooth(v) if key == "S21" else v
                ser.append((f"{w} {NAME[st]}", dec(f)[dec(mk)], dec(v)[dec(mk)], dict(color=WC[w], width=1.5 if key != "S11" else 1.0, dash=MSO_LINE.DASH if st == "pre" else None)))
        xy(s, x, 1.75, 6.2, 2.8, ser, *FX, f"{ln}: " + LAB[key].replace("RF attenuation ", ""), RNG[ln][key], FMT[key], f"{ln} {key} medians")
        ser = []
        for w in WAFERS:
            d = delta(w, ln, key); ser.append((f"{w}: middle half of the sites", *zigzag(np.percentile(d, [25, 75], axis=0), md), dict(color=WC[w], width=1.25, alpha=22)))
        ser.append(ZERO)
        for w in WAFERS:
            d = np.median(delta(w, ln, key), 0); ser.append((f"{w}: median change", dec(f)[dec(md)], dec(d)[dec(md)], dict(color=WC[w], width=2)))
        xy(s, x, 4.55, 6.2, 2.8, ser, *FX, f"{ln}: " + DLAB[key], DRNG[key], DFMT[key], f"{ln} {key} change")
    note(s, HOWTO + " S21 medians and the S21, S11 changes: average over ±1 GHz. α, n_m, Z0: physical fits; changes shown from 2 GHz, where the fits are well constrained.")

# ---------------------------------------------------------------- 3. origin of the changes
R0, dR, cats, sr, sh, rel, exp = {}, {}, [], [], [], [], []
for ln in LINES:
    for w in WAFERS:
        a, b = D[w, ln, "pre"], D[w, ln, "post"]; c = [k for k in b if k in a]
        r0, r1 = (np.array([q[k]["Rdc"] for k in c]) for q in (a, b)); R0[w, ln], dR[w, ln] = r0, r1 - r0; q = (f > 1.5) & (f < 2.5)
        z = np.array([[(v1 - v0)[q].mean() for v0, v1 in zip(rg(a[k]), rg(b[k]))] for k in c]); cats.append(f"{ln} {w[-4:]}"); sr.append(np.median(z[:, 0])); sh.append(np.median(z[:, 1]))
        rel.append(np.median(100 * at(delta(w, ln, "alpha"), 40) / np.array([at(a[k]["alpha"], 40) for k in c]))); exp.append(-(1 - np.sqrt(np.median(r1 / r0))) * 100)
p = np.polyfit(np.concatenate(list(R0.values())), np.concatenate(list(dR.values())), 1)
s = new(); title(s, "The gold resistance falls by 9–10 % on every wafer and line", "Part of the RF gain is lost to extra shunt loss on 6IS0001 and 6IS0003")
XS = (0.35, 4.6, 8.85)
for x, t in zip(XS, ("Resistance, 8 mm, ≤ 0.3 GHz (per site)", "Loss at 2 GHz, split into two parts", "Loss at 40 GHz")): text(s, x + 0.1, 1.55, 4.0, 0.35, t, size=14, bold=True, color=NAVY)
ser = [(f"{w} {ln}", R0[w, ln], dR[w, ln], dict(color=WC[w], marker=XL_MARKER_STYLE.CIRCLE if ln == "D1" else XL_MARKER_STYLE.SQUARE)) for ln in LINES for w in WAFERS]
ser.append(("linear fit", [0, 15], np.polyval(p, [0, 15]), dict(color=BLACK, width=1, dash=MSO_LINE.DASH)))
xy(s, XS[0], 2.6, 4.15, 3.5, ser, "Resistance before the bake (Ω)", (0, 15, 5), "Change after the bake (Ω)", (-1.6, 0.2, 0.2), "0.0", "resistance")
bars(s, XS[1], 2.6, 4.15, 3.5, cats, [("series loss (metal)", sr, GOLD), ("shunt loss (dielectric, substrate)", sh, STEEL)], "Change after the bake (dB/cm)", (-.12, .12, .04), "0.00", "series and shunt loss")
bars(s, XS[2], 2.6, 4.15, 3.5, cats, [("measured", rel, NAVY), ("expected from the metal alone", exp, C("B9BEC9"))], "Change of α after the bake (%)", (-7, 0, 1), "0", "loss at 40 GHz")
legend(s, 1.95, [("dot", WC[w], w, {}) for w in WAFERS], x0=XS[0] + 0.1, size=10); legend(s, 2.25, [("dot", GREY, "D1", {}), ("dot", GREY, "D2", {"shape": MSO_SHAPE.RECTANGLE}), ("line", BLACK, "fit: −9.8 % of R", {"width": 1, "dash": MSO_LINE.DASH})], x0=XS[0] + 0.1, size=10)
B100 = {"alpha": 100}
legend(s, 1.95, [("band", GOLD, "series loss (metal)", B100)], x0=XS[1] + 0.1, size=10); legend(s, 2.25, [("band", STEEL, "shunt loss (dielectric, substrate)", B100)], x0=XS[1] + 0.1, size=10)
legend(s, 1.95, [("band", NAVY, "measured, median over sites", B100)], x0=XS[2] + 0.1, size=10); legend(s, 2.25, [("band", C("B9BEC9"), "expected from the metal alone (∝ √ρ)", B100)], x0=XS[2] + 0.1, size=10)
text(s, 0.6, 6.25, 12.2, 0.9, ["- Drop proportional to the resistance (offset +0.02 Ω): the gold improved, not the contacts", "- No unbaked wafer re-measured: changes common to a whole measuring session cannot be separated from the bake"], size=13)
note(s, HOWTO + " Bars: median over the sites measured twice.")

s = new(); title(s, "S_{11} change: likely probe, pads or calibration, not the line", "Imaginary part of the change of S_{11}, median over sites, ±3.75 GHz average")
legend(s, 1.5, [("line", GREY, "line D1", {}), ("line", GREY, "line D2", {"dash": MSO_LINE.DASH})])
for x, w in zip(XS, WAFERS):
    ser = []
    for ln in LINES:
        a, b = D[w, ln, "pre"], D[w, ln, "post"]; d = np.median(smooth(np.array([(b[k]["s"][:, 0, 0] - a[k]["s"][:, 0, 0]).imag for k in b if k in a]), 3.75), 0); m = dec(f) <= 56
        ser.append((f"{w} {ln}", dec(f)[m], dec(d)[m], dict(color=WC[w], width=2.25, dash=MSO_LINE.DASH if ln == "D2" else None)))
    ser.append(ZERO); text(s, x + 0.1, 1.9, 4, 0.35, w, size=14, bold=True, color=WC[w]); xy(s, x, 2.25, 4.15, 3.6, ser, *FX, "Im ΔS_{11}", (-.04, .04, .02), "0.00", f"{w} change of S11")
text(s, 0.6, 6.1, 12.2, 0.9, ["- 6IS0001 and 6IS0003: same change on two different lines, opposite sign between the wafers", "- 6IS0002: the two lines differ; its D2 has another design (lateral walls)"], size=13)
note(s, HOWTO)
out = os.path.join(H, "..", "Istanbul_V1_before_after_bake.pptx"); prs.save(out); print(os.path.getsize(out) / 1e6, "MB", len(prs.slides), "slides", sum(sh.has_chart for sl in prs.slides for sh in sl.shapes), "charts")
