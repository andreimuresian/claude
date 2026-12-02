import sys, os, shutil
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; first_new = len(prs.slides)
s = new("Width sweep R1–R4: 3 wafers", "Boxes: median, Q1–Q3, whiskers 1.5 × IQR · points coloured by field · ΔL = 217 µm")
image(s, C + "box_width_clean.png", 0.35, 1.7, w=12.6)
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "slide_width_sweep_clean.pptx"); print("ok")
