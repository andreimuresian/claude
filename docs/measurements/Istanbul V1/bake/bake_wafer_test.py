"""Do the wafers differ? Kruskal-Wallis over the three wafers (and Mann-Whitney 0001 vs 0003, the two wafers with the same D2):
(a) level before and after, (b) same-site change after the bake. Values: +-1 GHz average at 20 and 40 GHz; R <= 0.3 GHz."""
from bake_data import *
from scipy.stats import kruskal, mannwhitneyu
D = load_all(); f = D[("6IS0001", "D1", "pre")][0]["f"]
val = lambda d, key, q: d["Rdc"] if key == "Rdc" else float(np.mean(d[key][np.abs(f - q) <= 1]))
for ln in LINES:
    for key, q in (("Rdc", 0), ("S21", 20), ("S21", 40), ("alpha", 20), ("alpha", 40), ("nm", 40), ("Zc", 40)):
        for what in ("before", "after", "change"):
            G = []
            for w in WAFERS:
                a, b = D[(w, ln, "pre")], D[(w, ln, "post")]
                if what == "change":
                    G.append([(val(b[k], key, q) / val(a[k], key, q) - 1) * 100 if key == "Rdc" else val(b[k], key, q) - val(a[k], key, q) for k in b if k in a])
                else: G.append([val(d, key, q) for d in (a if what == "before" else b).values()])
            print(f"{ln} {key:5s} {q:2d} GHz {what:6s} " + " | ".join("%8.3f (sd %.3f)" % (np.median(g), np.std(g, ddof=1)) for g in G)
                  + "   p(3 wafers) %.1e  p(0001 vs 0003) %.1e" % (kruskal(*G).pvalue, mannwhitneyu(G[0], G[2]).pvalue))
