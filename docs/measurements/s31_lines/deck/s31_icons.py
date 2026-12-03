"""Small line sketches (one per measured line) for the S31 deck: probe pad = grey square, termination = resistor,
standard lines navy, etched (cell 2) orange, bends with bridges marked teal, line 13 equalisation crossing marked.
Output: img/icon_L<n>.png"""
import os, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")
NAVY, ORANGE, TEAL, GREY, RED = "#0E2268", "#EB6834", "#1BAA7D", "#9AA0AC", "#F20013"
LINES = {0: ("straight", 8.0, False), 1: ("straight", 8.0, True), 2: ("straight", 16.45, False), 3: ("straight", 16.45, True),
         4: ("straight", 8.0, False), 5: ("straight", 8.0, True), 6: ("straight", 16.45, False), 7: ("straight", 16.45, True),
         8: ("fold", 1, False), 9: ("fold", 1, True), 10: ("fold", 1, False), 11: ("fold", 1, True), 12: ("fold", 1, True), 13: ("fold", 3, True)}
def pad(a, x, y): a.add_patch(Rectangle((x - 0.35, y - 0.35), 0.7, 0.7, fc=GREY, ec="none"))
def res(a, x, y, d=1):
    xs = x + d * np.array([0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9]); ys = y + np.array([0, 0.3, -0.3, 0.3, -0.3, 0.3, 0]) * 0.8
    a.plot(xs, ys, color=RED, lw=1.6)
for n, (kind, L, term) in LINES.items():
    col = ORANGE if n in (4, 5, 6, 7) else NAVY
    fig, a = plt.subplots(figsize=(1.9, 0.75)); a.axis("off"); a.set_aspect("equal")
    if kind == "straight":
        w = 3.0 + 4.0 * (L / 16.45); a.plot([0, w], [0, 0], color=col, lw=2.6)
        pad(a, w, 0)
        if term: res(a, 0, 0, -1)
        else: pad(a, 0, 0)
        a.text(w / 2, 0.55, f"{L:g} mm", ha="center", va="bottom", fontsize=8, color="0.3")
        a.set_xlim(-1.2, 8.2); a.set_ylim(-0.8, 1.4)
    else:
        w = 6.0 * (1.4 if L == 3 else 1.0); h = 0.9
        ys = (0, h, 2 * h); a.plot([0, w], [ys[0]] * 2, color=col, lw=2.2); a.plot([0, w], [ys[1]] * 2, color=col, lw=2.2); a.plot([0, w], [ys[2]] * 2, color=col, lw=2.2)
        a.add_patch(Arc((w, h / 2), h, h, theta1=-90, theta2=90, color=col, lw=2.2)); a.add_patch(Arc((0, 1.5 * h), h, h, theta1=90, theta2=270, color=col, lw=2.2))
        if n in (10, 11):
            for (cx, cy, s) in ((w + h / 2, h / 2, 1), (-h / 2, 1.5 * h, -1)): a.plot([cx - 0.25 * s, cx + 0.25 * s], [cy, cy], color=TEAL, lw=3)
        if n == 13: a.plot([w + h / 2 + 0.05], [h / 2], "x", color=RED, ms=6, mew=1.6)
        pad(a, w, 2 * h)
        if term: res(a, 0, 0, -1)
        else: pad(a, 0, 0)
        a.set_xlim(-1.4, w + 1.0); a.set_ylim(-0.6, 2 * h + 0.6)
    a.text(-1.2 if kind == "straight" else -1.4, (1.1 if kind == "straight" else 2 * 0.9 + 0.35), f"L{n}", fontsize=10, weight="bold", color=col, ha="left", va="center")
    fig.savefig(os.path.join(OUT, f"icon_L{n}.png"), dpi=220, bbox_inches="tight", pad_inches=0.02, transparent=True); plt.close(fig)
