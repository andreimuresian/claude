import sys, os, shutil
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; first_new = len(prs.slides); RED = RGBColor(0xC0, 0x39, 0x2B)
s = new("ΔL for R target considering thickness increase", "Process gives a thicker deposition, lowering the final resistance (estimate: −10%)")
image(s, C + "eq_thk1.png", 0.6, 1.75, w=6.6)
image(s, C + "eq_thk2.png", 0.6, 3.05, w=4.2)
table(s, [["Spec", "R target", "R design (÷ 0.9)", "ΔL at w = 12.0 µm", "ΔL at w = 12.8 µm"],
          ["Lower", "175 Ω", "194.4 Ω", "168.3 µm", "179.6 µm"], ["Nominal", "190 Ω", "211.1 Ω", "182.8 µm", "195.0 µm"], ["Upper", "205 Ω", "227.8 Ω", "197.2 µm", "210.3 µm"]],
      0.6, 4.6, 7.6, [1.2, 1.3, 1.7, 1.7, 1.7], size=13, row_h=0.42, highlight=(2,))
bx = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.7), Inches(1.9), Inches(4.2), Inches(1.75))
bx.fill.solid(); bx.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC); bx.line.color.rgb = RED; bx.line.width = Pt(2)
text(s, 8.9, 2.05, 3.9, 2.1, [("Suggested correction (w = 12.8 µm)", {"size": 15, "bold": True, "color": RED, "space": 8}),
    ("ΔL = 195.0 µm", {"size": 30, "bold": True, "space": 6}), ("without thickness correction: 175.5 µm", {"size": 13, "color": MUT, "space": 3}),
    ("current design: 217 µm", {"size": 13, "color": MUT})])
text(s, 8.7, 4.5, 4.3, 1.8, [("−10 % in R means dividing by 0.9 (+11.1 %), not adding 10 %", {"size": 13, "space": 6}),
    ("Assumes R ∝ 1/thickness (same TiN resistivity)", {"size": 13, "color": MUT})])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "slide_dL_thickness.pptx"); print("ok")
