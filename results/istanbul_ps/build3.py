import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/istanbul_ps/"; J = json.load(open(C + "fit3.json"))
first_new = len(prs.slides); B = {"size": 12, "space": 4}; H = lambda t: (t, {"size": 15, "bold": True, "color": NAVY, "space": 8})
s = new("Istanbul phase shifters: structures measured", "2-point DC · wafers 6IS0001, 6IS0002, 6IS0003 · 13 fields (0, 4 not measured) · 8 variants per field")
image(s, C + "img/xl/media/image1.png", 0.6, 1.9, w=5.4)
image(s, C + "structures_dL_crop.png", 6.4, 1.8, w=6.5)
text(s, 0.6, 5.0, 5.6, 1.4, [("R1–R4: resistive-line width 11.8 / 12.36 / 12.8 / 13.3 µm", B), ("R5–R8: width 12.8 µm, ΔL 161 / 179 / 197 / 217 µm (as Lisbona)", B),
    ("Excluded (> 5 % off own field): 5 points incl. 2101.8 Ω (typo) on 6IS0003 f2 R6", B)])
m = J["med"]
s = new("Width family R1–R4: 3 wafers", "Boxes: median, Q1–Q3, whiskers 1.5 × IQR · points coloured by field · medians labelled")
image(s, C + "box_width3.png", 0.3, 1.7, w=10.0)
box(s, 10.5, 1.8, 2.4, 3.6, [H("Reading"), ("6IS0001 / 0002 agree", B), (f"6IS0003 much lower and flatter: R1 {m['6IS0003'][0]:.0f} vs {m['6IS0001'][0]:.0f} Ω (−17 %), R4 −8 %", B),
    ("Measurement current of 6IS0003 to be confirmed", B)])
s = new("ΔL family R5–R8 (w = 12.8 µm): 3 wafers", "Boxes: median, Q1–Q3, whiskers 1.5 × IQR · points coloured by field · medians labelled")
image(s, C + "box_dL3.png", 0.3, 1.7, w=10.0)
box(s, 10.5, 1.8, 2.4, 2.8, [H("Reading"), ("All 3 wafers consistent", B), ("6IS0003 only 2–4 % lower", B), ("Linear in ΔL, as Lisbona", B)])
s = new("Impact of field position (3 wafers)", "Field offset = median of R / wafer median, all 8 patterns · fields 0, 4 not measured")
image(s, C + "field_map3.png", 0.3, 1.65, w=9.3)
box(s, 9.8, 1.75, 3.1, 4.0, [H("Median"), (f"Field spread {100*J['ff_std']:.1f} % (1σ)", B), ("Field 1 lowest (−5.9 %), right column low", B), ("Fields 6, 7 (centre) highest (+3 … +4.4 %)", B),
    H("Variability"), (f"Same field across wafers: {100*J['w_rms']:.1f} % rms → systematic deposition map", B)])
w = J["width"]
s = new("Width family: R(w) per wafer", "Least squares R = A / (w − δ), w in µm")
image(s, C + "fit_width3.png", 0.4, 1.7, w=7.8)
table(s, [["Wafer", "A (Ω·µm)", "δ (µm)"]] + [[k, f"{w[k]['A']:.0f} ± {w[k]['sA']:.0f}", f"{w[k]['d']:.2f} ± {w[k]['sd']:.2f}"] for k in ("6IS0001", "6IS0002", "6IS0003", "6IS0001+2")],
      8.5, 1.8, 4.4, [1.4, 1.6, 1.4], size=11.5)
box(s, 8.5, 3.9, 4.4, 2.3, [("6IS0001/2: R falls faster than 1/w (δ ≈ 5.5 µm)", B), ("6IS0003: plain 1/w (δ ≈ 0), lower R", B),
    ("Not consistent with the ΔL family (all wafers similar) → re-measure R1–R4 at 100 mA on all wafers", B)])
d = J["dL"]; q = d["all"]
s = new("ΔL family: R(ΔL) fit and target ΔL", f"All wafers: R = {q['k']:.4f}·ΔL {q['R0']:+.2f} Ω  (R² {q['R2']:.3f}, {q['n']} points)")
image(s, C + "fit_dL3.png", 0.4, 1.7, w=7.8)
rows = [["Fit", "175 Ω", "190 Ω", "205 Ω"]] + [[k if k != "all" else "All wafers", *[f"{d[k]['dL'][t]:.1f}" for t in ("175", "190", "205")]] for k in ("6IS0001", "6IS0002", "6IS0003", "all")]
table(s, rows, 8.5, 1.8, 4.4, [1.4, 1.0, 1.0, 1.0], size=11.5, highlight=(4,))
box(s, 8.5, 3.9, 4.4, 2.3, [("Target ΔL in µm, w = 12.8 µm", B), ("Wafer-to-wafer: ±2 µm; field-to-field ≈ ±3 %", B),
    ("175 Ω needs ΔL ≈ 153 µm: below the shortest structure (161 µm), short extrapolation", B)])
s = new("Conclusions", "Istanbul phase shifters, 3 wafers")
box(s, 0.6, 1.8, 12.2, 2.0, [("ΔL family consistent on all 3 wafers: R ≈ 1.076 Ω/µm · ΔL + 10 Ω; 190 Ω at ΔL ≈ 167 µm", B),
    ("Field map reproducible across wafers (spread 2.5 %, wafer-to-wafer 1 %): deposition non-uniformity", B),
    ("Width family: 6IS0003 differs strongly from 6IS0001/2 (−17 % at 11.8 µm, plain 1/w) while the ΔL family does not", B),
    ("Suspect the termination-type barrier on 6IS0001/2 (10 mA?): re-measure R1–R4 at 100 mA before using the width fit", B)])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
out = C + "Istanbul_PS_resistance_AFR_v2.pptx"; prs.save(out); print("saved", out, len(prs.slides))
