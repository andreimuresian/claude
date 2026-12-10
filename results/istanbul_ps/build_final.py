import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
C = "/home/user/claude/results/istanbul_ps/"
shutil.copy(C + "user_v/user.pptx", "/tmp/deck5/meeting.pptx")   # base = user's modified deck
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
J = json.load(open(C + "fit3.json")); F4 = json.load(open(C + "fit4.json"))
B = {"size": 12, "space": 4}; H = lambda t: (t, {"size": 15, "bold": True, "color": NAVY, "space": 8})
KEEP = 3; n0 = len(prs.slides)
# title slide (moved to the front at the end)
t = prs.slides.add_slide(L_TITLE)
text(t, 1.4, 2.35, 10.5, 2.2, [("Istanbul V1: phase-shifter DC resistance", {"size": 30, "bold": True, "space": 6}),
                               ("Width and length sweeps on wafers 6IS0001, 6IS0002, 6IS0003", {"size": 20, "bold": True, "space": 6}),
                               ("2-point DC measurements · 13 fields per wafer · boxplots, field map, scaling and fits", {"size": 15, "color": MUT})], align=PP_ALIGN.CENTER)
m = J["med"]
s = new("Width sweep R1–R4: 3 wafers", "IS1, IS2, IS3 = wafers 6IS0001, 6IS0002, 6IS0003 · ΔL = 217 µm · boxes: median, Q1–Q3, whiskers 1.5 × IQR")
image(s, C + "box_width_clean.png", 0.35, 1.7, w=12.6)
s = new("Length sweep R5–R8: 3 wafers", "IS1, IS2, IS3 = wafers 6IS0001, 6IS0002, 6IS0003 · w = 12.0 µm (IS1, IS2), 12.8 µm (IS3)")
image(s, C + "box_dL_clean.png", 0.35, 1.7, w=12.6)
s = new("Impact of field position (3 wafers)", "Field offset = median of R / wafer median, all 8 patterns · fields 0, 4 not measured")
image(s, C + "field_map3.png", 0.3, 1.65, w=9.3)
box(s, 9.8, 1.75, 3.1, 4.0, [H("Median"), (f"Field spread {100*J['ff_std']:.1f} % (1σ)", B), ("Field 1 lowest (−5.9 %), right column low", B), ("Fields 6, 7 (centre) highest (+3 … +4.4 %)", B),
    H("Variability"), (f"Same field across wafers: {100*J['w_rms']:.1f} % rms → systematic deposition map", B)])
E = json.load(open(C + "eq.json")); S5 = json.load(open(C + "simple.json")); M5 = S5["M"]
FS = json.load(open(C + "rw_fitstats.json")); B13 = {"size": 13, "space": 6}
AP = json.load(open(C + "allpts.json"))
s = new("R(w): width sweep", "All points · 6IS0001 + 6IS0002 pooled, 6IS0003 separate · ΔL = 217 µm (no tongues)")
image(s, C + "g_Rw_all.png", 0.4, 1.7, w=7.4)
image(s, C + "eq_Rw_all.png", 8.4, 1.75, w=3.6)
text(s, 8.5, 3.1, 4.3, 0.4, [("R in Ω, w in µm", {"size": 12, "color": MUT})])
box(s, 8.0, 3.6, 5.0, 3.0, [("Model: R = A / w  (R ∝ ΔL / w, ΔL fixed)", B13), (f"Data: all {AP['N']} single measurements (3 wafers × 13 fields), 4 outliers excluded", B13), ("Least squares on R, one parameter:", B13)])
image(s, C + "eq_A_all.png", 8.15, 4.72, w=4.1)
text(s, 8.15, 6.2, 4.8, 0.5, [(f"rms per point {AP['rms_pts']:.1f} Ω (field spread) · medians within {AP['max_med_pct']:.1f} %", {"size": 12, "bold": True, "color": NAVY})])
RL = AP["RL"]
s = new("R(ΔL): length sweep", "All points · two widths: 12.0 µm (6IS0001 + 6IS0002), 12.8 µm (6IS0003)")
image(s, C + "g_RL_all.png", 0.4, 1.7, w=7.6)
image(s, C + "eq_RL_all.png", 8.2, 1.75, w=4.9)
text(s, 8.3, 3.15, 4.7, 0.6, [("R in Ω, ΔL in µm · least squares through origin", {"size": 12, "color": MUT}),
    (f"all points: N = {RL['IS1+2']['N']} (w 12.0) / {RL['IS3']['N']} (w 12.8), 1 outlier excluded", {"size": 12, "color": MUT})])
