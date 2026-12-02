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
s = new("Width family R1–R4: 3 wafers", "Boxes: median, Q1–Q3, whiskers 1.5 × IQR · points coloured by field · medians labelled")
image(s, C + "box_width3.png", 0.3, 1.7, w=10.0)
box(s, 10.5, 1.8, 2.4, 3.4, [H("Reading"), ("6IS0001 / 0002 agree", B), ("6IS0003 lower and flatter: different mask, wider lines (11.8–13.3 vs 9.6–12.0 µm)", B), ("Compared after scaling, next slides", B)])
s = new("Length family R5–R8: 3 wafers", "w = 12.0 µm (6IS0001/2), 12.8 µm (6IS0003) · points coloured by field · medians labelled")
image(s, C + "box_dL3.png", 0.3, 1.7, w=10.0)
box(s, 10.5, 1.8, 2.4, 3.0, [H("Reading"), ("Linear in ΔL on all wafers", B), ("6IS0003 2–4 % lower despite the 6.7 % wider line", B)])
s = new("Impact of field position (3 wafers)", "Field offset = median of R / wafer median, all 8 patterns · fields 0, 4 not measured")
image(s, C + "field_map3.png", 0.3, 1.65, w=9.3)
box(s, 9.8, 1.75, 3.1, 4.0, [H("Median"), (f"Field spread {100*J['ff_std']:.1f} % (1σ)", B), ("Field 1 lowest (−5.9 %), right column low", B), ("Fields 6, 7 (centre) highest (+3 … +4.4 %)", B),
    H("Variability"), (f"Same field across wafers: {100*J['w_rms']:.1f} % rms → systematic deposition map", B)])
w4, d4 = F4["width"], F4["dL"]
s = new("Scaling with the actual dimensions", "R = R_sh · L / w: width sweep → R·w constant; length sweep → R·w ∝ ΔL")
image(s, C + "scaling4.png", 0.3, 1.7, w=12.7)
text(s, 0.6, 6.45, 12.2, 0.8, [(f"With the correct widths both families follow 1/w exactly (fitted width loss δ = {w4['IS1+2']['d']:+.2f} ± {w4['IS1+2']['sd']:.2f} / {w4['6IS0003']['d']:+.2f} ± {w4['6IS0003']['sd']:.2f} µm ≈ 0). "
    f"6IS0003 is {100*(w4['6IS0003']['A0']/w4['IS1+2']['A0']-1):+.1f} % (width) and {100*(d4['6IS0003']['k0']/d4['IS1+2']['k0']-1):+.1f} % (length) above 6IS0001/2: the same ≈ 3 % sheet-resistance difference", {"size": 11.5})])
s = new("Fits and target ΔL", "Width sweep: R = A / w · length sweep: R = k · ΔL / w (intercept consistent with 0)")
rows = [["Wafer", "A (Ω·µm)", "k (Ω)", "A / k (µm)"]]
for k, lab in (("6IS0001", "6IS0001"), ("6IS0002", "6IS0002"), ("IS1+2", "6IS0001 + 2"), ("6IS0003", "6IS0003")):
    rows.append([lab, f"{w4[k]['A0']:.0f} ± {w4[k]['sA0']:.0f}", f"{d4[k]['k0']:.2f}", f"{w4[k]['A0']/d4[k]['k0']:.0f}"])
table(s, rows, 0.6, 1.8, 6.2, [1.6, 1.6, 1.3, 1.7], size=12)
rows = [["Target ΔL (µm)", "175 Ω", "190 Ω", "205 Ω"]]
for k, wv in (("IS1+2", 12.0), ("6IS0003", 12.8)):
    rows.append([f"w = {wv} µm ({'6IS0001/2' if wv == 12.0 else '6IS0003'})", *[f"{t*wv/d4[k]['k0']:.1f}" for t in (175, 190, 205)]])
table(s, rows, 7.2, 1.8, 5.7, [2.4, 1.1, 1.1, 1.1], size=12, highlight=(1,))
box(s, 0.6, 4.1, 12.3, 2.1, [("A / k ≈ 214 µm on both masks: the width-sweep line behaves as a ΔL ≈ 214 µm structure, consistent across masks", B),
    ("Target ΔL = R · w / k; e.g. 190 Ω at w = 12.0 µm → ΔL ≈ 166 µm; field-to-field ±3 %", B),
    ("Current (10 vs 100 mA) not needed to explain the data: after scaling all wafers agree within ≈ 3 %", B)])
S5 = json.load(open(C + "simple.json")); cc = S5["c"]; c0 = (cc["w"] + cc["w12"] + cc["w128"]) / 3
s = new("Measured characteristics R(w) and R(ΔL)", "Medians: 6IS0001 + 6IS0002 pooled, 6IS0003 separate · fits only over the measured range")
image(s, C + "simple_Rw_RL.png", 0.3, 1.65, w=12.7)
text(s, 0.6, 6.5, 12.2, 0.8, [(f"Check points measured in both sweeps: (12.0 µm, 217 µm) {S5['M']['IS1+2'][3]:.1f} vs {S5['M']['IS1+2'][7]:.1f} Ω · (12.8 µm, 217 µm) {S5['M']['IS3'][2]:.1f} vs {S5['M']['IS3'][7]:.1f} Ω: agree within 0.4 %", {"size": 11.5})])
s = new("One formula R(w, ΔL)", "Physical form of a uniform film strip: R = c · ΔL / w")
table(s, [["Source", "c = ", "c (Ω)"], ["Width sweep, R = A / w at ΔL = 217 µm", "A / 217", f"{cc['w']:.2f}"], ["Length sweep, w = 12.0 µm", "12.0 × slope", f"{cc['w12']:.2f}"],
          ["Length sweep, w = 12.8 µm", "12.8 × slope", f"{cc['w128']:.2f}"], ["Mean", "", f"{c0:.2f}"]], 0.6, 1.8, 7.0, [3.6, 1.6, 1.8], size=12, highlight=(4,))
rows = [["R = 190 Ω", "w = 12.0 µm", "w = 12.8 µm"], ["ΔL from R = c·ΔL/w", f"{190*12.0/c0:.1f} µm", f"{190*12.8/c0:.1f} µm"],
        ["ΔL from own length fit", f"{(190-S5['lin']['IS1+2'][1])/S5['lin']['IS1+2'][0]:.1f} µm", f"{(190-S5['lin']['IS3'][1])/S5['lin']['IS3'][0]:.1f} µm"]]
table(s, rows, 8.0, 1.8, 4.9, [2.1, 1.4, 1.4], size=12)
box(s, 0.6, 4.1, 12.3, 2.3, [(f"The three independent sweeps give the same c within ±1.6 %: one formula describes all data, R(w, ΔL) = {c0:.2f} · ΔL / w (Ω, µm)", B),
    ("Validity: w 9.6–13.3 µm, ΔL 161–217 µm (measured ranges); accuracy ±2 % plus field-to-field ±3 %", B),
    ("The ±1.6 % spread is the 6IS0003 vs 6IS0001/2 sheet-resistance difference (≈ 3 %): for wafer-specific numbers use the own length fit", B)])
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
out = C + "LAB_Istanbul_V1_MTX_PS_resistance_v3.pptx"; prs.save(out); print("saved", out, len(prs.slides))
