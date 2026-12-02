import sys, os, shutil, json
os.makedirs("/tmp/deck5", exist_ok=True)
shutil.copy("/home/user/claude/results/final_deck/VPI_Lisbon_Lifted_final.pptx", "/tmp/deck5/meeting.pptx")
sys.path.insert(0, "/home/user/claude/results/final_deck/src")
from head5 import *
C = "/home/user/claude/results/s31_ps/"; F = json.load(open(C + "fit.json")); first_new = len(prs.slides)
B = {"size": 14, "space": 6}; RED = RGBColor(0xC0, 0x39, 0x2B)
t = prs.slides.add_slide(L_TITLE)
text(t, 1.4, 2.35, 10.5, 2.2, [("S31 phase shifters: width sweep", {"size": 30, "bold": True, "space": 6}),
    ("14 widths, 8–17 µm · wafer S310004 · fields 0, 4, 8", {"size": 20, "bold": True, "space": 6}), ("Fit, comparison with Istanbul, geometry for 190 Ω", {"size": 15, "color": MUT})], align=PP_ALIGN.CENTER)
s = new("Measured R(w) and fit", "No tongues, ΔL = 217 µm (as Istanbul R1–R4) · least squares on the 14 medians")
image(s, C + "s31_fit.png", 0.4, 1.7, w=7.6)
image(s, C + "eq_s31.png", 8.3, 1.9, w=4.6)
box(s, 8.2, 3.5, 4.7, 1.9, [("Model: R = A / w + R₀", B), (f"A = {F['A']:.0f} ± {F['sA']:.0f} Ω·µm", B), (f"R₀ = {F['R0']:.1f} ± {F['sR0']:.1f} Ω (pads, contacts)", B),
    (f"rms {F['rms']:.1f} Ω · pure A/w: rms {F['rms1']:.1f} Ω with curvature", B)])
s = new("Comparison with Istanbul R1–R4", "Same structure, different tapeout · Istanbul range 9.6–13.3 µm")
image(s, C + "s31_vs_ist.png", 0.4, 1.7, w=7.6)
iv = F["ist_vs_s31"]
box(s, 8.2, 1.8, 4.7, 3.1, [("Same 1/w behaviour: curves overlap within a few %", B),
    (f"Istanbul above S31 by {min(iv):.1f}–{max(iv[:4]):.1f} % (6IS0001/2), {min(iv[4:]):.1f}–{max(iv[4:]):.1f} % (6IS0003)", B),
    ("Same order as the 7.5 % / 3 % tapeout differences seen on terminations and between Istanbul wafers", B),
    ("→ agreement good: sheet resistance differs by a few %, geometry dependence is the same", {"size": 14, "bold": True})])
s = new("Width for R = 190 Ω", "Specification: 190 Ω nominal")
image(s, C + "eq_w190.png", 0.6, 1.8, w=6.6)
table(s, [["Source", "w for 190 Ω"], ["S31 fit, A/w + R₀", f"{F['w190']:.2f} µm"], ["S31 measured (interpolated 15.25 ↔ 16 µm)", f"{F['w190_lin']:.2f} µm"],
          ["S31 fit, pure A/w", f"{F['w190_1']:.2f} µm"], ["Istanbul fit, R = 2985 / w", f"{F['w190_ist']:.2f} µm"]], 0.6, 3.4, 7.2, [5.0, 2.2], size=14, highlight=(1, 4))
box(s, 8.2, 1.8, 4.7, 2.8, [("S31: 15.5 µm, measured directly (190 Ω between 15.25 and 16 µm)", B),
    ("Istanbul: 15.7 µm, extrapolated beyond its 13.3 µm max", B), ("Difference 0.2 µm ≈ 1.3 % in R: within field-to-field spread (±2 %)", B),
    (f"Per field (S31): {F['field_w190']['0']:.2f} / {F['field_w190']['4']:.2f} / {F['field_w190']['8']:.2f} µm", {"size": 13, "color": MUT})])
sldIdLst = prs.slides._sldIdLst
for sid in list(sldIdLst)[:first_new]:
    prs.part.drop_rel(sid.rId); sldIdLst.remove(sid)
prs.save(C + "S31_phase_shifter_width_sweep.pptx"); print("ok")
