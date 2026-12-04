"""Istanbul V1 D1/D2 robustness deck: the user's 5 introductory slides + result slides. Figures: ist_deck_figs.py and
../analysis/ist_step3_figs.py. Output: ../Istanbul_V1_D1_D2_robustness.pptx"""
from deck_helpers import *

def icons(s, x, y, w=2.4, lines=("D1", "D2", "D2w"), gap=0.08):
    for k, n in enumerate(lines):
        p = os.path.join(IMG, f"icon_{n}.png"); W_, H_ = Image.open(p).size; h = w * H_ / W_
        s.shapes.add_picture(p, Inches(x), Inches(y + k * (h + gap)), Inches(w), Inches(h))

def msg(s, x, y, w, h, t, col=NAVY, size=14):
    rect(s, x, y, w, h, fill=CARD); text(s, x + 0.15, y + 0.05, w - 0.3, h - 0.1, t, size=size, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# 6 D2 is two structures
s = new(); title(s, "D2 is not the same structure on all wafers", "6IS0002 used another mask: lateral ground walls only on its D2")
icons(s, 0.7, 1.7, w=4.8)
table(s, 7.0, 1.75, 5.85, [["µm", "WS", "GAP", "WG", "walls"], ["D1, all wafers", "34.7", "4.45", "49.55", "–"], ["D2, 6IS0001 / 6IS0003", "9.7", "4.45", "33.85", "–"],
      ["D2, 6IS0002", "10.3", "3.85", "54", "20"]], [2.3, 0.85, 0.85, 0.9, 0.95], size=12, row_h=0.45, hl=(3,))
msg(s, 7.0, 4.0, 5.85, 1.2, "D2 wafer-to-wafer statistics: 6IS0001 and 6IS0003 only")
msg(s, 7.0, 5.4, 5.85, 1.2, "D2 of 6IS0002: compared as a design variant (\"D2 with walls\")")
text(s, 0.7, 6.2, 6.0, 0.6, "Cross-sections to scale (mask layouts). D1 assumed identical on all wafers: n_{m} and Z_{c} agree within 0.01 and 0.4 Ω.", size=11, color=MUTED)

# 7 raw data
s = new(); title(s, "Raw S-parameters: D2 with walls loses 1 dB less at 40 GHz", "8 mm lines, two probe pads; 15 fields per wafer, 3 wafers")
fig(s, "sparams.png", 0.5, 1.5, 8.6, 5.4)
icons(s, 9.45, 1.5, w=3.3)
msg(s, 9.35, 4.55, 3.5, 0.7, "D2, same design (6IS0001/3): curves overlap", size=13)
msg(s, 9.35, 5.35, 3.5, 0.7, "D1: wafers offset by ±0.3 dB, same shape", size=13)
msg(s, 9.35, 6.15, 3.5, 0.75, "Excluded (6IS0001, D2): field 8 open; field 3 +6 Ω series", col=MUTED, size=11)

# 8 variance split
s = new(); title(s, "D1 varies wafer to wafer; D2 field to field", "Variance split: value = mean + wafer offset + field offset + residual")
fig(s, "variance_split.png", 0.5, 1.5, 12.35, 4.6)
icons(s, 0.6, 6.25, w=2.1, lines=("D1",)); icons(s, 6.85, 6.25, w=2.1, lines=("D2",))
text(s, 2.9, 6.2, 3.8, 0.95, "D1 loss 3.18 / 2.85 / 3.56 dB/cm (6IS0001/2/3) with identical n_{m}, Z_{c}; D2 loss identical on 6IS0001 and 6IS0003", size=11, color=MUTED)
text(s, 9.1, 6.2, 3.8, 0.95, "D2 between wafers: 0.02–0.07 dB in |S_{21}|, 0.2 Ω in Z_{c}. σ_{W}, σ_{F}: standard deviation of wafer and field offsets", size=11, color=MUTED)

# 9 line parameters: the walls
s = new(); title(s, "D2 with lateral walls: lower Z_{c}, n_{m} and loss", "Single 8 mm length: pads are included in the extracted line (no second length to remove them)")
fig(s, "line_params.png", 0.5, 1.5, 9.0, 5.4)
icons(s, 9.75, 1.55, w=3.1, lines=("D2", "D2w"))
table(s, 9.7, 3.45, 3.15, [["D2, 20 GHz", "6IS0001/3", "walls"], ["Z_{c} (Ω)", "59.9", "55.9"], ["n_{m}", "2.33", "2.28"], ["α (dB/cm)", "4.10", "3.65"],
      ["|S_{21}| 40 GHz", "−5.41 dB", "−4.38 dB"]], [1.35, 0.95, 0.85], size=11, row_h=0.33)
msg(s, 9.7, 5.2, 3.15, 0.8, "Per unit length: L −9 %, C +5 %, loss −11 %", size=13)
msg(s, 9.7, 6.1, 3.15, 0.8, "Narrower gap, wider signal and ground, walls: effects not separable here", col=MUTED, size=11)

# 10 field to field
s = new(); title(s, "Field to field: recurrent pattern, small amplitude", "Deviation from the wafer mean, fields as placed on the reticle map (slide 2)")
fig(s, "field_maps_slide.png", 0.5, 1.5, 8.9, 4.6)
icons(s, 9.95, 1.45, w=2.65)
stat(s, 9.65, 3.95, 1.5, 1.2, "0.43 Ω", "σ_{F}, D2 Z_{c}", bsize=24)
stat(s, 11.3, 3.95, 1.55, 1.2, "0.05 dB", "σ_{F}, D1 EO", bsize=24)
msg(s, 9.65, 5.3, 3.2, 0.85, "Same pattern on all wafers, also D2 with walls: rank correlation 0.6–0.9", size=12)
msg(s, 0.5, 6.25, 12.35, 0.7, "Not separable from probing order if fields were measured in the same sequence on every wafer", col=RED, size=13)

# 11 EO
s = new(); title(s, "EO: −3 dB bandwidth is not robust, EO at 60 GHz is", "n_{g} = 2.27, 50 Ω source and load, 8 mm")
fig(s, "eo_wafers.png", 0.5, 1.5, 8.4, 3.05)
for k, n in enumerate(("D1", "D2", "D2w")): icons(s, 0.55 + k * 2.8, 4.6, w=2.6, lines=(n,))
fig(s, "eo_attribution.png", 9.05, 1.5, 3.8, 3.6)
text(s, 9.1, 5.1, 3.8, 0.6, "6IS0001 field 7 (D2) with the value of 6IS0002 field 7 (D2 with walls), one parameter at a time", size=11, color=MUTED)
stat(s, 0.5, 5.45, 2.7, 1.45, "65 / 87 GHz", "−3 dB BW: D2 / D2 with walls (beyond the data)", col=MUTED, bsize=24)
stat(s, 3.35, 5.45, 2.7, 1.45, "−2.8 / −2.3 dB", "EO at 60 GHz: D2 / D2 with walls", bsize=24)
msg(s, 6.2, 5.45, 2.7, 1.45, "0.5 dB at 60 GHz → 22 GHz of BW: flat response", size=13)
msg(s, 9.05, 5.8, 3.8, 1.1, "Walls: loss explains 0.40 of the 0.60 dB", size=14)

# 12 conclusions
s = new(); title(s, "Conclusions")
card(s, 0.5, 1.45, 6.1, 2.6, "Wafer to wafer", ["D2 (same design): 0.02–0.07 dB in |S_{21}|, 0.2 Ω in Z_{c}", "D1: loss differs (2.85–3.56 dB/cm at 20 GHz), n_{m}, Z_{c} identical"], size=15)
card(s, 6.75, 1.45, 6.1, 2.6, "Field to field (recurrent, small)", ["D2 Z_{c} σ 0.43 Ω, D1 EO σ 0.05 dB, α σ 0.07–0.11 dB/cm", "Larger only for |S_{11}| (σ 0.35–0.7 dB)"], hc=ORANGEC, size=15)
card(s, 0.5, 4.3, 6.1, 2.6, "Lateral walls (6IS0002 D2)", ["Z_{c} −4 Ω, n_{m} −0.05, loss −11 %: EO +0.5 dB at 60 GHz", "EO at 60 GHz instead of the extrapolated −3 dB bandwidth"], size=15)
card(s, 6.75, 4.3, 6.1, 2.6, "Open", ["D1 loss differs between wafers, D2 does not: cause?", "Probing order: position vs drift", "Second line length for pad-free extraction"], hc=RED, size=15)

out = os.path.join(HERE, "..", "Istanbul_V1_D1_D2_robustness.pptx"); prs.save(out); print("saved", os.path.abspath(out))