image(s, C + "eq_k_all.png", 8.3, 3.75, w=2.8)
A_ = AP["A"]; k12 = RL["IS1+2"]["k"]; k3 = RL["IS3"]["k"]
table(s, [["Check, ΔL = 217", "R(w) fit", "R(ΔL) fit", "Δ"],
          ["w = 12.0 µm", f"{A_/12.0:.1f} Ω", f"{k12*217:.1f} Ω", f"{100*(k12*217/(A_/12.0)-1):+.1f} %"],
          ["w = 12.8 µm", f"{A_/12.8:.1f} Ω", f"{k3*217:.1f} Ω", f"{100*(k3*217/(A_/12.8)-1):+.1f} %"]],
      8.3, 5.3, 4.7, [1.9, 1.0, 1.0, 0.8], size=12)
AG = json.load(open(C + "agree.json"))
s = new("Do the two fits agree? Statistical check", "Compare the gap between fits with its own uncertainty, not with the scatter of single measurements")
text(s, 0.5, 1.7, 5.6, 0.4, [("1 · Lab variability (pooled over 16 geometries)", {"size": 15, "bold": True, "color": NAVY})])
image(s, C + "eq_sp.png", 0.6, 2.1, w=3.4)
text(s, 0.6, 3.4, 5.6, 0.9, [(f"s_p = {AG['sp']:.1f} Ω ({100*AG['sp_rel']:.1f} %): spread of one single measurement", {"size": 13, "space": 4}),
    ("A fit averages 50–150 measurements → its uncertainty is only ≈ 1–2 Ω. The gap between fits is judged against that, not against s_p.", {"size": 12, "color": MUT})])
text(s, 0.5, 4.3, 5.6, 0.4, [("2 · Test: normalised error, k = 2 (≈ 95 %)", {"size": 15, "bold": True, "color": NAVY})])
image(s, C + "eq_En.png", 0.6, 4.7, w=3.0)
text(s, 0.6, 5.75, 5.6, 0.9, [("ISO 13528 / GUM · u(Δ) from bootstrap over fields", {"size": 12, "color": MUT}),
    ("(fields are shared by all structures → points are correlated)", {"size": 12, "color": MUT})])
def row(lbl, m, key):
    r = AG[m]; d = r["d" + key]; u = r["u_d" + key]; E = r["En_" + key]
    return [lbl, f"{d:+.1f} Ω", f"{u:.1f} Ω", f"{E:.2f}", "agree" if E <= 1 else "disagree"]
table(s, [["R(w) fit", "w", "Δ = R(ΔL) − R(w) at 217 µm", "u(Δ)", "En", ""],
          ["one A, all wafers", "12.0", *row("", "12", "pool")[1:]],
          ["", "12.8", *row("", "3", "pool")[1:]],
          ["separate A per mask", "12.0", *row("", "12", "sep")[1:]],
          ["", "12.8", *row("", "3", "sep")[1:]]],
      6.5, 1.8, 6.4, [1.75, 0.55, 1.6, 0.75, 0.65, 1.1], size=12)
text(s, 6.5, 4.4, 6.4, 1.9, [(f"A (IS1+IS2) = {AG['12']['Am']:.0f} · A (IS3) = {AG['3']['Am']:.0f} Ω·µm", {"size": 13, "bold": True, "space": 6}),
    ("One A: IS3 gap 8.6 Ω is real → 6IS0003 R_sh ≈ 3 % higher", {"size": 13, "space": 4}),
    ("Separate A: IS3 agrees; IS1+IS2 residual 3.4 Ω (1.4 %) = limit of the pure 1/w law", {"size": 13})])
c12 = AG["12"]["c"]; c3 = AG["3"]["c"]; u12 = AG["12"]["u_c"]; u3 = AG["3"]["u_c"]
s = new("General formula R(w, ΔL)", "One law for both sweeps; the constant c_m (∝ sheet resistance) belongs to the mask / wafer")
image(s, C + "eq_gen_m.png", 0.6, 1.75, w=4.8)
text(s, 0.7, 3.25, 5.6, 0.4, [("Fitted per mask on all points (width + length sweeps):", {"size": 13, "color": MUT})])
image(s, C + "eq_cm.png", 0.6, 3.7, w=4.9)
table(s, [["Mask", "c_m (Ω)", "± (95 %)"], ["IS1 + IS2 (6IS0001/2)", f"{c12:.2f}", f"{2*u12:.2f}"], ["IS3 (6IS0003)", f"{c3:.2f}", f"{2*u3:.2f}"]],
      0.7, 5.3, 5.2, [2.6, 1.3, 1.3], size=13)
