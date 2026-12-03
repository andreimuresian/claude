"""Step 0: data check. Reciprocity (S21 vs S12) and port symmetry (S11 vs S22) of the two-pad lines; S11 of the
terminated lines (open at the probe-less end expected); field-to-field difference."""
import numpy as np
from s31_common import *
print("two-pad lines: |S21|-|S12| max (dB), |S11|-|S22| median abs (dB), S21 field0-field4 rms (dB) 1-60 GHz")
for l in TWO_PAD:
    r = []
    for fl in FIELDS:
        f, S = load(l, fl); m = f >= 1e9
        r.append((np.max(abs(dB(S[m, 1, 0]) - dB(S[m, 0, 1]))), np.median(abs(dB(S[m, 0, 0]) - dB(S[m, 1, 1])))))
    f, S0 = load(l, 0); _, S4 = load(l, 4); m = f >= 1e9
    print(f"  line {l:2d}: recip {r[0][0]:.3f}/{r[1][0]:.3f}, S11-S22 {r[0][1]:.2f}/{r[1][1]:.2f}, field diff S21 {np.sqrt(np.mean((dB(S0[m,1,0])-dB(S4[m,1,0]))**2)):.3f}")
print("terminated lines: |S11| median (should be ~1: no probe), |S22| median dB, field diff S22 rms dB")
for l in TERM:
    f, S0 = load(l, 0); _, S4 = load(l, 4); m = f >= 1e9
    print(f"  line {l:2d}: |S11| {np.median(abs(S0[m,0,0])):.3f}, S22 {np.median(dB(S0[m,1,1])):.1f} dB, field diff {np.sqrt(np.mean((dB(S0[m,1,1])-dB(S4[m,1,1]))**2)):.2f} dB")
