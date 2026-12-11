"""
The RF chain window: the module's blocks in their physical order, each one switched in or out of the cascade.

    source -> cable & board -> FPC -> package -> wire bonds -> driver -> wire bonds -> MZM -> optical output

  * Each block is a touchstone file (wire bonds: inductance and resistance). Tick 'Include' to put it in the
    cascade; one block, two, or all can be cascaded. The diagram above the plots shows what is cascaded.
  * Ports: which file port is in P, in N, out P, out N. Filled in automatically when a file is chosen:
    active blocks (driver) from the gain direction and phase; passive blocks from their through pairs (lower port
    of each pair = input, pair with the lowest port = P: the data cannot tell, so check it).
  * MZM: the touchstone (.s2p) of one electrode line, as measured or simulated. MZM Studio extracts its
    attenuation, microwave index and impedance per unit length and computes the EO response of an electrode of
    the chosen length, push-pull (P drives one arm, N the other), terminated in Rt. Because the line is described
    per unit length and with physical frequency laws, the length and the frequency range can be extrapolated.
  * Excitation: differential, single-ended (P only, N terminated) or common mode, applied at the chain input;
    no block changes with it.
  * Grid: the common range of the included touchstones (the MZM line excepted: it is extrapolated by its fits,
    shaded on the plot). Engine: chain.py.
"""
from __future__ import annotations

import copy
import csv
import json
import os
import queue
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, ttk

import numpy as np
from matplotlib.figure import Figure

from . import chain as C

EXCITATIONS = ("differential", "single-ended (P)", "common")
PLOTS_EO = ("EO response, normalised", "EO response, raw", "Transmission S21 (blocks before the MZM)",
            "Input reflection S11", "Group delay")
PLOTS_EL = ("Transmission S21", "Input reflection S11", "Output reflection S22", "Group delay", "Phase (unwrapped)")
PLOTS = PLOTS_EO + PLOTS_EL
MODE_NAME = {"differential": ("Sdd21", "Sdd11", "Sdd22"), "single-ended (P)": ("S(out P, in P)", "S(in P, in P)", "S(out P, out P)"),
             "common": ("Scc21", "Scc11", "Scc22")}
COLORS = ["#4f9cf9", "#eb6834", "#1baa7d", "#d94f8a", "#9b6cd9", "#d9b23f", "#4fc2d9", "#8a93a5"]

# key, title, kind, short name in the diagram
SLOTS = (("cb", "Cable & board", "ts", "Cable &\nboard"),
         ("fpc", "FPC", "ts", "FPC"),
         ("pkg", "Package", "ts", "Package"),
         ("wb1", "Wire bonds: package - driver", "wire", "Wire\nbonds"),
         ("drv", "Driver", "ts", "Driver"),
         ("wb2", "Wire bonds: driver - MZM", "wire", "Wire\nbonds"),
         ("mzm", "MZM", "mzm", "MZM"))


def _db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-300))


# Default files: the original network paths (company drives) first, then the copies in this repository
# (docs/measurements/rf_chain_components), so the window opens with a complete chain on any machine.
_REPO_FILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "measurements",
                           "rf_chain_components")
_SSA = r"T:\LNOI_Product_Development\CDM128GB\Module Design\SmallSignalAnalysis\Components Touchstone files"
_RENESAS = "U1_Ch3_1st_recomend_000_VCCin_3.3_170_VCCout_3.5_65_VGC_00_Pking_0_Tcom_0x232_T35C.s4p"
DEFAULT_FILES = {
    "cb": ([r"T:\Personal_Folders\Bernardi\CDM simualtion model\Electrical chain\U10-CH1A.s4p"], "U10-CH1A.s4p",
           "1, 3, 2, 4", "measured", False),
    "fpc": ([_SSA + r"\FPC\FLEX100.s4p"], "FLEX100.s4p", "1, 2, 4, 3", "simulated", True),
    "pkg": ([_SSA + r"\Kyocera\dB_SC2018-23-S008_condition1_HFSSDesign1.s16p"],
            "dB_SC2018-23-S008_condition1_HFSSDesign1.s16p", "1, 2, 3, 4", "simulated", True),
    "drv": ([_SSA + "\\Renesas\\RG8G71474C\\AFR_01092024_TComp000\\" + _RENESAS], _RENESAS, "1, 3, 4, 2", "measured", True),
    "mzm": ([r"S:\Compott\Testing\RF TEST PROBE\LISBONA\6LS0001\D1\0.s2p"], "Lisbon_6LS0001_D1_field0.s2p",
            None, None, True),
}
# (network paths, repository copy, ports, data kind, included by default). The cable & board is loaded but not
# included: the default cascade is the module (FPC to MZM), as in the original notebook.


def _default_path(key):
    net, repo, *_ = DEFAULT_FILES[key]
    for q in net + [os.path.join(_REPO_FILES, repo)]:
        try:
            if os.path.isfile(q):
                return q
        except OSError:
            pass
    return ""


def _new_slots(defaults=True):
    s = _empty_slots()
    if not defaults:
        return s
    for key, (_, _, ports, data, inc) in DEFAULT_FILES.items():
        q = _default_path(key)
        if not q:
            continue
        if key == "mzm":
            s[key].update(s2p=q, include=inc)
        else:
            s[key].update(paths=[q], ports=ports, data=data, include=inc,
                          info=f"default file ({'repository copy' if q.startswith(_REPO_FILES) else 'network drive'}): "
                               f"{os.path.basename(q)}")
    for key in ("wb1", "wb2"):
        s[key]["include"] = True
    return s


def _empty_slots():
    s = {}
    for key, _, kind, _ in SLOTS:
        if kind == "ts":
            s[key] = dict(include=False, paths=[], ports="1, 2, 3, 4", data="simulated", info="")
        elif kind == "wire":
            s[key] = dict(include=False, L_pH="150", R_ohm="0")
        else:
            s[key] = dict(include=False, s2p="", L_meas_mm="8", L_target_mm="8", Rt_R="50", ng="2.27", info="")
    return s


