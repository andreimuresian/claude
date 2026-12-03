"""Istanbul V1 D1/D2 robustness deck: the user's 5 introductory slides + result slides. Figures: ist_deck_figs.py and
../analysis/ist_step3_figs.py. Output: ../Istanbul_V1_D1_D2_robustness.pptx"""
from deck_helpers import *

def icons(s, x, y, w=2.4, lines=("D1", "D2"), gap=0.1):
    for k, n in enumerate(lines):
        p = os.path.join(IMG, f"icon_{n}.png"); W_, H_ = Image.open(p).size; h = w * H_ / W_
        s.shapes.add_picture(p, Inches(x), Inches(y + k * (h + gap)), Inches(w), Inches(h))

def msg(s, x, y, w, h, t, col=NAVY, size=14):
    rect(s, x, y, w, h, fill=CARD); text(s, x + 0.15, y + 0.05, w - 0.3, h - 0.1, t, size=size, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# 6 raw data
s = new(); title(s, "Raw S-parameters: wafer 6IS0002 stands out on D2", "8 mm lines, two probe pads; 15 fields per wafer, 3 wafers")
fig(s, "sparams.png", 0.5, 1.5, 8.6, 5.4)
icons(s, 9.4, 1.6, w=3.4)
msg(s, 9.35, 3.3, 3.5, 1.15, "D2, 6IS0002: 1.1 dB less loss at 40 GHz, lower |S_{11}|")
msg(s, 9.35, 4.6, 3.5, 1.15, "D1: wafers offset by ±0.3 dB, same shape", size=13)
msg(s, 9.35, 5.9, 3.5, 1.0, "Excluded (6IS0001, D2): field 8 open; field 3 +6 Ω series", col=MUTED, size=12)

# 7 variance split
s = new(); title(s, "Variation is wafer to wafer, not field to field", "Variance split: value = mean + wafer offset + field offset + residual")
fig(s, "variance_split.png", 0.5, 1.5, 12.35, 4.6)
icons(s, 0.6, 6.25, w=2.1, lines=("D1",)); icons(s, 6.85, 6.25, w=2.1, lines=("D2",))
text(s, 2.9, 6.25, 3.8, 0.9, "σ_{W}, σ_{F}: standard deviation of the wafer and field offsets; S-parameters raw, α n_{m} Z_{c} from a single 8 mm length (pads included)", size=11, color=MUTED)
text(s, 9.1, 6.3, 3.8, 0.8, "Field-to-field share is large only where the total spread is small (D1 n_{m}, Z_{c}, EO)", size=11, color=MUTED)

# 8 line parameters
s = new(); title(s, "D2 on 6IS0002: lower L, higher C, lower loss", "Single 8 mm length: pads are included in the extracted line (no second length to remove them)")
fig(s, "line_params.png", 0.5, 1.5, 9.0, 5.4)
icons(s, 9.75, 1.6, w=3.1)
table(s, 9.7, 3.35, 3.15, [["D2, 20 GHz", "W1, W3", "W2"], ["Z_{c} (Ω)", "59.9", "55.9"], ["n_{m}", "2.33", "2.28"], ["α (dB/cm)", "4.1", "3.65"],
      ["|S_{21}| 0.1 GHz", "−1.10 dB", "−0.87 dB"]], [1.4, 0.9, 0.85], size=11, row_h=0.36)
msg(s, 9.7, 5.3, 3.15, 0.7, "Per unit length: L −9 %, C +5 %", size=13)
msg(s, 9.7, 6.1, 3.15, 0.8, "D1 n_{m}, Z_{c} unchanged: narrow D2 strip (to confirm with process data)", col=MUTED, size=11)

# 9 field to field
s = new(); title(s, "Field to field: recurrent pattern, small amplitude", "Deviation from the wafer mean, fields as placed on the reticle map (slide 2)")
fig(s, "field_maps_slide.png", 0.5, 1.5, 8.9, 4.6)
icons(s, 9.7, 1.6, w=3.1)
stat(s, 9.65, 3.3, 1.5, 1.5, "0.45 Ω", "σ_{F}, D2 Z_{c}", bsize=24)
stat(s, 11.3, 3.3, 1.55, 1.5, "0.05 dB", "σ_{F}, D1 EO", bsize=24)
msg(s, 9.65, 4.95, 3.2, 1.15, "Same pattern on 3 wafers: rank correlation 0.6–0.9", size=13)
msg(s, 0.5, 6.25, 12.35, 0.7, "Not separable from probing order if fields were measured in the same sequence on every wafer", col=RED, size=13)

# 10 EO
s = new(); title(s, "EO: −3 dB bandwidth is not robust, EO at 60 GHz is", "n_{g} = 2.27, 50 Ω source and load, 8 mm")
fig(s, "eo_wafers.png", 0.5, 1.5, 8.4, 3.6)
fig(s, "eo_attribution.png", 9.05, 1.5, 3.8, 3.6)
text(s, 9.1, 5.1, 3.8, 0.6, "D2, 6IS0001 field 7 with the 6IS0002 field 7 value of one parameter at a time", size=11, color=MUTED)
stat(s, 0.5, 5.35, 2.7, 1.55, "65 / 87 GHz", "D2 −3 dB BW: W1, W3 / W2 (W2 beyond the data)", col=MUTED, bsize=24)
stat(s, 3.35, 5.35, 2.7, 1.55, "−2.8 / −2.3 dB", "D2 EO at 60 GHz: W1, W3 / W2", bsize=24)
msg(s, 6.2, 5.35, 2.7, 1.55, "0.5 dB at 60 GHz → 22 GHz of BW: flat response", size=13)
msg(s, 9.05, 5.8, 3.8, 1.1, "Loss explains 0.40 of the 0.60 dB", size=14)

# 11 conclusions
s = new(); title(s, "Conclusions")
card(s, 0.5, 1.45, 6.1, 2.6, "Wafer to wafer (dominant)", ["80–99 % of the variance of S_{21}, α; D2 n_{m}, Z_{c}, EO", "D2 on 6IS0002: Z_{c} −4 Ω, n_{m} −0.05, α −12 %, EO +0.5 dB at 60 GHz"], size=15)
card(s, 6.75, 1.45, 6.1, 2.6, "Field to field (recurrent, small)", ["D2 Z_{c} σ 0.45 Ω, D1 EO σ 0.05 dB, α σ 0.07–0.12 dB/cm", "Larger only for |S_{11}| (σ 0.4–0.7 dB)"], hc=ORANGEC, size=15)
card(s, 0.5, 4.3, 6.1, 2.6, "Metric", ["EO at 60 GHz instead of the −3 dB bandwidth (extrapolated beyond 60 GHz)"], size=15)
card(s, 6.75, 4.3, 6.1, 2.6, "Open", ["Process data per wafer (metal thickness, signal width) for the D2 shift", "Probing order: position vs drift", "Second line length for pad-free extraction"], hc=RED, size=15)

out = os.path.join(HERE, "..", "Istanbul_V1_D1_D2_robustness.pptx"); prs.save(out); print("saved", os.path.abspath(out))
