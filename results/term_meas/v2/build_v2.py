import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/term_meas/"; V = C + "v2/"; J = json.load(open(V + "v2.json"))
RS, DW = J["RS"], J["DW"]; f01 = J["fits"]["6LS0001"][0]
first_new = len(prs.slides); B = {"size": 12, "space": 4}; H = lambda t: (t, {"size": 15, "bold": True, "color": NAVY, "space": 8})
# 1 structure
s = new("TiN terminations: structure and model", "3-point DC probe (GSG) · wafers 6LS0004, 6LS0005, 6LS0001 (Lisbona tape-out) · 7 fields each · 15 variants")
image(s, C + "layout.png", 0.6, 1.8, w=4.6)
box(s, 5.6, 1.8, 7.2, 3.0, [H("Model"), ("Grounds tied by the probe: Rtot = Rs + Rg / 2", B),
    ("Each arm R = R_sh · L / w, R_sh = ρ / t; gold over TiN shorts it", B),
    ("Rtot = R_sh · L · [1/(ws − δ) + 1/(2(wg − δ))] ; δ = width loss vs drawn", B),
    H("Design matrix"), ("Variants 2–15: in-line, L = 56 µm, ws / wg = 2.63 → Rs, Rg not separable", B),
    ("Variant 1: crossed, L = 28 µm → excluded from fit, used as check", B)])
# 2 discovery
s = new("Discovery: an interfacial barrier, broken by current", "Same effect seen years ago · confirmed on Lisbona and Istanbul, in DC and RF")
image(s, V + "cw_iv.png", 0.4, 1.7, w=7.4)
image(s, V + "cw_smith.png", 0.8, 4.45, w=3.0)
box(s, 8.1, 1.7, 4.8, 2.4, [H("IV sweep, 6IS0001 (DC)"), ("1st sweep: R ≈ 178 Ω at low current, falls with current, abrupt drop at ≈ 20 mA (2.25 → 1.75 V)", B),
    ("2nd sweep: linear, R ≈ 61 Ω constant to 100 mA, stays stable", B)])
box(s, 4.5, 4.4, 8.4, 2.1, [H("Smith chart, Istanbul-3 (RF, first point 40 MHz)"),
    ("Before: low-f point far out (high R + capacitive) → thin insulating layer in series, shorted only at high f", B),
    ("After 100 mA: the 40 MHz point joins the ≈ 60 Ω cluster: purely resistive. Spiral = pad/line phase, same in both", B)])
# 3 combined
s = new("Measured resistance per variant: 3 wafers", "Blue 6LS0004 (10 mA) · orange 6LS0005 (10 mA) · green 6LS0001 (100 mA) · hollow: 10 mA fields 2, 5, 7, 8")
image(s, V + "box_all.png", 0.3, 1.7, w=12.7)
text(s, 0.6, 6.5, 12.2, 0.6, [("6LS0001 at 100 mA: tight boxes, no upward outliers, on the same curve as the clean 10 mA fields → the 10 mA outliers were the barrier, not the TiN", {"size": 11.5})])
for w in ["6LS0004", "6LS0005"]:
    s = new(f"Measured resistance per variant: {w} (10 mA)", "Median values labelled · filled: fields 0, 10, 14 · hollow: fields 2, 5, 7, 8")
    image(s, C + f"box_{w}.png", 0.4, 1.7, w=12.5)
s = new("Measured resistance per variant: 6LS0001 (100 mA)", "New wafer, measured directly at 100 mA · 7 fields · median values labelled")
image(s, V + "box_6LS0001.png", 0.4, 1.7, w=12.5)
c5, c7 = J["cmp"]["5"], J["cmp"]["7"]
s = new("6LS0005 fields 5 and 7: 10 mA vs 100 mA", "Same structures re-measured at 100 mA")
image(s, V + "cmp_10_100mA.png", 0.3, 1.7, w=12.7)
text(s, 0.6, 6.45, 12.2, 0.8, [(f"Points already on the curve: unchanged (median |Δ| {c5['med_abs_small']:.1f} / {c7['med_abs_small']:.1f} %). Outliers drop by 6–35 % onto the curve ({c5['n_gt5']} / {c7['n_gt5']} points). "
    "100 mA never reads lower than 10 mA by more than 2 %: the barrier only adds resistance", {"size": 11.5})])
