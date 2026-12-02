import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_term/"; J = json.load(open(C + "fit.json"))
first_new = len(prs.slides)
t = prs.slides.add_slide(L_TITLE)
text(t, 1.4, 2.35, 10.5, 2.2, [("Istanbul V1: TiN termination DC resistance", {"size": 30, "bold": True, "space": 6}), ("Wafers 6IS0001, 6IS0002, 6IS0003 · in-line and cross geometries", {"size": 20, "bold": True, "space": 6}), ("3-point DC measurements · 6 fields per wafer · boxplots and characteristic fit", {"size": 15, "color": MUT})], align=PP_ALIGN.CENTER)
B = {"size": 12, "space": 4}; H = lambda t: (t, {"size": 15, "bold": True, "color": NAVY, "space": 8})
s = new("Istanbul TiN terminations: measurements", "3-point DC · 6IS0001 (blue), 6IS0002 (orange), 6IS0003 (green, new mask) · fields 1, 2, 5, 7, 11, 13 · 5 in-line + 5 cross")
image(s, C + "boxplots.png", 0.4, 1.7, w=12.5)
text(s, 0.6, 6.5, 12.2, 0.8, [(f"{len(J['out'])} points excluded (red ×): 11 on 6IS0001 (all upward: interfacial barrier at low current, as on Lisbona), 3 on 6IS0003 (incl. 26.2 Ω, half value). "
    "6IS0003: tightest boxes; in-line ≈ 10 % lower, cross equal → new-mask geometry, dimensions needed for the fit", {"size": 11.5})])
i, c = J["inline"], J["cross"]
s = new("Characteristic fit per geometry", "6IS0001/2 (old mask) · R = K · x,  x = 1/ws + 1/(2·wg),  Rtot = Rs + Rg/2 · ws/wg = 2.63 in all variants")
image(s, C + "fit.png", 0.4, 1.7, w=7.8)
table(s, [["Geometry", "K (Ω·µm)", "R_sh = K/L"], ["In-line (L 56 µm)", f"{i['K0']:.0f}", f"{i['K0']/56:.1f} Ω/sq"], ["Cross (L 28 µm)", f"{c['K0']:.0f}", f"{c['K0']/28:.1f} Ω/sq"]],
      8.5, 1.8, 4.4, [1.8, 1.2, 1.4], size=12)
box(s, 8.5, 3.3, 4.4, 2.3, [("Same R_sh from both geometries: K ratio 1.99 = L ratio", B),
    (f"Free intercept: R₀ = {i['R0']:.0f} ± {i['sR0']:.0f} / {c['R0']:.0f} ± {c['sR0']:.0f} Ω → consistent with 0", B),
    ("R_sh ≈ 35 Ω/sq (drawn widths) vs 31.6 on Lisbona with the same method: ≈ 10 % higher", B), ("L assumed as Lisbona (56 / 28 µm); 6IS0003 to be added once its mask dimensions are known", B)])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
out = C + "Istanbul_TiN_terminations_AFR_v2.pptx"; prs.save(out); print("saved", out, len(prs.slides))
