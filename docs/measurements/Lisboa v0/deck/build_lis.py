"""Lisboa v0 D1/D2 deck: the user's 5 introductory slides + result slides. Figures: lis_deck_figs.py and
../analysis/lis_step4_figs.py. Output: ../Lisboa_v0_D1_D2_robustness.pptx"""
from deck_helpers import *

def icons(s, x, y, w=2.4, lines=("D1b", "D1n", "D2b", "D2n"), gap=0.06, cols=1, colgap=0.15):
    for k, n in enumerate(lines):
        p = os.path.join(IMG, f"icon_{n}.png"); W_, H_ = Image.open(p).size; h = w * H_ / W_
        s.shapes.add_picture(p, Inches(x + (k % cols) * (w + colgap)), Inches(y + (k // cols) * (h + gap)), Inches(w), Inches(h))

def msg(s, x, y, w, h, t, col=NAVY, size=14):
    rect(s, x, y, w, h, fill=CARD); text(s, x + 0.15, y + 0.05, w - 0.3, h - 0.1, t, size=size, color=col, bold=True, anchor=MSO_ANCHOR.MIDDLE)

# 6 designs and assumptions
s = new(); title(s, "Two designs: buffered (6IS0004/5) and buffer-less (6IS0001)", "6IS0001: MTX v0.01 mask, other geometry, electrodes directly on LN")
icons(s, 0.5, 1.7, w=2.9, cols=2, gap=0.35)
msg(s, 6.5, 1.65, 6.35, 1.0, "Wafer-to-wafer statistics: 6IS0004 and 6IS0005 only; 6IS0001 compared as a design variant", size=14)
msg(s, 6.5, 2.85, 6.35, 1.0, "Buffer and geometry change together: their effects are not separable from these measurements", size=14)
text(s, 6.55, 4.1, 6.3, 2.6, ["**Assumptions and data checks**",
     "- Length 8 mm assumed (not on the layout slides): S21 delay 59–61 ps, as the 8 mm Istanbul lines",
     "- Byte-identical files excluded (field of the copy unknown): 6IS0001 F9/F10 D1, 6IS0005 F2/F4 D2",
     "- Fields 3 and 15 not measured (partially cut); tee dimensions: slides 4–5"], size=12, color=INK)
text(s, 0.6, 4.3, 5.8, 0.4, "Cross-sections at a common horizontal scale; buffer thickness not to scale", size=11, color=MUTED)

# 7 raw data
s = new(); title(s, "Raw S-parameters: half of the buffered D2 lines are shorted", "8 mm lines, two probe pads; 14 fields per wafer, 3 wafers")
fig(s, "sparams.png", 0.5, 1.5, 8.6, 5.4)
icons(s, 9.35, 1.5, w=1.7, cols=2, colgap=0.1, gap=0.15)
stat(s, 9.35, 3.0, 1.7, 1.75, "14 / 28", "D2 shorted, buffered", col=RED, bsize=24)
stat(s, 11.15, 3.0, 1.7, 1.75, "0 / 28", "D2 shorted, buffer-less", bsize=24)
msg(s, 9.35, 4.95, 3.5, 0.9, "D1: 1/28 shorted (buffered), 0/14 buffer-less", size=12)
msg(s, 9.35, 6.0, 3.5, 0.9, "Working lines: buffer-less D2 loses less at 40–60 GHz", size=12)

# 8 shorts
s = new(); title(s, "Shorts: signal to ground, mostly within 1 mm of a pad", "Position from the DC resistance seen at each port, checked by time-domain reflection")
fig(s, "shorts.png", 0.5, 1.5, 12.35, 4.2)
msg(s, 0.5, 5.85, 4.0, 1.1, "Γ(40 MHz) = −0.74 to −1.00: short (an open gives +1)", size=13)
msg(s, 4.65, 5.85, 4.0, 1.1, "d = Z_{port} / 1.0 Ω/mm; time-domain check within 0.8 mm", size=13)
msg(s, 8.8, 5.85, 4.05, 1.1, "Gold residue fits 0/28 at 4.2 µm gap, not D1 at 3.4 µm (1/28): inspect D2 near the pads", col=RED, size=12)

# 9 buffered wafers: variation
s = new(); title(s, "Buffered wafers agree; the field pattern is weak", "D1: variance split over 6IS0004 and 6IS0005 (13 fields each)")
fig(s, "variance_D1.png", 0.5, 1.5, 7.6, 4.1)
fig(s, "field_maps_D1.png", 8.25, 1.5, 4.6, 4.1)
icons(s, 0.6, 5.75, w=2.2, lines=("D1b", "D2b"))
table(s, 3.0, 5.75, 5.6, [["D2 (working)", "6IS0004 (n 7)", "6IS0005 (n 5)", "Welch p"], ["n_{m} 20 GHz", "2.44 ± 0.04", "2.44 ± 0.01", "0.87"],
      ["Re Z_{c} 20 GHz (Ω)", "54.5 ± 1.2", "55.4 ± 0.6", "0.16"], ["EO 60 GHz (dB)", "−3.13 ± 0.51", "−3.11 ± 0.17", "0.95"]], [1.8, 1.35, 1.35, 1.0], size=10.5, row_h=0.3)
msg(s, 8.8, 5.75, 4.05, 1.2, "D1 field offsets: p_{F} 0.03–0.3, rank correlation 0.2–0.55 between wafers", size=12)

# 10 buffer-less vs buffered
s = new(); title(s, "Buffer-less vs buffered: lower n_{m}, higher Z_{c}, lower loss", "Single 8 mm length: pads are included in the extracted line")
fig(s, "line_params.png", 0.5, 1.5, 9.0, 5.4)
icons(s, 9.7, 1.5, w=1.55, cols=2, colgap=0.05, gap=0.15)
table(s, 9.7, 2.85, 3.15, [["20 GHz", "D1", "D2"], ["n_{m}", "2.24 / 2.32", "2.28 / 2.44"], ["Z_{c} (Ω)", "51.4 / 50.2", "58.9 / 54.9"], ["α (dB/cm)", "2.93 / 3.13", "3.04 / 3.51"]],
      [0.95, 1.1, 1.1], size=10.5, row_h=0.33)
text(s, 9.7, 4.25, 3.2, 0.5, "buffer-less / buffered; mean of the working fields", size=10, color=MUTED)
msg(s, 9.7, 4.85, 3.15, 1.0, "D2: n_{m} +0.16, Z_{c} −4 Ω, loss +15 % with buffer", size=12)
msg(s, 9.7, 6.0, 3.15, 0.9, "Gap, widths and buffer change together", col=MUTED, size=12)

# 11 EO
s = new(); title(s, "EO at 60 GHz: buffered D2 1.1 dB lower", "n_{g} = 2.27 assumed (Istanbul value), 50 Ω source and load, 8 mm")
fig(s, "eo_wafers.png", 0.5, 1.5, 8.4, 3.05)
for k, n in enumerate(("D1b", "D1n", "D2b", "D2n")): icons(s, 0.55 + k * 2.1, 4.65, w=2.0, lines=(n,))
fig(s, "eo_attribution.png", 9.05, 1.5, 3.8, 3.6)
text(s, 9.1, 5.1, 3.8, 0.6, "6IS0001 F8 D2 (buffer-less) with the 6IS0004 F8 D2 (buffered) value, one parameter at a time", size=11, color=MUTED)
stat(s, 0.5, 5.45, 2.7, 1.45, "−1.7 / −3.1 dB", "D2 EO at 60 GHz: buffer-less / buffered", bsize=22)
stat(s, 3.35, 5.45, 2.7, 1.45, "−1.6 / −1.8 dB", "D1 EO at 60 GHz: buffer-less / buffered", bsize=22)
msg(s, 6.2, 5.45, 2.7, 1.45, "D2 buffered n_{m} 2.44 vs n_{g} 2.27", size=13)
msg(s, 9.05, 5.8, 3.8, 1.1, "n_{m} explains 0.67 of the 1.07 dB", size=14)

# 12 conclusions
s = new(); title(s, "Conclusions")
card(s, 0.5, 1.45, 6.1, 2.6, "Shorts (buffered D2)", ["7/14 per wafer, signal to ground, mostly ≤ 1 mm from a pad", "None on buffer-less D2, 1/28 on buffered D1"], hc=RED, size=15)
card(s, 6.75, 1.45, 6.1, 2.6, "Variation (buffered, working lines)", ["Wafers agree: D1 |S_{21}| within 0.05 dB, D2 Welch p ≥ 0.16", "Field pattern weak (D1 p_{F} 0.03–0.3)"], size=15)
card(s, 0.5, 4.3, 6.1, 2.6, "Buffer-less vs buffered", ["D2: n_{m} 2.28 vs 2.44, Z_{c} 58.9 vs 54.9 Ω, loss −13 %", "D2 EO at 60 GHz −1.7 vs −3.1 dB, mostly velocity mismatch"], size=15)
card(s, 6.75, 4.3, 6.1, 2.6, "Open", ["Microscope inspection of the D2 gaps near the pads", "Line length and Lisbon n_{g} to confirm (8 mm, 2.27 assumed)", "Buffer vs geometry: simulation (femwell) to separate"], hc=RED, size=15)

out = os.path.join(HERE, "..", "Lisboa_v0_D1_D2_robustness.pptx"); prs.save(out); print("saved", os.path.abspath(out))