# fit
fa = J["fits"]["all_clean"]
s = new("Fit: sheet resistance and width loss (updated)", f"{fa[3]} points: 6LS0001 all fields, 6LS0005 f5/f7 at 100 mA, 6LS0004/5 fields 0, 10, 14 at 10 mA")
image(s, V + "term_fit_v2.png", 0.3, 1.7, w=12.7)
text(s, 0.6, 6.6, 12.2, 0.5, [(f"R_sh = {RS:.1f} ± {fa[1][0]:.1f} Ω/sq, δ = {DW:.2f} ± {fa[1][1]:.2f} µm (R₀ = 0) · 6LS0001 alone: {f01[0]:.1f} Ω/sq, δ {f01[1]:.2f} µm · before (fields 10, 14): 27.2 Ω/sq, δ 0.9 µm", {"size": 11.5})])
# Rsh
S = J["rsq"]; rows = [["Data set", "R_sh (Ω/sq)", "ρ at 100 nm"]]
for k, lab in (("6LS0004/10/fields 0,10,14", "6LS0004, 10 mA, f 0,10,14"), ("6LS0005/10/fields 0,10,14", "6LS0005, 10 mA, f 0,10,14"), ("6LS0005/100/fields 5,7", "6LS0005, 100 mA, f 5,7"), ("6LS0001/100/all fields", "6LS0001, 100 mA, all")):
    rows.append([lab, f"{S[k]['med']:.1f}", f"{S[k]['med']*10:.0f} µΩ·cm"])
s = new("Sheet resistance and TiN resistivity", f"Every measurement converted to R_sh = R / x_eff, δ = {DW:.2f} µm · variants 2–15")
image(s, V + "box_rsq_v2.png", 0.4, 1.7, w=6.3)
table(s, rows, 7.0, 1.8, 5.9, [2.7, 1.4, 1.8], size=11.5)
box(s, 7.0, 3.6, 5.9, 2.4, [("All clean data sets agree: R_sh ≈ 26.5–28.6 Ω/sq → ρ ≈ 275 µΩ·cm at 100 nm", B),
    ("The barrier affects contact, not the TiN film: resistivity conclusion unchanged (high for sputtered TiN)", B),
    ("Check: 4-point probe on monitor wafer, step height of exposed strips", B)])
# predictor
s = new("Predictor: Rtot from wg, ws at fixed ratio (updated)", f"Rtot = R_sh · L · [1/(ws − δ) + 1/(2(wg − δ))], R_sh {RS:.1f} Ω/sq, δ {DW:.2f} µm · ws / wg = 2.63 · L = 56 µm")
rows = [["Rtot target (Ω)", "wg (µm)", "ws (µm)", "Field spread ±7 % (Ω)"]]
for r in J["pred"]: rows.append([f"{r['R']:.1f}", f"{r['wg']:.1f}", f"{r['ws']:.1f}", f"{r['R']*0.93:.1f} – {r['R']*1.07:.1f}"])
table(s, rows, 0.6, 1.8, 6.6, [1.7, 1.4, 1.4, 2.1], size=12, row_h=0.36, highlight=(5,))
m01 = J["med"]["6LS0001/100"]
box(s, 7.6, 1.8, 5.2, 3.2, [H("Changes vs previous"), ("Fit now on 210 clean points incl. 100 mA wafer", B), ("50 Ω: wg 28.0 / ws 73.7 µm (was 27.5 / 72.2)", B),
    (f"6LS0001 variant 2 (71.8 / 27.3 µm): median {m01[1]:.1f} Ω", B), ("Other ws / wg ratios: Rs + Rg/2 split still untested", B)])
# conclusions
v1 = J["v1"]
s = new("Variant 1 check and conclusions", "Crossed layout, L = 28 µm, not used in the fit")
table(s, [["Variant 1", "R (Ω)"], [f"Predicted (R_sh {RS:.1f}, δ {DW:.2f})", f"{v1['pred']:.1f}"], ["Measured, 6LS0001 median (100 mA)", f"{v1['meas_0001']:.1f}"], ["Difference", f"{v1['meas_0001']-v1['pred']:+.1f} ({100*(v1['meas_0001']/v1['pred']-1):+.0f} %)"]],
      0.6, 1.8, 5.6, [3.8, 1.8], size=12)
box(s, 6.7, 1.8, 6.1, 3.4, [H("Conclusions"), ("Upward outliers = interfacial barrier, removed by 100 mA (DC and RF evidence)", B),
    (f"Clean data: R_sh ≈ {RS:.1f} Ω/sq, δ ≈ {DW:.1f} µm; ρ ≈ 275 µΩ·cm at 100 nm", B),
    ("Measure terminations at 100 mA (or pre-condition), then at the working current", B),
    ("Re-measure 6LS0004/5 fields 2, 5, 7, 8 at 100 mA", B), ("Next layout: vary ws / wg independently", B)])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
out = V + "TiN_terminations_AFR_v2.pptx"; prs.save(out); print("saved", out, len(prs.slides))
