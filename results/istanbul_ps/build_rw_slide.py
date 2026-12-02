import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; F = json.load(open(C + "rw_fitstats.json"))
first_new = len(prs.slides); B = {"size": 13, "space": 6}
s = new("R(w): width sweep", "Medians · 6IS0001 + 6IS0002 pooled, 6IS0003 separate · ΔL = 217 µm (no tongues)")
image(s, C + "g_Rw.png", 0.4, 1.7, w=7.4)
image(s, C + "eq_Rw.png", 8.4, 1.75, w=3.6)
text(s, 8.5, 3.1, 4.3, 0.4, [("R in Ω, w in µm", {"size": 12, "color": MUT})])
box(s, 8.0, 3.6, 5.0, 3.0, [("Model: R = A / w  (R ∝ ΔL / w, ΔL fixed)", B), ("Data: 8 medians, both masks together", B), ("Least squares on R, one parameter:", B)])
image(s, C + "eq_A.png", 8.15, 4.72, w=4.2)
text(s, 8.15, 6.0, 4.8, 0.5, [(f"Residuals: rms {F['rms']:.1f} Ω, max {F['maxpct']:.1f} %", {"size": 13, "bold": True, "color": NAVY})])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
out = C + "slide_Rw_width_sweep.pptx"; prs.save(out); print("saved", out)
