"""Diagrams and equations for the S31 deck: bend-extraction chain, rendered equations."""
import os, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
NAVY, RED, GREY, ORANGE, TEAL, MUTED = "#0E2268", "#F20013", "#9AA0AC", "#EB6834", "#1BAA7D", "#5A606E"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
# chain: P L(s1) B L(s2) B L(s3) P  (line 8)
fig, a = plt.subplots(figsize=(11, 2.0)); a.axis("off"); a.set_xlim(0, 110); a.set_ylim(0, 20)
blocks = [("P", 8, GREY, "pad"), ("L(5.675)", 16, NAVY, "line"), ("B", 8, RED, "bend"), ("L(4.875)", 16, NAVY, "line"), ("B", 8, RED, "bend"),
          ("L(5.925)", 16, NAVY, "line"), ("P", 8, GREY, "pad")]
x = 4
for i, (t, w, c, sub) in enumerate(blocks):
    a.add_patch(FancyBboxPatch((x, 6), w, 9, boxstyle="round,pad=0.3", fc=c, ec="none", alpha=0.9))
    a.text(x + w / 2, 10.5, t, ha="center", va="center", color="white", fontsize=13, weight="bold"); a.text(x + w / 2, 2.5, sub, ha="center", fontsize=10.5, color=MUTED)
    x += w + 2.2
a.text(1.5, 10.5, "1", ha="center", va="center", fontsize=12, color=MUTED); a.text(x - 0.8, 10.5, "2", ha="center", va="center", fontsize=12, color=MUTED)
a.text(55, 18.5, "known from L0 / L2: pads P, line L(γ, Z$_c$)        unknown: bend B (same for both bends)", ha="center", fontsize=11, color=NAVY)
fig.savefig(os.path.join(OUT, "bend_chain.png"), dpi=200, bbox_inches="tight", pad_inches=0.05); plt.close(fig)
EQ = {"eq_T8": r"$T_{L8} = P\;L(s_1)\;B\;L(s_2)\;B\;L(s_3)\;P$",
      "eq_M": r"$M = L(s_1)^{-1}P^{-1}\,T_{L8}\,P^{-1}L(s_3)^{-1} = B\;L(s_2)\;B$",
      "eq_B": r"$B:\;\; A = D = \cosh\theta,\quad B_{12} = Z_b\sinh\theta,\quad C = \sinh\theta\,/\,Z_b$",
      "eq_th": r"$\theta = (\alpha_b + j\beta_b)\,\ell_b,\qquad n_b = \dfrac{c\,\beta_b}{\omega}$",
      "eq_lb": r"$\ell_b = \pi R + 2\,(50 + 224.34)\,\mu\mathrm{m} = 870.7\,\mu\mathrm{m}$",
      "eq_2L": r"$T_{L2}\,T_{L0}^{-1} = P\,L(8.45\,\mathrm{mm})\,P^{-1}\;\Rightarrow\;\cosh(\gamma\cdot 8.45\,\mathrm{mm}) = \mathrm{tr}/2$"}
for k, v in EQ.items():
    f = plt.figure(figsize=(0.1, 0.1)); f.text(0, 0, v, fontsize=22, color="#1A1A1A")
    f.savefig(os.path.join(OUT, k + ".png"), dpi=200, bbox_inches="tight", pad_inches=0.05, transparent=True); plt.close(f)
