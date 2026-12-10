import sys, os, shutil, numpy as np
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; first_new = len(prs.slides); RED = RGBColor(0xC0, 0x39, 0x2B)
cw = {"6IS0001": 13.680, "6IS0002": 13.516, "6IS0003": 13.991}; c = sum(cw.values()) / 3
s = new("ΔL for R = 190 Ω across the width range", f"R = c̄ · ΔL / w · c̄ = {c:.2f} Ω = average of the 3 wafers (13.68, 13.52, 13.99) · w = 9.6–13.3 µm")
fm = lambda v: f"{v:.1f}" + (" *" if v < 161 else "")
rows = [["w (µm)", "ΔL for 190 Ω", "ΔL for 211.1 Ω"]] + [[f"{wv:.2f}", fm(190*wv/c), fm(190/0.9*wv/c)] for wv in np.linspace(9.6, 13.3, 10)]
table(s, rows, 0.5, 1.8, 5.4, [1.3, 1.7, 2.4], size=13, row_h=0.4)
image(s, C + "eq_avg.png", 6.2, 1.85, w=4.9)
text(s, 6.2, 3.3, 6.8, 0.9, [("R_design = 190 / 0.9 = 211.1 Ω: thicker TiN lowers R by 10 %", {"size": 13, "space": 4}),
    ("* ΔL below 161 µm: shorter than the shortest measured structure", {"size": 12, "color": MUT})])
bx = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.2), Inches(4.45), Inches(6.6), Inches(1.85))
bx.fill.solid(); bx.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC); bx.line.color.rgb = RED; bx.line.width = Pt(2)
text(s, 6.45, 4.58, 6.2, 1.7, [("Suggested correction: w = 12.8 µm", {"size": 15, "bold": True, "color": RED, "space": 6}),
    (f"ΔL = 211.1 × 12.8 / {c:.2f} = {190/0.9*12.8/c:.1f} µm", {"size": 26, "bold": True, "space": 6}),
    (f"without thickness correction: {190*12.8/c:.1f} µm · ±2 % wafer-to-wafer", {"size": 12, "color": MUT})])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "slide_dL190_avg.pptx"); print("ok", c)
