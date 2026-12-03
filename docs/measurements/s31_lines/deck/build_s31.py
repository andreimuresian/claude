"""S31 line measurements deck: the user's introductory slides (line_measured.pptx) + results.
Figures: s31_icons.py, s31_diagrams.py, s31_figs.py -> img/. Output: ../S31_line_measurements.pptx"""
from deck_helpers import *

def icons(s, lines, x, y, w=1.55, gap=0.08, cols=1):
    """small line sketches, stacked (or in columns)"""
    for k, n in enumerate(lines):
        p = os.path.join(IMG, f"icon_L{n}.png"); W, H = Image.open(p).size; h = w * H / W
        cx = x + (k % cols) * (w + 0.15); cy = y + (k // cols) * (h + gap) if cols > 1 else y + k * (h + gap)
        s.shapes.add_picture(p, Inches(cx), Inches(cy), Inches(w), Inches(h))

def msg(s, x, y, w, h, t, col=NAVY, size=15):
    rect(s, x, y, w, h, fill=CARD); text(s, x + 0.15, y + 0.05, w - 0.3, h - 0.1, t, size=size, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# 8 bend comparison (user's slide, as image)
s = new(); p = os.path.join(IMG, "bend_comparison_slide.png"); s.shapes.add_picture(p, 0, 0, prs.slide_width, prs.slide_height)

# 9 what is extracted from what
s = new(); title(s, "Analysis chain")
rows = [((0, 2, 4, 6), "Two lengths, two pads", "line γ, Z_{c} + pads (pad-free)"), ((1, 3, 5, 7), "Terminated twins", "termination Z_{T}"),
        ((8, 10), "Two bends, two pads", "bend block B (standard, bridged)"), ((9, 11, 12, 13), "Terminated, bends", "check: S_{22} predicted")]
for i, (ls, head, out) in enumerate(rows):
    y = 1.45 + i * 1.42
    icons(s, ls, 0.55, y, w=1.25, cols=4, gap=0.05)
    text(s, 6.3, y + 0.12, 2.6, 0.5, head, size=14, color=MUTED)
    arrow(s, 8.9, y + 0.2, 0.7, 0.35); msg(s, 9.75, y + 0.02, 3.1, 0.7, out, size=14)
eqimg(s, "eq_2L", 0.6, 7.0 - 0.45, 0.35)

# 10 line parameters
s = new(); title(s, "Line parameters: standard vs tee-rail etched", "Pad-free (two lengths), fields 0 (solid) and 4 (dashed)")
fig(s, "params_cells.png", 0.5, 1.5, 12.35, 3.75)
icons(s, (0, 2), 0.6, 5.45, w=1.3); icons(s, (4, 6), 2.1, 5.45, w=1.3)
msg(s, 3.75, 5.5, 4.45, 1.3, "Etched rails: n_{m} 2.23 → 2.45, Z_{c} +3 Ω; loss unchanged")
msg(s, 8.4, 5.5, 4.45, 1.3, "Si-substrate etch still to come: lowers n_{m}, raises Z_{c}", col=MUTED, size=14)
note(s, "Two-length route: T(L2) T(L0)^-1 = P L(8.45 mm) P^-1 removes identical pads. Field 4: 7 % more loss and +0.016 n_m than field 0 (cell 1).")

# 11 length scaling
s = new(); title(s, "Line model scales with length", "L0 (8 mm) model extrapolated to 16.45 mm vs measured L2")
fig(s, "length_check.png", 0.5, 1.5, 10.6, 3.3)
icons(s, (0, 2), 11.3, 1.7, w=1.5)
stat(s, 0.5, 5.05, 4.0, 1.9, "0.25 dB", "|S_{21}| rms error, L0 model vs L2 (0.5–45 GHz)")
stat(s, 4.67, 5.05, 4.0, 1.9, "2–3 GHz", "EO bandwidth error at 16.45 mm (57.5 / 62.9 GHz measured)")
stat(s, 8.84, 5.05, 4.01, 1.9, "1 GHz", "same check, etched cell (L4 → L6, 29 GHz)", col=ORANGEC)

# 12 EO bandwidth
s = new(); title(s, "EO bandwidth (n_{g} = 2.27, 50 Ω source and load)")
fig(s, "eo_bars.png", 0.5, 1.45, 7.6, 4.3)
icons(s, (0, 2, 4, 6), 8.5, 1.6, w=1.5)
msg(s, 8.4, 4.2, 4.45, 0.75, "Hatched: beyond 60 GHz, extrapolated", col=MUTED, size=13)
msg(s, 8.4, 5.1, 4.45, 1.3, "Etched: half the bandwidth (n_{m} 2.45 vs n_{g} 2.27) until the Si etch", col=ORANGEC, size=14)

# 13 simulation vs measurement (line)
s = new(); title(s, "Line: CST simulation vs measurement", "Standard line (L0/L2) vs the CST line of the equaliser study")
fig(s, "sim_vs_meas.png", 0.5, 1.5, 12.35, 3.75)
table(s, 0.5, 5.45, 5.6, [["µm", "WS", "GAP", "WG"], ["CST (equaliser study)", "34.7", "4.45", "49.55"], ["S31 line", "35", "4.15", "49.85"]], [2.3, 1.1, 1.1, 1.1], size=12, row_h=0.42)
stat(s, 6.35, 5.35, 2.05, 1.6, "±0.01", "n_{m}")
stat(s, 8.55, 5.35, 2.05, 1.6, "+1.8 Ω", "Z_{c}, measured higher")
stat(s, 10.75, 5.35, 2.1, 1.6, "×2", "α, measured higher", col=RED)
note(s, "20/40/60 GHz, CST: alpha 1.72/2.56/3.22 dB/cm, n 2.235/2.220/2.215, Zc 42.5/42.3/42.3; measured (fields 0/4): alpha 3.9-4.3/5.2-5.5/6.3-6.4, n 2.232-2.250/2.211-2.223/2.203-2.214, Zc 44.0-44.4. To check: does the CST model include the Si-substrate etch, and its conductor model (conductivity, thickness)?")

# 14 termination and S22 pairs
s = new(); title(s, "Termination ≈ 49 Ω; terminated twins match", "|S_{22}|: two pads (navy) vs termination (red)")
fig(s, "s22_pairs.png", 0.5, 1.5, 12.35, 3.0)
for k, (a_, b_) in enumerate(((0, 1), (2, 3), (8, 9), (10, 11))):
    icons(s, (a_, b_), 1.05 + k * 3.05, 4.6, w=1.25, cols=2)
msg(s, 0.5, 5.55, 6.0, 1.3, "Termination de-embedded from S_{22} through pad and line: Z_{T} = 48.5–50 Ω, −1.3 to −2.9 Ω reactive (all cells, both fields)", size=14)
msg(s, 6.85, 5.55, 6.0, 1.3, "8 mm pairs: only the nulls move (far-end pad vs termination)", col=MUTED, size=13)

# 15 isolating the bend
s = new(); title(s, "Isolating the bend from the straight line", "L8: two pads, three straight segments, two identical bends")
icons(s, (8,), 0.6, 1.45, w=1.6)
fig(s, "bend_chain.png", 2.4, 1.45, 10.45, 2.0)
y = 3.75
for nm, hh in (("eq_T8", 0.42), ("eq_M", 0.46), ("eq_B", 0.42), ("eq_th", 0.8), ("eq_lb", 0.42)):
    eqimg(s, nm, 0.7, y, hh); y += hh + 0.12
msg(s, 9.3, 3.75, 3.55, 1.45, "B = equivalent line: own n_{b}, Z_{b}, loss — not only delay + attenuation", size=14)
msg(s, 9.3, 5.35, 3.55, 1.45, "Includes arc, 2 × (50 + 224.34) µm raised, tee-free stretches", col=MUTED, size=13)

# 16 bend vs CST
s = new(); title(s, "Bend: measurement vs CST", "Same bend geometry in layout and in the CST model")
fig(s, "bend_vs_cst.png", 0.5, 1.45, 12.35, 3.35)
icons(s, (8, 10), 0.6, 4.95, w=1.45)
table(s, 2.3, 4.95, 5.0, [["Bend", "CST", "S31"], ["radius", "102.5 µm", "102.5 µm"], ["raised straight", "224.34 µm", "224.34 µm"],
      ["transition", "50 µm", "50 µm"], ["WS / GAP / WG", "34.7 / 4.8 / 49.35", "34.7 / 4.8 / 49.35"]], [1.7, 1.65, 1.65], size=11, row_h=0.39)
stat(s, 7.55, 4.95, 1.7, 1.95, "5.3 ps", "delay: CST and measured")
stat(s, 9.4, 4.95, 1.7, 1.95, "1.8", "n_{b}; femwell raised 1.74")
stat(s, 11.25, 4.95, 1.6, 1.95, "0.2–0.35", "dB per bend (CST 0.1–0.3)", col=RED, bsize=24)
caption(s, 2.3, 6.93, 10.5, "Measured bend loss includes 2 × 129.5 µm tee-free line counted as loaded line: +0.1–0.2 dB vs CST below 20 GHz, within 0.05–0.1 dB above.")
note(s, "Measured block also holds the error of counting 2 x 129.5 um tee-free as loaded line and any loss difference between cells 1 and 3; below 20 GHz it is 0.1-0.2 dB above CST, above 20 GHz within 0.05-0.1 dB.")

# 17 bridges
s = new(); title(s, "Bridges: no measurable effect", "Same lengths and bends; only the integrated bridges differ")
fig(s, "bridges.png", 0.5, 1.45, 12.35, 3.35)
icons(s, (8, 10), 0.8, 4.95, w=1.45); icons(s, (9, 11), 4.95, 4.95, w=1.45); icons(s, (8, 10), 9.1, 4.95, w=1.45)
msg(s, 2.45, 5.0, 2.3, 1.9, "|S_{21}|: ≤ 0.05 dB for two bends", size=14)
msg(s, 6.6, 5.0, 2.3, 1.9, "|S_{22}|: within field spread", size=14)
msg(s, 10.75, 5.0, 2.1, 1.9, "bend block: same loss", size=14)
note(s, "Parasitic ground-to-ground mode: excited at the bend, but damped over 4.9-5.9 mm segments; CST predicted only 0.03 dB EO effect on long lines. Bridges suppress conversion; their benefit should appear in short structures (trapped mode) or in EO, not in these S-parameters.")

# 18 validation
s = new(); title(s, "Check: line + bend + termination predict S_{22}", "Bends from L8 / L10; L13 with femwell tee-free and raised sections")
fig(s, "validation.png", 0.5, 1.45, 12.35, 3.0)
for k, n in enumerate((9, 11, 12, 13)): icons(s, (n,), 1.4 + k * 3.05, 4.55, w=1.45)
stat(s, 0.5, 5.45, 3.0, 1.5, "0.7–2.2 dB", "rms, L9 L11 L12 (1–45 GHz)")
stat(s, 3.65, 5.45, 3.0, 1.5, "1.2–1.5 dB", "rms, L13 (actual geometry)")
table(s, 6.9, 5.45, 5.95, [["femwell, 20 GHz", "n_{m}", "Z_{0}", "α (dB/cm)"], ["tee-free (52 / 129.5 µm)", "2.05", "36.8 Ω", "2.9"], ["raised (bend, 399 µm)", "1.74", "45.5 Ω", "2.3"]], [2.6, 1.0, 1.15, 1.2], size=11.5, row_h=0.45)

# 19 conclusions
s = new(); title(s, "Conclusions")
card(s, 0.5, 1.45, 3.95, 2.6, "Line", ["Pad-free extraction; L0 model predicts L2 (0.25 dB, EO ±3 GHz)", "Etched rails: n_{m} 2.45 → Si etch needed"], size=13)
card(s, 4.69, 1.45, 3.95, 2.6, "Bend", ["Extracted from L8: 5.3 ps, n_{b} 1.8, 0.2–0.35 dB", "Agrees with CST and femwell"], size=13)
card(s, 8.88, 1.45, 3.97, 2.6, "Bridges", ["No measurable change in S_{21}, S_{22} or bend loss"], size=13)
card(s, 0.5, 4.3, 6.1, 2.6, "Model", ["Line + bend + termination (49 Ω) predicts L9, L11, L12, L13 S_{22} within 0.7–2.2 dB"], size=13)
card(s, 6.75, 4.3, 6.1, 2.6, "Open", ["CST loss ×2 below measurement: conductor model?", "Does the CST line include the Si etch?", "EO measurement of L13 (equaliser)"], hc=RED, size=13)

out = os.path.join(HERE, "..", "S31_line_measurements.pptx"); prs.save(out); print("saved", os.path.abspath(out))