class ChainWindow(tk.Toplevel):

    def __init__(self, app):                       # noqa: C901 (layout code)
        super().__init__(app)
        from .gui import Collapsible, FigurePane, ScrollFrame, Tooltip
        self._Tooltip = Tooltip
        self.app = app
        t = self.theme = app.theme
        self.title("RF chain  --  cascade the module blocks, plot the EO response")
        self.geometry("1550x950")
        self.minsize(1150, 720)
        self.configure(bg=t["bg"])
        self._q = queue.Queue()
        self._closing = False
        self._busy = None
        self.results: list = []
        self.frozen: list = []
        self._stale = False
        self.slots = _new_slots()
        self.w = {}                                  # slot widgets / variables
        self.vars = {k: tk.StringVar(value=v) for k, v in dict(
            Rs="50", RL="50", f_max="200", step="10", excitation="differential", norm="plateau",
            f_norm="1", level="-3", plot=PLOTS_EL[0], x_min="", x_max="", y1_min="", y1_max="", y2_min="",
            y2_max="").items()}
        self.mask_on = tk.BooleanVar(value=True)

        pane = ttk.Panedwindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=10, pady=8)
        left = ttk.Frame(pane, style="Panel.TFrame", width=520)
        pane.add(left, weight=0)
        right = ttk.Frame(pane, style="Bg.TFrame")
        pane.add(right, weight=1)
        sf = ScrollFrame(left, t)
        sf.canvas.configure(width=500)
        sf.pack(fill="both", expand=True)
        body = sf.inner
        self._wrapped = []
        left.bind("<Configure>", self._rewrap, add="+")

        def muted(parent, text):
            lab = ttk.Label(parent, text=text, style="Muted.TLabel", wraplength=460, justify="left")
            lab.pack(fill="x", padx=4, pady=(2, 4))
            self._wrapped.append(lab)
            return lab

        # ---- blocks, in physical order -------------------------------------------
        box = Collapsible(body, "Blocks (source -> MZM)", t)
        box.pack(fill="x", padx=4)
        muted(box.body, "Tick 'Include' for the blocks to cascade, in this order. Ports are filled in when a file "
                        "is chosen; check them for passive blocks.")
        for key, title, kind, _ in SLOTS:
            self._slot_ui(box.body, key, title, kind)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=(6, 2))
        ttk.Button(row, text="Save chain", command=self.action_save).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Load chain", command=self.action_load).pack(side="left", padx=2)
        ttk.Button(row, text="Default files", command=lambda: self._apply_slots(_new_slots(True))).pack(side="left", padx=2)
        ttk.Button(row, text="Clear all", command=lambda: self._apply_slots(_new_slots(False))).pack(side="left", padx=2)

        # ---- ends and grid -----------------------------------------------------
        box = Collapsible(body, "Source, load and frequency grid", t, open_=False)
        box.pack(fill="x", padx=4)
        self._entry_row(box.body, self.vars["Rs"], "Source R per line (ohm)",
                        "Source impedance of each input line (P, N). 50 ohm per line = 100 ohm differential.")
        self._entry_row(box.body, self.vars["RL"], "Load R per line (ohm)",
                        "Load of each output line when the MZM is not included.")
        self._entry_row(box.body, self.vars["f_max"], "f max (GHz)",
                        "Upper limit. The included touchstones limit the grid to their common range; only the MZM "
                        "line and the wire bonds can go beyond.")
        self._entry_row(box.body, self.vars["step"], "Step (MHz)", "Common grid step.")

        # ---- excitation and analysis --------------------------------------------
        box = Collapsible(body, "Excitation and analysis", t)
        box.pack(fill="x", padx=4)
        for key, label, values, tip in (
                ("excitation", "Excitation", EXCITATIONS,
                 "Applied at the chain input. Differential: P = +1/sqrt2, N = -1/sqrt2. Single-ended: P only, N "
                 "terminated. Common: both +1/sqrt2. No block changes with it."),
                ("norm", "Normalisation (EO)", ("plateau", "point"),
                 "plateau: 0 dB = mean over one period of the dominant standing-wave ripple (MZM Studio). "
                 "point: value at f norm."),
                ("plot", "Plot", PLOTS_EL, "Without the MZM: electrical transmission and reflections of the "
                                                "cascade. With the MZM: EO response, bandwidth and mask.")):
            row = ttk.Frame(box.body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            lab = ttk.Label(row, text=label, style="Muted.TLabel", width=24, anchor="w")
            lab.pack(side="left", padx=(4, 4))
            cb = ttk.Combobox(row, textvariable=self.vars[key], state="readonly", values=values)
            cb.pack(side="left", fill="x", expand=True)
            cb.bind("<<ComboboxSelected>>", lambda e: self.replot())
            if key == "plot":
                self.plot_cb = cb
            if tip:
                Tooltip(lab, tip, t)
        self._entry_row(box.body, self.vars["f_norm"], "f norm (GHz), EO point mode", "")
        self._entry_row(box.body, self.vars["level"], "EO bandwidth level (dB)", "")
        ttk.Checkbutton(box.body, text="Show mask (normalised EO)", variable=self.mask_on,
                        command=self.replot).pack(anchor="w", padx=4, pady=2)

        # ---- axes ----------------------------------------------------------------
        box = Collapsible(body, "Plot axes (empty = automatic)", t, open_=False)
        box.pack(fill="x", padx=4)
        for a, b, lab in (("x_min", "x_max", "Frequency (GHz)"), ("y1_min", "y1_max", "Top plot"),
                          ("y2_min", "y2_max", "Bottom plot")):
            row = ttk.Frame(box.body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=lab, style="Muted.TLabel", width=24, anchor="w").pack(side="left", padx=(4, 4))
            for k, txt in ((a, "min"), (b, "max")):
                ttk.Label(row, text=txt, style="Muted.TLabel").pack(side="left", padx=(4, 2))
                e = ttk.Entry(row, textvariable=self.vars[k], width=8)
                e.pack(side="left")
                e.bind("<Return>", lambda ev: self.replot())
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Apply", command=self.replot).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Automatic", command=self._axes_auto).pack(side="left", padx=2)

        # ---- run -----------------------------------------------------------------
        box = Collapsible(body, "Run", t)
        box.pack(fill="x", padx=4)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Compute", style="Accent.TButton", command=self.action_compute).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Keep for comparison", command=self.action_freeze).pack(side="left", padx=2)
        ttk.Button(row, text="Clear comparison", command=self.action_clear_frozen).pack(side="left", padx=2)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Export touchstones", command=self.action_export_ts).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Export table (CSV)", command=self.action_export_csv).pack(side="left", padx=2)
        muted(box.body, "Keep for comparison: the curves now on the plot stay there (dashed, labelled #1, #2...) "
                        "while you change a block and compute again, e.g. one driver against another.")

        box = Collapsible(body, "Results", t)
        box.pack(fill="x", padx=4)
        self.txt = tk.Text(box.body, height=16, bg=t["card"], fg=t["fg"], relief="flat", font=("Consolas", 8),
                           wrap="none")
        xs = ttk.Scrollbar(box.body, orient="horizontal", command=self.txt.xview)
        self.txt.configure(xscrollcommand=xs.set)
        self.txt.pack(fill="x", padx=4)
        xs.pack(fill="x", padx=4)

        # ---- right: diagram + plots ------------------------------------------------
        self.diagram = tk.Canvas(right, height=150, bg=t["panel"], highlightthickness=0)
        self.diagram.pack(fill="x", pady=(0, 6))
        self.diagram.bind("<Configure>", lambda e: self._draw_diagram())
        st = tk.Frame(self, bg=t["bg"])
        st.pack(fill="x", padx=10, pady=(0, 8))
        self.status = tk.Label(st, text="Choose the files, tick the blocks to include, then Compute", bg=t["bg"],
                               fg=t["muted"], anchor="w", font=("Segoe UI", 9))
        self.status.pack(side="left", fill="x", expand=True)
        self.fig = FigurePane(right, t)
        self.fig.pack(fill="both", expand=True)

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(80, self._pump)
        self.after(200, self._draw_diagram)

    # ------------------------------------------------------------------ widgets
    def _rewrap(self, event):
        wl = max(event.width - 60, 160)
        for lab in self._wrapped:
            try:
                lab.configure(wraplength=wl)
            except tk.TclError:
                pass

    def _entry_row(self, parent, var, label, tip=""):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        lab = ttk.Label(row, text=label, style="Muted.TLabel", width=24, anchor="w")
        lab.pack(side="left", padx=(4, 4))
        e = ttk.Entry(row, textvariable=var, width=12)
        e.pack(side="left", fill="x", expand=True)
        e.bind("<FocusOut>", lambda ev: self._draw_diagram())
        if tip:
            self._Tooltip(lab, tip, self.theme)
            self._Tooltip(e, tip, self.theme)
        return e

    # ------------------------------------------------------------------ slot widgets
    def _slot_ui(self, parent, key, title, kind):
        t = self.theme
        s = self.slots[key]
        fr = tk.Frame(parent, bg=t["card"], highlightthickness=0)
        fr.pack(fill="x", padx=4, pady=3)
        v = {"include": tk.BooleanVar(value=s["include"])}
        top = tk.Frame(fr, bg=t["card"])
        top.pack(fill="x", padx=6, pady=(4, 2))
        tk.Checkbutton(top, text="Include", variable=v["include"], bg=t["card"], fg=t["fg"], selectcolor=t["entry"],
                       activebackground=t["card"], activeforeground=t["fg"],
                       command=self._changed).pack(side="left")
        tk.Label(top, text=title, bg=t["card"], fg=t["accent"], font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)
        inner = ttk.Frame(fr, style="Panel.TFrame")
        inner.pack(fill="x", padx=6, pady=(0, 4))
        if kind == "ts":
            v["file"] = tk.StringVar(value=self._files_text(s["paths"]))
            row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
            ttk.Label(row, text="Touchstone", style="Muted.TLabel", width=12).pack(side="left")
            ttk.Entry(row, textvariable=v["file"], state="readonly").pack(side="left", fill="x", expand=True, padx=2)
            ttk.Button(row, text="Browse", command=lambda k=key: self._browse_ts(k)).pack(side="left")
            v["ports"] = tk.StringVar(value=s["ports"])
            row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
            lab = ttk.Label(row, text="Ports in P, in N, out P, out N", style="Muted.TLabel", width=26)
            lab.pack(side="left")
            self._Tooltip(lab, "File port numbers (1..n) of the input P, input N, output P, output N lines. For a "
                               "file with more than 4 ports (package) they also pick the 4 ports used.", t)
            e = ttk.Entry(row, textvariable=v["ports"], width=14)
            e.pack(side="left", padx=2)
            e.bind("<FocusOut>", lambda ev: self._changed())
            ttk.Button(row, text="Detect", command=lambda k=key: self._detect(k)).pack(side="left", padx=2)
            ttk.Button(row, text="Raw vs model", command=lambda k=key: self._fit_window(k)).pack(side="left", padx=2)
            v["data"] = tk.StringVar(value=s["data"])
            row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
            lab = ttk.Label(row, text="Data", style="Muted.TLabel", width=12)
            lab.pack(side="left")
            for val in ("simulated", "measured"):
                ttk.Radiobutton(row, text=val, value=val, variable=v["data"]).pack(side="left", padx=4)
            self._Tooltip(lab, "How the file is put on the common frequency grid:\n"
                               "simulated (CST, HFSS, ADS: clean data): cubic spline interpolation, as in the "
                               "original notebook.\n"
                               "measured (VNA: noisy data): the pure delay is removed, the complex S-parameters are "
                               "averaged over 0.3 GHz, then splined, and the delay is restored. Averaging in "
                               "frequency keeps the first ~3 ns of the impulse response: causal, noise removed, "
                               "magnitude and phase consistent. (The original notebook used a vector fit here; on "
                               "these files it does not fit: see the README.)\n"
                               "Suggested automatically from the file header (CST, HFSS, ADS / VNA software), or "
                               "from the noise.", t)
            if key == "drv":
                ttk.Label(inner, text="Several files are plotted together (e.g. gain / peaking settings); each file "
                                      "gets its own ports, detected from its data.",
                          style="Muted.TLabel", wraplength=440, justify="left").pack(anchor="w")
            v["info"] = ttk.Label(inner, text=s["info"], style="Muted.TLabel", wraplength=440, justify="left")
            v["info"].pack(fill="x")
            self._wrapped.append(v["info"])
        elif kind == "wire":
            for k, lab in (("L_pH", "Inductance per wire (pH)"), ("R_ohm", "Resistance per wire (ohm)")):
                v[k] = tk.StringVar(value=s[k])
                row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
                ttk.Label(row, text=lab, style="Muted.TLabel", width=26).pack(side="left")
                e = ttk.Entry(row, textvariable=v[k], width=10)
                e.pack(side="left", padx=2)
                e.bind("<FocusOut>", lambda ev: self._changed())
            ttk.Label(inner, text="One wire on P, one on N: series R + jwL each.", style="Muted.TLabel").pack(anchor="w")
        else:
            v["s2p"] = tk.StringVar(value=s["s2p"])
            row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
            ttk.Label(row, text="Line .s2p", style="Muted.TLabel", width=12).pack(side="left")
            ttk.Entry(row, textvariable=v["s2p"], state="readonly").pack(side="left", fill="x", expand=True, padx=2)
            ttk.Button(row, text="Browse", command=self._browse_s2p).pack(side="left")
            for k, lab in (("L_meas_mm", "Line length in the file (mm)"), ("L_target_mm", "Electrode length (mm)"),
                           ("Rt_R", "Termination (ohm)"), ("ng", "Optical group index")):
                v[k] = tk.StringVar(value=s[k])
                row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=1)
                ttk.Label(row, text=lab, style="Muted.TLabel", width=26).pack(side="left")
                e = ttk.Entry(row, textvariable=v[k], width=10)
                e.pack(side="left", padx=2)
                e.bind("<FocusOut>", lambda ev: self._changed())
            row = ttk.Frame(inner, style="Panel.TFrame"); row.pack(fill="x", pady=2)
            ttk.Button(row, text="Take file and values from the main window", command=self._mzm_from_main).pack(side="left")
            ttk.Button(row, text="Raw vs model", command=lambda: self._fit_window("mzm")).pack(side="left", padx=4)
            v["info"] = ttk.Label(inner, text="Touchstone of one electrode line (measured or CST). Its loss, index and "
                                              "impedance per unit length give the EO response of the chosen electrode "
                                              "length, push-pull (P on one arm, N on the other), terminated in Rt.",
                                  style="Muted.TLabel", wraplength=440, justify="left")
            v["info"].pack(fill="x")
            self._wrapped.append(v["info"])
        self.w[key] = v

    @staticmethod
    def _files_text(paths):
        if not paths:
            return ""
        return os.path.basename(paths[0]) + (f"  (+{len(paths) - 1} more)" if len(paths) > 1 else "")

    def _browse_ts(self, key):
        multi = key == "drv"
        ft = [("Touchstone", "*.s*p *.ts"), ("All", "*.*")]
        paths = list(filedialog.askopenfilenames(parent=self, filetypes=ft)) if multi else \
            [p for p in [filedialog.askopenfilename(parent=self, filetypes=ft)] if p]
        if not paths:
            return
        self.slots[key]["paths"] = paths
        self.w[key]["file"].set(self._files_text(paths))
        self.w[key]["include"].set(True)
        self._detect(key)

    def _browse_s2p(self):
        p = filedialog.askopenfilename(parent=self, filetypes=[("s2p", "*.s2p"), ("All", "*.*")])
        if p:
            self.w["mzm"]["s2p"].set(p)
            self.w["mzm"]["include"].set(True)
            self._changed()

    def _mzm_from_main(self):
        try:
            p = self.app._get_params()
            v = self.w["mzm"]
            v["s2p"].set(str(p["s2p_path"]))
            for k, src in (("L_meas_mm", "L_meas_mm"), ("L_target_mm", "L_target_mm"), ("Rt_R", "Rt_R"), ("ng", "ng")):
                v[k].set(f"{float(p[src]):g}")
            v["include"].set(True)
            self._changed()
        except Exception as exc:
            self.status.config(text=f"main window values not available: {exc}")

    def _parse_ports(self, txt):
        return [int(x) - 1 for x in txt.replace(";", ",").replace(" ", ",").split(",") if x.strip()]

    def _detect(self, key):
        s, v = self.slots[key], self.w[key]
        if not s["paths"]:
            return
        try:
            n = C.read_touchstone(s["paths"][0])
            head = f"{n.nports}-port, {n.f[0] / 1e9:.2f}-{n.f[-1] / 1e9:.1f} GHz, {len(n)} points. "
            if n.nports < 4:
                raise ValueError(f"{n.nports}-port file: a block needs 4 ports (in P, in N, out P, out N)")
            if n.nports == 4:
                d = C.detect_ports(n)
                pm = d["port_map"]
            else:
                use = self._parse_ports(v["ports"].get())
                use = use if len(use) == 4 and max(use) < n.nports else [0, 1, 2, 3]
                d = C.detect_ports(C.reorder(n, use))
                pm = [use[i] for i in d["port_map"]] if d["port_map"] else use
                head += f"Using ports {', '.join(str(i + 1) for i in use)} of {n.nports}. "
            if pm:
                v["ports"].set(", ".join(str(i + 1) for i in pm))
            kind, why = C.data_kind(s["paths"][0])
            v["data"].set(kind)
            s["info"] = head + d["text"] + f" Data: {kind} ({why})."
        except Exception as exc:
            s["info"] = f"{type(exc).__name__}: {exc}"
        v["info"].config(text=s["info"])
        self._changed()

    def _fit_window(self, key):
        """Raw file against the model the chain uses for it (transmission, group delay, input reflection)."""
        self._collect()
        s = self.slots[key]
        title = dict((k, ti) for k, ti, _, _ in SLOTS)[key]
        mode = self.vars["excitation"].get()
        try:
            if key == "mzm":
                if not s["s2p"]:
                    raise ValueError("no line .s2p chosen")
                kind, prm = "mzm", dict(s2p_path=s["s2p"], L_meas_mm=float(s["L_meas_mm"]))
                mode_txt = "line S21 / S11 (single line)"
            else:
                if not s["paths"]:
                    raise ValueError("no file chosen")
                b = [x for x in self._blocks_for_check(key)][0]
                kind, prm = "ts", b["params"]
                mode_txt = f"{MODE_NAME[mode][0]} / {MODE_NAME[mode][1]} ({mode})"
            self.status.config(text=f"{title}: computing raw vs model...")
            self.update_idletasks()
            r = C.fit_check(kind, prm, mode, float(self.vars["step"].get()))
        except Exception as exc:
            self.status.config(text=f"{title}: {type(exc).__name__}: {exc}")
            return
        from .gui import FigurePane
        th = self.theme; tf = th["fig"]
        win = tk.Toplevel(self)
        win.title(f"Raw vs model  --  {title}")
        win.geometry("1000x820")
        win.configure(bg=th["bg"])
        tk.Label(win, text=f"{title}: {r['desc']}\nrms difference: transmission {r['err_T_dB']:.3f} dB, input reflection "
                           f"{r['err_R_dB']:.2f} dB (where |S11| > -40 dB)", bg=th["bg"], fg=th["fg"], justify="left",
                 anchor="w", font=("Segoe UI", 9), wraplength=960).pack(fill="x", padx=10, pady=6)
        fig = Figure(figsize=(9, 7.5), facecolor=tf["bg"])
        axs = [fig.add_subplot(3, 1, i + 1) for i in range(3)]
        gd = lambda f, x: -np.gradient(np.unwrap(np.angle(x)), 2 * np.pi * f * 1e9) * 1e12

        def gd_raw(f, x, span=0.5):
            """raw group delay as the phase slope over +-span/2 GHz (point-to-point it is only noise)"""
            ph = np.unwrap(np.angle(x)); k = max(1, int(round(span / 2 / np.median(np.diff(f)))))
            out = np.full_like(f, np.nan)
            out[k:-k] = -(ph[2 * k:] - ph[:-2 * k]) / (2 * np.pi * (f[2 * k:] - f[:-2 * k]) * 1e9) * 1e12
            return out
        for ax, yr, ym, lab in ((axs[0], _db(r["T_raw"]), _db(r["T_mod"]), "transmission (dB)"),
                                (axs[1], gd_raw(r["f_raw"], r["T_raw"]), gd(r["f_mod"], r["T_mod"]),
                                 "group delay (ps)\n(raw: slope over 0.5 GHz)"),
                                (axs[2], _db(r["R_raw"]), _db(r["R_mod"]), "input reflection (dB)")):
            ax.plot(r["f_raw"], yr, color=tf["fg"], lw=2.2, alpha=0.35, label="raw file")
            ax.plot(r["f_mod"], ym, color="#4f9cf9", lw=1.2, label="model used in the chain")
            ax.set_ylabel(lab, color=tf["fg"])
            ax.set_facecolor(tf["axes"]); ax.grid(True, alpha=0.25, color=tf["grid"])
            ax.tick_params(colors=tf["fg"], labelsize=8)
            for sp in ax.spines.values():
                sp.set_color(tf["grid"])
        ys = gd(r["f_mod"], r["T_mod"]); ys = ys[np.isfinite(ys)]
        if ys.size:
            lo, hi = np.percentile(ys, [1, 99]); pad = 0.5 * max(hi - lo, 5.0)
            axs[1].set_ylim(lo - pad, hi + pad)
        axs[0].set_title(mode_txt, color=tf["fg"], fontsize=9)
        axs[2].set_xlabel("Frequency (GHz)", color=tf["fg"])
        leg = axs[0].legend(fontsize=8, frameon=False, loc="best")
        for txt in leg.get_texts():
            txt.set_color(tf["fg"])
        fig.tight_layout()
        pane = FigurePane(win, th)
        pane.pack(fill="both", expand=True)
        pane.show(fig)
        self.status.config(text=f"{title}: raw vs model shown")

    def _blocks_for_check(self, key):
        """The engine block of one touchstone slot, as the chain would use it (included or not)."""
        keep = self.slots[key]["include"]
        try:
            self.slots[key]["include"] = True
            only = {k: dict(v, include=(k == key)) for k, v in self.slots.items()}
            saved, self.slots = self.slots, only
            return self._blocks()
        finally:
            self.slots = saved
            self.slots[key]["include"] = keep

    def _axes_auto(self):
        for k in ("x_min", "x_max", "y1_min", "y1_max", "y2_min", "y2_max"):
            self.vars[k].set("")
        self.replot()

    def _collect(self):
        """Slot widgets -> self.slots (and return it)."""
        for key, _, kind, _ in SLOTS:
            s, v = self.slots[key], self.w[key]
            s["include"] = bool(v["include"].get())
            if kind == "ts":
                s["ports"], s["data"] = v["ports"].get(), v["data"].get()
            elif kind == "wire":
                s["L_pH"], s["R_ohm"] = v["L_pH"].get(), v["R_ohm"].get()
            else:
                for k in ("s2p", "L_meas_mm", "L_target_mm", "Rt_R", "ng"):
                    s[k] = v[k].get()
        return self.slots

    def _changed(self):
        self._collect()
        self._draw_diagram()
        stale = bool(self.results) and self._snapshot() != getattr(self, "_snap", None)
        if stale != self._stale:
            self._stale = stale
            self.replot()

    def _snapshot(self):
        """Everything that defines the chain: slots plus the electrical settings."""
        import json
        return json.dumps([self.slots] + [self.vars[k].get() for k in ("f_max", "step", "Rs", "RL")],
                          sort_keys=True, default=str)

    def _blocks(self):
        """Included slots -> engine blocks, in physical order."""
        out = []
        for key, title, kind, _ in SLOTS:
            s = self.slots[key]
            if not s["include"]:
                continue
            if kind == "ts":
                if not s["paths"]:
                    raise ValueError(f"{title}: no file chosen")
                pm = self._parse_ports(s["ports"])
                if len(pm) != 4:
                    raise ValueError(f"{title}: give 4 ports (in P, in N, out P, out N)")
                b = C.new_block("touchstone_pair", title)
                maps = None
                if key == "drv" and len(s["paths"]) > 1:      # each driver file: its own detected ports
                    maps = []
                    for q in s["paths"]:
                        d = C.detect_ports(C.read_touchstone(q)) if C.read_touchstone(q).nports == 4 else {"port_map": None}
                        maps.append(d["port_map"] if (d.get("port_map") and d.get("active")) else pm)
                nr, nc = (7, 8) if key == "cb" else (5, 7)      # poles of the original notebook
                b["params"].update(paths=list(s["paths"]), port_map=pm, port_maps=maps,
                                   model="smoothed" if s["data"] == "measured" else "spline",
                                   n_poles_real=nr, n_poles_cmplx=nc, passive=(key != "drv"), sweep=True)
            elif kind == "wire":
                b = C.new_block("bondwire", title)
                b["params"].update(L_pH=float(s["L_pH"]), R_ohm=float(s["R_ohm"]))
            else:
                if not s["s2p"]:
                    raise ValueError("MZM: no line .s2p chosen")
                b = C.new_block("mzm_model", "MZM")
                b["params"].update(s2p_path=s["s2p"], L_meas_mm=float(s["L_meas_mm"]),
                                   L_target_mm=float(s["L_target_mm"]), Rt_R=float(s["Rt_R"]), ng=float(s["ng"]))
            out.append(b)
        if not out:
            raise ValueError("no block included")
        return out

    # ------------------------------------------------------------------ diagram
    def _draw_diagram(self):
        cv = self.diagram
        try:
            cv.delete("all")
            W = max(cv.winfo_width(), 600); H = int(cv["height"])
        except tk.TclError:
            return
        t = self.theme
        inc = [(key, short, kind) for key, _, kind, short in SLOTS if self.slots[key]["include"]]
        mzm_in = any(k == "mzm" for k, _, _ in inc)
        items = [("src", "Source", "src")] + inc + ([] if mzm_in else [("load", "Load", "load")])
        n = len(items)
        gap = W / (n + (0.6 if mzm_in else 0.2))
        bw, bh = min(gap * 0.62, 120), 78
        yP, yN = H / 2 - 16, H / 2 + 16
        xs = [gap * (i + 0.6) for i in range(n)]
        for x0, x1 in zip(xs[:-1], xs[1:]):                         # the two lines, P and N
            for y, lab in ((yP, "P"), (yN, "N")):
                cv.create_line(x0 + bw / 2, y, x1 - bw / 2, y, fill=t["fg"], width=2)
            cv.create_text((x0 + x1) / 2, yP - 8, text="P", fill=t["muted"], font=("Segoe UI", 7))
            cv.create_text((x0 + x1) / 2, yN + 8, text="N", fill=t["muted"], font=("Segoe UI", 7))
        for (key, short, kind), x in zip(items, xs):
            s = self.slots.get(key, {})
            missing = (kind == "ts" and not s.get("paths")) or (kind == "mzm" and not s.get("s2p"))
            fill = {"src": t["entry"], "load": t["entry"], "wire": t["card"]}.get(kind, t["card"])
            outline = t["warn"] if missing else (t["accent"] if key not in ("src", "load") else t["border"])
            cv.create_rectangle(x - bw / 2, H / 2 - bh / 2, x + bw / 2, H / 2 + bh / 2, fill=fill, outline=outline,
                                width=2, dash=(4, 3) if missing else None)
            cv.create_text(x, H / 2 - 12, text=short, fill=t["fg"], font=("Segoe UI", 9, "bold"), justify="center")
            if kind == "src":
                sub = f"{self.vars['Rs'].get()} ohm/line\n{self.vars['excitation'].get()}"
            elif kind == "load":
                sub = f"{self.vars['RL'].get()} ohm/line"
            elif kind == "wire":
                sub = f"{s.get('L_pH', '')} pH, {s.get('R_ohm', '')} ohm"
            elif kind == "mzm":
                sub = (f"{s.get('L_target_mm', '')} mm, Rt {s.get('Rt_R', '')} ohm" if not missing else "no .s2p")
            else:
                nf = len(s.get("paths", []))
                sub = "no file" if missing else (os.path.basename(s["paths"][0])[:16] + (f"\n+{nf - 1} variants" if nf > 1 else ""))
            cv.create_text(x, H / 2 + 18, text=sub, fill=t["muted"], font=("Segoe UI", 7), justify="center",
                           width=bw - 6)
        if mzm_in:
            x = xs[-1] + bw / 2
            cv.create_line(x, H / 2, x + gap * 0.45, H / 2, fill=t["accent"], width=3, arrow="last")
            cv.create_text(x + gap * 0.25, H / 2 - 12, text="optical", fill=t["accent"], font=("Segoe UI", 8))
        if not inc:
            cv.create_text(W / 2, 14, text="no block included", fill=t["muted"], font=("Segoe UI", 9))

    # ------------------------------------------------------------------ save / load
    def _settings(self):
        return {k: v.get() for k, v in self.vars.items()} | {"mask_on": bool(self.mask_on.get())}

    def action_save(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".json", filetypes=[("Chain", "*.json")])
        if not path:
            return
        base = os.path.dirname(os.path.abspath(path))
        rel = lambda q: os.path.relpath(q, base) if q and os.path.splitdrive(q)[0] == os.path.splitdrive(base)[0] else q
        s = copy.deepcopy(self._collect())
        for k, v in s.items():
            if "paths" in v:
                v["paths"] = [rel(q) for q in v["paths"]]
            if v.get("s2p"):
                v["s2p"] = rel(v["s2p"])
        with open(path, "w") as fh:
            json.dump(dict(slots=s, settings=self._settings()), fh, indent=1)
        self.status.config(text=f"chain saved to {path}")

    def action_load(self, path=None):
        path = path or filedialog.askopenfilename(parent=self, filetypes=[("Chain", "*.json"), ("All", "*.*")])
        if not path:
            return
        with open(path) as fh:
            d = json.load(fh)
        base = os.path.dirname(os.path.abspath(path))
        ab = lambda q: q if (not q or os.path.isabs(q)) else os.path.normpath(os.path.join(base, q))
        slots = _new_slots(False)
        for k, v in d.get("slots", {}).items():
            if k in slots:
                slots[k].update(v)
                if "paths" in slots[k]:
                    slots[k]["paths"] = [ab(q) for q in slots[k]["paths"]]
                if "s2p" in slots[k]:
                    slots[k]["s2p"] = ab(slots[k]["s2p"])
        self._apply_slots(slots)
        for k, v in d.get("settings", {}).items():
            if k == "mask_on":
                self.mask_on.set(bool(v))
            elif k in self.vars:
                self.vars[k].set(v)
        self._draw_diagram()
        self.status.config(text=f"chain loaded from {path}")

    def _apply_slots(self, slots):
        """slots dict -> self.slots and the widgets."""
        self.slots = slots
        for key, _, kind, _ in SLOTS:
            s, v = slots[key], self.w[key]
            v["include"].set(bool(s["include"]))
            if kind == "ts":
                v["file"].set(self._files_text(s["paths"])); v["ports"].set(s["ports"]); v["data"].set(s["data"])
                v["info"].config(text=s.get("info", ""))
            elif kind == "wire":
                v["L_pH"].set(s["L_pH"]); v["R_ohm"].set(s["R_ohm"])
            else:
                for k in ("s2p", "L_meas_mm", "L_target_mm", "Rt_R", "ng"):
                    v[k].set(s[k])
        self._draw_diagram()

    # ------------------------------------------------------------------ compute
    def action_compute(self):
        try:
            self._collect()
            blocks = self._blocks()
            fmax, step = float(self.vars["f_max"].get()), float(self.vars["step"].get())
            Rs, RL = float(self.vars["Rs"].get()), float(self.vars["RL"].get())
        except ValueError as exc:
            self.status.config(text=str(exc))
            return
        self._draw_diagram()
        self._snap = self._snapshot()
        log = []

        def work():
            res = C.build(blocks, f_max_GHz=fmax, step_MHz=step, Rs=Rs, RL=RL,
                          log=lambda m: (log.append(m), self._post("status", m.strip())))
            return res, log, blocks

        self._run("compute", work, self._done)

    def _done(self, out):
        self.results, self._log, self._blocks_used = out
        self._stale = False
        def short(b):
            nm = b["name"].split(":")[0]
            ps = b["params"].get("paths", [])
            if b["name"] == "Driver" and len(ps) == 1:      # the driver is the block people swap: name its file
                nm += f" ({os.path.splitext(os.path.basename(ps[0]))[0][:22]})"
            return nm
        names = " + ".join(short(b) for b in self._blocks_used)
        names = names if len(names) <= 90 else names[:87] + "..."
        for r in self.results:
            r.label = names if r.label == "chain" else f"{r.label} | {names}"
        self.replot()

    def action_freeze(self):
        if not self.results:
            return
        tag = f"#{len({t for t, _ in self.frozen}) + 1}"
        self.frozen += [(tag, r) for r in self.results]
        self.status.config(text=f"frozen as {tag}: {len(self.results)} curve(s)")

    def action_clear_frozen(self):
        self.frozen = []
        self.replot()

    def _analyse(self, r):
        """EO bandwidth analysis: only for a chain that ends with the MZM."""
        if not r.ends_eo:
            return None
        T = r.curves[self.vars["excitation"].get()]["T"]
        if np.max(np.abs(T)) < 1e-9:
            return None
        return C.analyse(r.f_GHz, T, norm=self.vars["norm"].get(), f_norm_GHz=float(self.vars["f_norm"].get()),
                         level=float(self.vars["level"].get()), mask=C.DEFAULT_MASK)

    @staticmethod
    def _gd(f_GHz, x):
        return -np.gradient(np.unwrap(np.angle(x)), 2 * np.pi * f_GHz * 1e9) * 1e12

    def _set_plot_options(self, eo):
        opts = PLOTS_EO if eo else PLOTS_EL
        self.plot_cb.configure(values=opts)
        if self.vars["plot"].get() not in opts:
            self.vars["plot"].set(opts[0])

    def replot(self):                                  # noqa: C901
        if not self.results and not self.frozen:
            return
        t = self.theme["fig"]
        mode = self.vars["excitation"].get()
        eo = (self.results or [r for _, r in self.frozen])[0].ends_eo
        self._set_plot_options(eo)
        what = self.vars["plot"].get()
        names = MODE_NAME[mode]
        lines = [(tg, r) for tg, r in ([("", r) for r in self.results] + self.frozen) if r.ends_eo == eo]
        skipped = len(self.results) + len(self.frozen) - len(lines)
        fig = Figure(figsize=(9, 7), facecolor=t["bg"])
        ax = fig.add_subplot(2, 1, 1)
        ax2 = fig.add_subplot(2, 1, 2, sharex=ax)
        rows = []
        for k, (tag, r) in enumerate(lines):
            c = COLORS[k % len(COLORS)]
            ls = "-" if not tag else "--"
            lab = (f"{tag} " if tag else "") + r.label
            if eo and self.vars["plot"].get().startswith("Transmission"):
                lab = lab.replace(" + MZM", "")      # this curve stops at the MZM input
            cv = r.curves[mode]; f = r.f_GHz
            gd = self._gd(f, cv["T"])
            a = self._analyse(r)
            if eo:
                ev = (r.elec_curves or {}).get(mode)
                if what.startswith("Transmission") and ev is None:
                    top = np.full_like(f, np.nan)            # MZM alone: nothing before it
                    bottom = np.full_like(f, np.nan)
                elif what.startswith("Transmission"):
                    top, bottom = _db(ev["T"]), self._gd(f, ev["T"])
                else:
                    top = {"EO response, normalised": a["norm"] if a else _db(cv["T"]), "EO response, raw": _db(cv["T"]),
                           "Input reflection S11": _db(cv["R"]), "Group delay": gd}[what]
                    bottom = _db(cv["R"]) if what == "Group delay" else gd
                if what == "EO response, normalised" and a and not a["clipped"]:
                    ax.axvline(a["bw"], color=c, ls=":", lw=1)
            else:
                top = {"Transmission S21": _db(cv["T"]), "Input reflection S11": _db(cv["R"]),
                       "Output reflection S22": _db(cv["R2"]), "Group delay": gd,
                       "Phase (unwrapped)": np.unwrap(np.angle(cv["T"]))}[what]
                bottom = _db(cv["T"]) if what == "Group delay" else gd
            ax.plot(f, top, ls, color=c, lw=1.4, label=lab)
            ax2.plot(f, bottom, ls, color=c, lw=1.0)
            rows.append((tag, r, a))
        if eo and what == "EO response, normalised":
            ax.axhline(float(self.vars["level"].get()), color=t["grid"], ls=":", lw=1)
            if self.mask_on.get():
                for side, c in (("lower", t["fg"]), ("upper", "#e2504a")):
                    fx, yx = np.array(C.DEFAULT_MASK[side], float).T
                    ax.plot(fx, yx, "--", color=c, lw=1.5)
            ax.set_ylim(max(-35, ax.get_ylim()[0]), max(5, ax.get_ylim()[1]))
        if eo:
            ylab = {"EO response, normalised": "EO response (dB, normalised)", "EO response, raw": "EO response (dB)",
                    "Transmission S21 (blocks before the MZM)": f"|{names[0]}| before the MZM (dB)",
                    "Input reflection S11": f"|{names[1]}| (dB)", "Group delay": "EO group delay (ps)"}[what]
            ylab2 = f"|{names[1]}| (dB)" if what == "Group delay" else (
                f"group delay of {names[0]} (ps)" if what.startswith("Transmission") else "EO group delay (ps)")
        else:
            ylab = {"Transmission S21": f"|{names[0]}| (dB)", "Input reflection S11": f"|{names[1]}| (dB)",
                    "Output reflection S22": f"|{names[2]}| (dB)", "Group delay": f"group delay of {names[0]} (ps)",
                    "Phase (unwrapped)": f"phase of {names[0]} (rad)"}[what]
            ylab2 = f"|{names[0]}| (dB)" if what == "Group delay" else f"group delay of {names[0]} (ps)"
        ax.set_ylabel(f"{ylab}  [{mode}]"); ax2.set_ylabel(ylab2); ax2.set_xlabel("Frequency (GHz)")
        if "group delay" in ylab2:
            ys = np.concatenate([l.get_ydata() for l in ax2.get_lines()]) if ax2.get_lines() else np.array([])
            ys = ys[np.isfinite(ys)]
            if ys.size:                               # robust range: noisy bands make spikes of thousands of ps
                lo, hi = np.percentile(ys, [1, 99]); pad = 0.15 * max(hi - lo, 1.0)
                ax2.set_ylim(lo - pad, hi + pad)
        f_ext = min([r.extrapolated_from_GHz for _, r in lines] + [np.inf])
        if eo and self.vars["plot"].get().startswith("Transmission"):
            f_ext = np.inf                           # the MZM model is not in this curve
        if np.isfinite(f_ext) and lines:
            for a_ in (ax, ax2):
                a_.axvspan(f_ext, max(r.f_GHz[-1] for _, r in lines), color=t["grid"], alpha=0.25, lw=0)
            ax.text(f_ext, ax.get_ylim()[1], " MZM line extrapolated beyond its data", va="top", fontsize=8, color=t["fg"])
        for a_ in (ax, ax2):
            a_.set_facecolor(t["axes"]); a_.grid(True, alpha=0.25, color=t["grid"])
            a_.tick_params(colors=t["fg"], labelsize=8)
            a_.xaxis.label.set_color(t["fg"]); a_.yaxis.label.set_color(t["fg"])
            for s in a_.spines.values():
                s.set_color(t["grid"])
        if lines:
            leg = fig.legend(loc="upper center", ncol=min(3, len(lines)), fontsize=8, frameon=False)
            for txt in leg.get_texts():
                txt.set_color(t["fg"])

        def num(key):
            try:
                return float(self.vars[key].get())
            except ValueError:
                return None
        for a_, lo, hi in ((ax, "x_min", "x_max"), (ax, "y1_min", "y1_max"), (ax2, "y2_min", "y2_max")):
            vlo, vhi = num(lo), num(hi)
            if vlo is None and vhi is None:
                continue
            cur = a_.get_xlim() if lo == "x_min" else a_.get_ylim()
            lim = (cur[0] if vlo is None else vlo, cur[1] if vhi is None else vhi)
            (a_.set_xlim if lo == "x_min" else a_.set_ylim)(*lim)
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        if self._stale:
            fig.text(0.5, 0.5, "chain changed since this plot:\npress Compute", ha="center", va="center",
                     fontsize=16, color="#e2504a", alpha=0.85, weight="bold",
                     bbox=dict(facecolor=t["bg"], edgecolor="#e2504a", alpha=0.8, boxstyle="round"))
        self.fig.show(fig)
        self._write_table(rows, mode, eo, skipped)

    def _write_table(self, rows, mode, eo, skipped=0):
        out = []
        if self.results and hasattr(self, "_log"):
            out += [l for l in self._log] + [""]
        self._table = []
        if eo:
            hdr = f"{'curve':34s} {'EO BW (GHz)':>11s} {'other norm':>10s} {'peak (dB)':>9s} {'ripple (GHz)':>12s} " \
                  f"{'GD mean/pp (ps)':>16s}  mask"
            out += [f"EO response; excitation: {mode}; normalisation: {self.vars['norm'].get()}", hdr, "-" * len(hdr)]
            for tag, r, a in rows:
                name = ((tag + " ") if tag else "") + r.label
                if a is None:
                    out.append(f"{name[:34]:34s} no EO response for this excitation"); continue
                bw = f"> {a['bw']:.1f}" if a["clipped"] else f"{a['bw']:.1f}"
                bwa = f"> {a['bw_alt']:.1f}" if a["clipped_alt"] else f"{a['bw_alt']:.1f}"
                per = f"{a['period']:.2f}" if a["period"] == a["period"] else "none"
                out.append(f"{name[:34]:34s} {bw:>11s} {bwa:>10s} {a['peak']:9.2f} {per:>12s} "
                           f"{a['gd_mean']:7.0f}/{a['gd_pp']:<7.0f}  {a['mask']}")
                self._table.append(dict(curve=name, excitation=mode, norm=self.vars["norm"].get(), eo_bw_GHz=a["bw"],
                                        eo_bw_clipped=a["clipped"], eo_bw_other_norm_GHz=a["bw_alt"], peak_dB=a["peak"],
                                        ripple_GHz=a["period"], gd_mean_ps=a["gd_mean"], gd_pp_ps=a["gd_pp"], mask=a["mask"]))
            if any(np.isfinite(r.extrapolated_from_GHz) for _, r, _ in rows):
                out.append("shaded: MZM line beyond its measured/simulated range (physical fits extrapolated)")
        else:
            fq = (1, 10, 30, 60, 100, 150)
            n21 = MODE_NAME[mode][0]
            hdr = f"{'curve':34s} " + " ".join(f"{q:>6d}" for q in fq) + f" {'max (dB) @GHz':>15s} {'worst S11':>9s} {'GD mean':>8s}"
            out += [f"electrical cascade (no MZM): |{n21}| in dB at the frequencies (GHz) below; excitation {mode}",
                    hdr, "-" * len(hdr)]
            for tag, r, _ in rows:
                name = ((tag + " ") if tag else "") + r.label
                f, cv = r.f_GHz, r.curves[mode]
                m = _db(cv["T"]); vals = []
                for q in fq:
                    vals.append(f"{m[np.argmin(abs(f - q))]:6.1f}" if f[0] <= q <= f[-1] else f"{'-':>6s}")
                k = int(np.argmax(m)); gd = self._gd(f, cv["T"])
                out.append(f"{name[:34]:34s} " + " ".join(vals) + f" {m[k]:7.1f} @{f[k]:5.1f} {np.max(_db(cv['R'])):9.1f} {np.median(gd):8.0f}")
                self._table.append(dict(curve=name, excitation=mode, **{f"S21_{q}GHz_dB": (float(m[np.argmin(abs(f - q))]) if f[0] <= q <= f[-1] else "") for q in fq},
                                        max_dB=float(m[k]), f_max_GHz=float(f[k]), worst_S11_dB=float(np.max(_db(cv["R"]))),
                                        gd_median_ps=float(np.median(gd))))
        if skipped:
            out.append(f"({skipped} frozen curve(s) of the other kind -- {'without' if eo else 'with'} MZM -- not shown)")
        self.txt.delete("1.0", "end")
        self.txt.insert("end", "\n".join(out))

    # ------------------------------------------------------------------ export
    def action_export_ts(self):
        if not self.results:
            return
        d = filedialog.askdirectory(parent=self, title="Folder for the touchstones")
        if not d:
            return
        for r in self.results:
            base = os.path.join(d, f"chain_{r.label}")
            se = rf_plain(r.se)
            se.comments = "RF chain (gui_chain), single-ended; blocks:\n" + "\n".join(r.notes)
            se.write_touchstone(base + "_SE", form="ri")
            mm = r.se.copy()
            mm.se2gmm(p=1 if r.ends_eo else 2)
            mm = rf_plain(mm)
            mm.comments = "RF chain (gui_chain), mixed mode " + (
                "(1 = diff in 100 ohm, 2 = common in 25 ohm, 3 = optical)" if r.ends_eo
                else "(1, 2 = diff in/out 100 ohm; 3, 4 = common in/out 25 ohm)")
            mm.write_touchstone(base + "_MM", form="ri", version="2.0", write_z0=True)
        self.status.config(text=f"{2 * len(self.results)} touchstones written to {d}")

    def action_export_csv(self):
        if not getattr(self, "_table", None):
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path:
            with open(path, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(self._table[0]))
                w.writeheader(); w.writerows(self._table)
            self.status.config(text=f"table written to {path}")

    # ------------------------------------------------------------------ plumbing
    def close(self):
        self._closing = True
        try:
            self.app.chain_window = None
        except Exception:
            pass
        self.destroy()

    def _post(self, kind, payload=None):
        self._q.put((kind, payload))

    def _pump(self):
        if self._closing:
            return
        try:
            while True:
                try:
                    kind, payload = self._q.get_nowait()
                except queue.Empty:
                    break
                try:
                    if kind == "status":
                        self.status.config(text=payload)
                    elif kind == "call":
                        payload()
                except Exception:
                    self.status.config(text="display error: " + traceback.format_exc().splitlines()[-1])
        finally:
            if not self._closing:
                try:
                    self.after(80, self._pump)
                except tk.TclError:
                    pass

    def _run(self, name, work, done=None):
        if self._busy:
            self.status.config(text=f"busy: {self._busy}")
            return
        self._busy = name
        self.status.config(text=f"{name}...")

        def runner():
            try:
                out = work()
                if done is not None:
                    self._post("call", lambda: done(out))
                self._post("status", f"{name}: done")
            except Exception as exc:
                msg = f"{name} failed: {type(exc).__name__}: {exc}"
                self._post("status", msg)
                self._post("call", lambda: (self.txt.delete("1.0", "end"),
                                            self.txt.insert("end", msg + "\n\n" + traceback.format_exc())))
            finally:
                self._busy = None

        threading.Thread(target=runner, daemon=True).start()


def rf_plain(ntw):
    import skrf as rf
    return rf.Network(frequency=ntw.frequency, s=ntw.s, z0=ntw.z0, name=ntw.name)



