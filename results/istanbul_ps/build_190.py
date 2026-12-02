import sys, os, shutil, json
import numpy as np
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; E = json.load(open(C + "eq.json")); c = E["c"]; first_new = len(prs.slides)
s = new("ΔL for R = 190 Ω across the width range", f"From R(w, ΔL) = {c:.2f} · ΔL / w · 10 points, w = 9.6–13.3 µm")
rows = [["w (µm)", "ΔL (µm)"]] + [[f"{wv:.2f}", f"{190*wv/c:.1f}" + (" *" if 190*wv/c < 161 else "")] for wv in np.linspace(9.6, 13.3, 10)]
table(s, rows, 0.6, 1.8, 4.4, [2.2, 2.2], size=13, row_h=0.4)
image(s, C + "eq_190.png", 5.6, 2.0, w=4.4)
text(s, 5.6, 3.6, 7.2, 0.5, [("* ΔL below 161 µm: shorter than the shortest measured structure (extrapolation in ΔL)", {"size": 13, "color": MUT})])
b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.6), Inches(4.4), Inches(6.9), Inches(1.45))
b.fill.solid(); b.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC); b.line.color.rgb = RGBColor(0xC0, 0x39, 0x2B); b.line.width = Pt(2)
text(s, 5.85, 4.55, 6.5, 1.7, [("Suggested correction (IS3 mask, w = 12.8 µm)", {"size": 15, "bold": True, "color": RGBColor(0xC0, 0x39, 0x2B), "space": 8}),
    (f"w = 12.8 µm  →  ΔL = {190*12.8/c:.1f} µm", {"size": 26, "bold": True, "space": 6}),
    ("current design: ΔL = 217 µm → 238 Ω measured", {"size": 13, "color": MUT})])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "slide_dL190.pptx"); print("ok")
