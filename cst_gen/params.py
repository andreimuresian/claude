"""
USER SETTINGS - the only file you normally edit.

Units: length in mm, frequency in GHz, time in ns (set by the model).
Each parameter is (expression, description). Expressions may use parameters
defined ABOVE them, exactly like the CST Parameter List.
"""
import os

PARAMS = {
    # --- layer stack (x = vertical) ---------------------------------------
    "SI_H":        ("525/1000",     "Si substrate height"),
    "BOX_H":       ("4.7/1000",     "buried SiO2 height"),
    "SLAB_H":      ("0.275/1000",   "LN slab height"),
    # --- chip ---------------------------------------------------------------
    "DEV_L":       ("3.5",          "chip length (z)"),
    "DEV_W":       ("1.0",          "chip width (y)"),
    "L_OFF":       ("40/1000",      "Si overhang beyond DEV_L in z"),
    # --- electrodes -------------------------------------------------------
    "EL_L":        ("3.0",          "electrode length (z)"),
    "MTX":         ("2.0/1000",     "metal thickness"),
    "WS":          ("10/1000",      "signal width"),
    "WG":          ("30/1000",      "ground width"),
    "GAP":         ("4.15/1000",    "signal-ground gap"),
    "BEND_RADIUS": ("102.5/1000",   "lateral offset of the line (y)"),
    # --- SiO2 cap in the gaps --------------------------------------------
    "CAP_W":       ("2.0/1000",     "SiO2 cap width"),
    "CAP_H":       ("1.4/1000",     "SiO2 cap height"),
    # --- T-notches cut into the grounds ----------------------------------
    "PITCH":       ("200/1000",     "cell period (z)"),
    "W1":          ("2/1000",       "notch neck depth (y)"),
    "L1":          ("10/1000",      "notch neck length (z)"),
    "W2":          ("22/1000",      "notch head depth (y)"),
    "L2":          ("76/1000",      "notch head length (z)"),
    "N_CELL":      ("EL_L/PITCH-1", "extra cells per side (total = N_CELL+1)"),
}

SIM = {
    "F_MIN": 0.0,            # GHz
    "F_MAX": 80.0,           # GHz
    "TOUCHSTONE_SAMPLES": 1001,
}

HERE = os.path.dirname(os.path.abspath(__file__))

# Default tapeout folder (override per run with --tapeout NAME).
TAPEOUT = "GENERAL"
# Results (log, history, .s2p, n/Z/loss) go to  claude\<TAPEOUT>\<run>\  (next to cst_gen).
RESULTS_ROOT = os.path.dirname(HERE)
# Projects are built and solved on the LOCAL disk (fast, safe for GB-sized results):
#   %USERPROFILE%\cst_runs\<TAPEOUT>\<run>\<run>.cst
LOCAL_RUN_DIR = os.path.join(os.environ.get("USERPROFILE", HERE), "cst_runs")