image(s, C + "eq_190m.png", 7.2, 1.85, w=4.0)
table(s, [["R = 190 Ω", "ΔL"], ["w = 12.0 µm, IS1+IS2 mask", f"{190*12.0/c12:.1f} µm"], ["w = 12.8 µm, IS3 mask", f"{190*12.8/c3:.1f} µm"]], 7.2, 3.4, 5.4, [3.4, 2.0], size=13)
text(s, 7.2, 4.75, 5.6, 1.8, [(f"IS3 vs IS1+IS2: +{100*(c3/c12-1):.1f} % (En = {AG['dc']['En']:.2f}, significant)", {"size": 13, "bold": True, "color": NAVY, "space": 6}),
    ("Model shape: within ±1.5 % · new / unknown wafer: add ±3 % (wafer-to-wafer)", {"size": 12, "color": MUT, "space": 4}),
    ("Valid for w 9.6–13.3 µm, ΔL 161–217 µm", {"size": 12, "color": MUT})])
import numpy as np
s = new("ΔL for R = 190 Ω across the width range", "From R = c_m · ΔL / w · c = 13.60 Ω (IS1+IS2 mask), 13.99 Ω (IS3 mask) · 10 points, w = 9.6–13.3 µm")
fm = lambda v: f"{v:.1f}" + (" *" if v < 161 else "")
rows = [["w (µm)", "ΔL, c = %.2f" % c12, "ΔL, c = %.2f" % c3]] + [[f"{wv:.2f}", fm(190*wv/c12), fm(190*wv/c3)] for wv in np.linspace(9.6, 13.3, 10)]
table(s, rows, 0.5, 1.8, 5.0, [1.4, 1.8, 1.8], size=13, row_h=0.4)
image(s, C + "eq_190m.png", 5.9, 2.0, w=4.0)
text(s, 5.9, 3.5, 7.0, 0.9, [("* ΔL below 161 µm: shorter than the shortest measured structure (extrapolation in ΔL)", {"size": 13, "color": MUT})])
bx = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.9), Inches(4.4), Inches(6.9), Inches(1.6))
bx.fill.solid(); bx.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC); bx.line.color.rgb = RGBColor(0xC0, 0x39, 0x2B); bx.line.width = Pt(2)
text(s, 6.15, 4.55, 6.5, 1.4, [("Suggested correction (IS3 mask, w = 12.8 µm)", {"size": 15, "bold": True, "color": RGBColor(0xC0, 0x39, 0x2B), "space": 8}),
    (f"w = 12.8 µm  →  ΔL = {190*12.8/c3:.1f} µm", {"size": 26, "bold": True, "space": 6}), ("current design: ΔL = 217 µm → 238 Ω measured · ±3 % on another wafer", {"size": 13, "color": MUT})])
s = new("Conclusions", "Istanbul V1 phase shifters, 3 wafers")
box(s, 0.6, 1.8, 12.2, 2.4, [("6IS0003 used a different mask (wider lines): the earlier discrepancy was geometric, not current-related", B),
    ("With actual widths: R ∝ 1/w (no width loss) and R ∝ ΔL/w on all wafers", B),
    ("6IS0003 sheet resistance ≈ 3 % higher than 6IS0001/2, same order as the field map (2.5 %)", B),
    ("Reproducible field map: centre fields 6, 7 high, right column low → deposition non-uniformity", B)])
# order: title, user slides 1-3, new slides; drop the rest of the user's slides
ids = list(prs.slides._sldIdLst)
title_id = ids[n0]; new_ids = ids[n0 + 1:]
for sid in ids[KEEP:n0]:
    prs.part.drop_rel(sid.rId); prs.slides._sldIdLst.remove(sid)
prs.slides._sldIdLst.remove(title_id); prs.slides._sldIdLst.insert(0, title_id)
out = C + "LAB_Istanbul_V1_MTX_PS_resistance_final.pptx"; prs.save(out); print("saved", out, len(prs.slides))
