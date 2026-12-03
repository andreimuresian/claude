"""Shared loading and two-port helpers for the S31 line measurements (wafer S310004, fields 0 and 4)."""
import os
import numpy as np, skrf as rf
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..")
FIELDS = (0, 4); C0 = 299792458.0; R0 = 50.0
LEN = {0: 8.0, 1: 8.0, 2: 16.45, 3: 16.45, 4: 8.0, 5: 8.0, 6: 16.45, 7: 16.45}       # mm, straight lines
SEG = (5.675, 4.875, 5.925)                                                          # mm, lines 8-12
SEG13 = (16.45, 15.85, 16.25)
TWO_PAD = (0, 2, 4, 6, 8, 10); TERM = (1, 3, 5, 7, 9, 11, 12, 13)

def load(line, field):
    n = rf.Network(os.path.join(DATA, f"{line}_field{field}.s2p")); return n.f, n.s

def s2t(S):
    """S (50 ohm) -> ABCD, arrays (nf, 2, 2)."""
    s11, s12, s21, s22 = S[:, 0, 0], S[:, 0, 1], S[:, 1, 0], S[:, 1, 1]
    A = ((1 + s11) * (1 - s22) + s12 * s21) / (2 * s21); B = R0 * ((1 + s11) * (1 + s22) - s12 * s21) / (2 * s21)
    C = ((1 - s11) * (1 - s22) - s12 * s21) / (2 * s21) / R0; D = ((1 - s11) * (1 + s22) + s12 * s21) / (2 * s21)
    return np.stack([np.stack([A, B], -1), np.stack([C, D], -1)], -2)

def t2s(T):
    A, B, C, D = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]; den = A + B / R0 + C * R0 + D
    return np.stack([np.stack([(A + B / R0 - C * R0 - D) / den, 2 * (A * D - B * C) / den], -1),
                     np.stack([2 / den, (-A + B / R0 - C * R0 + D) / den], -1)], -2)

def tline(g, Z, L):
    """ABCD of a uniform line, g (1/m) and Z arrays, L in m."""
    gl = g * L
    return np.stack([np.stack([np.cosh(gl), Z * np.sinh(gl)], -1), np.stack([np.sinh(gl) / Z, np.cosh(gl)], -1)], -2)

def pads(f, Ls, Cp):
    """Port block: series Ls (H) then shunt Cp (F) seen from the probe; returns (port at the input, port at the output)."""
    w = 2 * np.pi * f; o, z = np.ones_like(f, complex), np.zeros_like(f, complex)
    Ps = np.stack([np.stack([o, 1j * w * Ls], -1), np.stack([z, o], -1)], -2)
    Pc = np.stack([np.stack([o, z], -1), np.stack([1j * w * Cp, o], -1)], -2)
    return Ps @ Pc, Pc @ Ps

def gamma_in(T, ZL):
    """Reflection (50 ohm) looking into an ABCD block terminated by ZL."""
    A, B, C, D = T[:, 0, 0], T[:, 0, 1], T[:, 1, 0], T[:, 1, 1]; Zin = (A * ZL + B) / (C * ZL + D); return (Zin - R0) / (Zin + R0)

dB = lambda x: 20 * np.log10(np.maximum(abs(x), 1e-12))
