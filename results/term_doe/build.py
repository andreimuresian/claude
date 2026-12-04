import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/term_doe/"; F = json.load(open(C + "fit.json")); first_new = len(prs.slides)
B = {"size": 14, "space": 6}; RED = RGBColor(0xC0, 0x39, 0x2B)
t = prs.slides.add_slide(L_TITLE)
text(t, 1.4, 2.35, 10.5, 2.2, [("TiN cross terminations: LHS design of experiments", {"size": 30, "bold": True, "space": 6}),
    ("34 test patterns, ws and wg = 5–70 µm, arm length 28 µm", {"size": 20, "bold": True, "space": 6}),
    ("3-point DC · fields 0, 2, 4, 6, 8 · fitted model and standalone predictor", {"size": 15, "color": MUT})], align=PP_ALIGN.CENTER)
s = new("Design of experiments", "Cross termination · L = 28 µm · LHS + 4 corners (TP14 missing) · fields 0, 2, 4, 6, 8 · REF = current design")
image(s, C + "layout.png", 0.6, 1.8, w=3.6)
image(s, C + "doe_map.png", 4.6, 1.65, w=5.0)
box(s, 9.9, 1.8, 3.0, 4.4, [("28 structures used, 5 fields", B), ("5 excluded: ws < 10 µm (TP01, 25, 26, 29, 33): ~55–60 Ω on every field, not the resistor", {"size": 13, "space": 6}), ("TP02–04 (wg ≈ 5–8 µm) recovered: fields 0/4 were contact errors, fields 2/6/8 fit the model", {"size": 13, "space": 6})])
s = new("Model and fit", "Least squares on 135 values (28 structures × 5 fields, 5 contact-error points removed)")
image(s, C + "eq_tot.png", 0.6, 1.8, w=5.0)
image(s, C + "eq_split.png", 0.6, 3.0, w=6.4)
image(s, C + "parity.png", 7.4, 1.6, w=5.3)
table(s, [["Parameter", "Value"], ["a = R_sh,s · L", f"{F['a']:.0f} ± {F['se'][0]:.0f} Ω·µm"], ["2b = R_sh,g · L", f"{2*F['b']:.0f} ± {2*F['se'][1]:.0f} Ω·µm"],
          ["δ (width loss)", f"{F['d']:.2f} ± {F['se'][3]:.2f} µm"], ["R₀", f"{F['R0']:.1f} ± {F['se'][2]:.1f} Ω"], ["σ per measurement", f"{F['sigma']:.1f} Ω"]], 0.6, 4.4, 6.4, [3.0, 3.4], size=13)
s = new("Rs and Rg separated", "ws and wg varied independently → the two arms are resolved by the data")
image(s, C + "rs_rg.png", 0.4, 1.7, w=6.8)
table(s, [["", "Signal arm", "Ground arm"], ["R_sh = coefficient / 28 µm", f"{F['Rsh_s']:.1f} Ω/sq", f"{F['Rsh_g']:.1f} Ω/sq"]], 7.5, 1.9, 5.4, [2.6, 1.4, 1.4], size=13)
box(s, 7.5, 3.0, 5.4, 2.4, [(f"b / a = {F['ratio']:.2f} (ideal 0.50)", B), ("Ground arms ≈ 13 % less resistive than the signal arm for the same width", B),
    ("Likely current spreading at the cross junction: keep the two coefficients separate", {"size": 13, "color": MUT})])
s = new("Design map", "Rtot contours in the (ws, wg) plane · red: 50 Ω")
image(s, C + "contour.png", 0.5, 1.65, w=6.6)
image(s, C + "eq_final.png", 7.0, 2.0, w=6.0)
box(s, 7.3, 3.4, 5.6, 2.6, [(f"REF (ws 40.8, wg 15.6 µm): predicted {F['ref']['pred']:.1f} Ω, measured {F['ref']['meas']:.1f} Ω", B),
    ("Valid for ws 11.5–70 µm, wg 5–70 µm · ±3 Ω (2σ)", B), ("Interactive predictor: termination_predictor.html (forward and reverse)", B)])
X = json.load(open(C + "istcmp/cmp.json"))
s = new("Cross-check: Istanbul cross variants 6–10", "Same cross layout (L = 28 µm) · DOE predictor applied without refit to the Istanbul medians")
image(s, C + "istcmp/ist_vs_doe.png", 0.5, 1.65, w=12.2)
text(s, 0.6, 6.6, 12.2, 0.7, [(f"Istanbul reads {100*(X['k23']-1):.1f} % higher than the DOE wafer, the same on every variant (6IS0002/3) → one scale factor; after it: within ±3 %. "
    "6IS0001 scatters high (low-current barrier)", {"size": 12.5})])
s = new("Proposed Istanbul cross terminations: 40 Ω and 50 Ω", "Istanbul ratio kept: ws / wg = 2.62 · arm length 28 µm")
table(s, [["Target", "Method", "ws (µm)", "wg (µm)"],
          ["50 Ω", "Istanbul data fit (3 wafers)", "45.1", "17.2"], ["50 Ω", "DOE predictor × 1.076", "44.4", "16.9"],
          ["40 Ω", "Istanbul data fit (3 wafers)", "56.3", "21.5"], ["40 Ω", "DOE predictor × 1.076", "55.7", "21.2"]],
      0.6, 1.9, 8.0, [1.3, 3.5, 1.6, 1.6], size=15, row_h=0.5)
box(s, 9.0, 1.9, 3.9, 2.9, [("Istanbul fit: R = 974 · (1/ws + 1/(2 wg))", {"size": 13, "space": 6}),
    ("DOE: R = 1.076 · [904/(ws−0.71) + 395/(wg−0.71) + 1.4]", {"size": 13, "space": 6}),
    ("Methods agree within 0.7 µm", {"size": 13, "bold": True, "space": 6}),
    ("50 Ω: inside the Istanbul measured range", {"size": 13, "space": 6}),
    ("40 Ω: ws 56 µm beyond Istanbul data (max 50.1 µm) → prefer the DOE value", {"size": 13, "space": 6}),
    ("±3 % field-to-field ≈ ±0.5 µm in wg", {"size": 13, "color": MUT})])
s = new("Conclusions", "")
box(s, 0.6, 1.8, 12.2, 2.6, [("Closed-form model fits 28 structures × 5 fields within σ = 1.5 Ω (medians within 0.7 Ω rms): no GP needed", B),
    (f"R_sh ≈ {F['Rsh_s']:.1f} Ω/sq (signal) and {F['Rsh_g']:.1f} Ω/sq (ground), width loss δ ≈ {F['d']:.1f} µm", B),
    ("Signal arms < 10 µm did not behave as resistors; ground arms work down to 5 µm", B),
    ("50 Ω design: e.g. ws 40.8 µm → wg 15.9 µm (REF is 15.6 µm)", B), ("Istanbul crosses: same geometry dependence, ≈ 7.6 % higher sheet resistance", B)])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "TiN_cross_termination_DOE.pptx"); print("ok")
