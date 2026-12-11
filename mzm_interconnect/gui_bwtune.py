"""
The "EO BW tuning" window: EO bandwidth versus termination resistance RL and electrode length L, for any MZM line
touchstone, alone or cascaded with a driver (+ wire bonds); live predictor (sliders) and optimiser (grid + polish).

  * Line: the .s2p of one electrode (measured or simulated) and its length. MZM Studio extracts alpha, n_m, Zc per
    unit length; any L and any frequency up to f max follow (beyond the file's top frequency: extrapolated, shaded).
  * Structure: line alone (source Rs per line) or driver -> [wire bonds] -> line (push-pull, 50 ohm source).
  * Normalisation: plateau (mean over one standing-wave period) or a single frequency. Both start at the lowest
    frequency recorded in all the touchstones involved (the driver's, if it starts higher).
  * Absolute EO: the EO response per volt of drive, including the driver gain and the length (phase ~ L).
    0 dB = an electrode of the touchstone's length, matched, driven directly by a matched source, at DC.
  * Optimiser: exhaustive grid over the RL and L ranges, then a derivative-free polish from the best grid point.
Engine: bw_tuning.py.
"""
from __future__ import annotations

import csv
import os
import queue
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, ttk

import numpy as np
from matplotlib.figure import Figure

from . import bw_tuning as B

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_AVG = os.path.join(_REPO, "docs", "measurements", "Lisboa v0", "average")
LINES = {"Lisboa 6LS0001 D1 (median)": os.path.join(_AVG, "Lisboa_6LS0001_D1_median.s2p"),
         "Lisboa 6LS0001 D2 (median)": os.path.join(_AVG, "Lisboa_6LS0001_D2_median.s2p")}
_MACOM = "MAOM_25407_MaxGain_MaxPeaking_T90C.s4p"
DRIVER_PATHS = [r"T:\Personal_Folders\Martellosio\MACOM_DRIVER\RE__follow-up_driver_per_applicazioni_1.6T" + "\\" + _MACOM,
                os.path.join(_REPO, "docs", "measurements", "rf_chain_components", _MACOM)]
STRUCTURES = ("Line alone", "Driver (+ wire bonds) + line")
NORMS = {"plateau": "Plateau (one ripple period)", "point": "Single frequency"}
C_MAIN, C_REF, C_ACC, C_BAD = "#4f9cf9", "#8a93a5", "#eb6834", "#e2504a"


def _pts(points):
    return ", ".join(f"{f:g}:{y:g}" for f, y in points)


def _parse_pts(text):
    out = []
    for item in text.replace(";", ",").split(","):
        if item.strip():
            f, y = item.split(":")
            out.append([float(f), float(y)])
    if len(out) < 2 or any(b[0] <= a[0] for a, b in zip(out, out[1:])):
        raise ValueError("mask: at least two points, frequencies increasing")
    return out


def _first_file(paths):
    for q in paths:
        try:
            if q and os.path.isfile(q):
                return q
        except OSError:
            pass
    return ""


class BWTuneWindow(tk.Toplevel):

    def __init__(self, app):                                   # noqa: C901 (layout code)
        super().__init__(app)
        from .gui import Collapsible, FigurePane, ScrollFrame, Tooltip
        self._Tooltip = Tooltip
        self.app = app
        t = self.theme = app.theme
        self.title("EO BW tuning  --  EO bandwidth versus termination and length, predictor and optimiser")
        self.geometry("1550x950")
        self.minsize(1150, 720)
        self.configure(bg=t["bg"])
        self._q = queue.Queue()
        self._closing = False
        self._busy = None
        self._models = {}
        self.opt = None
        self._job = None
        self.vars = {k: tk.StringVar(value=v) for k, v in dict(
            s2p=LINES["Lisboa 6LS0001 D1 (median)"], L_meas="8", ng="2.27", Rs="50", structure=STRUCTURES[1],
            drv=_first_file(DRIVER_PATHS), drv_ports="", drv_data="measured", wb_L="150", wb_R="0",
            norm="plateau", f_norm="1", level="-3", f_max="200", step="50",
            RL_min="40", RL_max="70", L_min="8", L_max="18", dRL="1", dL="0.25",
            objective=B.OBJECTIVES[0], target="100", f_spec="100").items()}
        from .chain import DEFAULT_MASK
        self._mask_default = DEFAULT_MASK
        self.vars["mask_lower"] = tk.StringVar(value=_pts(DEFAULT_MASK["lower"]))
        self.vars["mask_upper"] = tk.StringVar(value=_pts(DEFAULT_MASK["upper"]))
        self.match_ng = tk.BooleanVar(value=True)
        self.wb = tk.BooleanVar(value=True)
        self.overlay = tk.BooleanVar(value=True)
        self.polish = tk.BooleanVar(value=True)
        self.mask_on = tk.BooleanVar(value=True)
        self.require_mask = tk.BooleanVar(value=False)
        self.RL = tk.DoubleVar(value=50.0)
        self.L = tk.DoubleVar(value=8.0)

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

        def file_row(parent, key, label, ftypes):
            row = ttk.Frame(parent, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, style="Muted.TLabel", width=12, anchor="w").pack(side="left", padx=(4, 4))
            e = ttk.Entry(row, textvariable=self.vars[key])
            e.pack(side="left", fill="x", expand=True)
            e.bind("<FocusOut>", lambda ev: self._changed())
            ttk.Button(row, text="Browse", command=lambda: self._browse(key, ftypes)).pack(side="left", padx=4)

        # ---- line -------------------------------------------------------------------
        box = Collapsible(body, "MZM line (electrode touchstone)", t)
        box.pack(fill="x", padx=4)
        file_row(box.body, "s2p", "Touchstone", [("Touchstone 2-port", "*.s2p"), ("All", "*.*")])
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        for name, path in LINES.items():
            ttk.Button(row, text=name.replace(" (median)", " median"),
                       command=lambda p=path: (self.vars["s2p"].set(p), self._changed())).pack(side="left", padx=(4, 2))
        self._entry_row(box.body, "L_meas", "Length in the touchstone (mm)",
                        "Physical length of the electrode in the file: alpha and beta are divided by it.")
        self.line_info = muted(box.body, "")
        ttk.Checkbutton(box.body, text="Optical group index n_g = n_m(f) (no index mismatch)", variable=self.match_ng,
                        command=self._changed).pack(anchor="w", padx=4, pady=(6, 2))
        self.ng_entry = self._entry_row(box.body, "ng", "Fixed n_g (when not matched)",
                                        "Optical group index used when the box above is not ticked.")

        # ---- structure ----------------------------------------------------------------
        box = Collapsible(body, "Structure", t)
        box.pack(fill="x", padx=4)
        for s in STRUCTURES:
            ttk.Radiobutton(box.body, text=s, value=s, variable=self.vars["structure"],
                            command=self._changed).pack(anchor="w", padx=4)
        self._entry_row(box.body, "Rs", "Source R per line, line alone (ohm)", "Source impedance of the line alone.")
        muted(box.body, "Driver: its input is a 50 ohm differential source (as measured); its outputs drive the two "
                        "electrodes (push-pull), each terminated in RL.")
        file_row(box.body, "drv", "Driver", [("Touchstone 4-port", "*.s4p"), ("All", "*.*")])
        self._entry_row(box.body, "drv_ports", "Ports in P, in N, out P, out N",
                        "1-based file ports. Empty = detected from the gain direction and the phase.")
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Data", style="Muted.TLabel", width=12).pack(side="left", padx=(4, 4))
        for v in ("measured", "simulated"):
            ttk.Radiobutton(row, text=v, value=v, variable=self.vars["drv_data"],
                            command=self._changed).pack(side="left", padx=4)
        ttk.Checkbutton(box.body, text="Wire bonds between driver and line", variable=self.wb,
                        command=self._changed).pack(anchor="w", padx=4, pady=(4, 2))
        self._entry_row(box.body, "wb_L", "Inductance per wire (pH)", "")
        self._entry_row(box.body, "wb_R", "Resistance per wire (ohm)", "")
        ttk.Checkbutton(box.body, text="Overlay the line alone (dashed) on the cascade curves", variable=self.overlay,
                        command=self._redraw_soon).pack(anchor="w", padx=4, pady=(4, 2))

        # ---- normalisation ----------------------------------------------------------------
        box = Collapsible(body, "Normalisation, bandwidth level and grid", t)
        box.pack(fill="x", padx=4)
        for k, txt in NORMS.items():
            ttk.Radiobutton(box.body, text=txt, value=k, variable=self.vars["norm"],
                            command=self._changed).pack(anchor="w", padx=4)
        self._entry_row(box.body, "f_norm", "Normalisation frequency (GHz)",
                        "Single-frequency mode. Moved up to the lowest recorded frequency if below it.")
        self._entry_row(box.body, "level", "Bandwidth level (dB)", "")
        self._entry_row(box.body, "f_max", "f max (GHz)", "Top of the grid; the driver file can limit it.")
        self._entry_row(box.body, "step", "Step (MHz)", "Grid step. 50 MHz: about 4000 points to 200 GHz.")
        self.norm_info = muted(box.body, "")
        ttk.Checkbutton(box.body, text="Show and check the mask (normalised EO)", variable=self.mask_on,
                        command=self._redraw_soon).pack(anchor="w", padx=4, pady=(6, 2))
        for k, lab in (("mask_lower", "Lower limit (GHz:dB, ...)"), ("mask_upper", "Upper limit (GHz:dB, ...)")):
            e = self._entry_row(box.body, k, lab, "Mask points, frequency:level, linear between points. Edit them "
                                                  "for the class you target.")
            e.bind("<FocusOut>", lambda ev: self._changed(), add="+")
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Default mask", command=self._mask_reset).pack(side="left", padx=4)
        self.mask_info = muted(box.body, "")

        # ---- predictor ----------------------------------------------------------------
        box = Collapsible(body, "Predictor (live)", t)
        box.pack(fill="x", padx=4)
        for a, b_, lab in (("RL_min", "RL_max", "RL range (ohm)"), ("L_min", "L_max", "L range (mm)")):
            row = ttk.Frame(box.body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=lab, style="Muted.TLabel", width=24, anchor="w").pack(side="left", padx=(4, 4))
            for k in (a, b_):
                e = ttk.Entry(row, textvariable=self.vars[k], width=8)
                e.pack(side="left", padx=2)
                e.bind("<FocusOut>", lambda ev: self._set_scales())
                e.bind("<Return>", lambda ev: self._set_scales())
        self.scales = {}
        for var, lab, res in ((self.RL, "RL (ohm)", 0.5), (self.L, "L (mm)", 0.05)):
            row = ttk.Frame(box.body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=lab, style="Muted.TLabel", width=10, anchor="w").pack(side="left", padx=(4, 4))
            sc = tk.Scale(row, variable=var, orient="horizontal", resolution=res, bg=t["panel"], fg=t["fg"],
                          troughcolor=t.get("entry", t["card"]), highlightthickness=0, length=360,
                          command=lambda v: self._redraw_soon())
            sc.pack(side="left", fill="x", expand=True)
            self.scales[lab] = sc
        self._set_scales()

        # ---- optimiser ----------------------------------------------------------------
        box = Collapsible(body, "Optimiser", t)
        box.pack(fill="x", padx=4)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Objective", style="Muted.TLabel", width=24, anchor="w").pack(side="left", padx=(4, 4))
        ttk.Combobox(row, textvariable=self.vars["objective"], state="readonly", values=B.OBJECTIVES,
                     width=36).pack(side="left", fill="x", expand=True)
        muted(box.body, "Maximise bandwidth: widest bandwidth (with n_g = n_m it tends to the shortest line: the "
                        "efficiency gained with L is not counted). Longest line meeting a target: the most efficient "
                        "electrode that still reaches the target bandwidth. Maximise absolute EO at a frequency: "
                        "largest modulation at that frequency, length and driver gain included (no normalisation).")
        self._entry_row(box.body, "target", "Bandwidth target (GHz)", "Objective: longest line meeting a target.")
        self._entry_row(box.body, "f_spec", "Frequency for absolute EO (GHz)",
                        "Objective: maximise absolute EO at this frequency.")
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Grid steps RL (ohm), L (mm)", style="Muted.TLabel", width=24,
                  anchor="w").pack(side="left", padx=(4, 4))
        for k in ("dRL", "dL"):
            ttk.Entry(row, textvariable=self.vars[k], width=8).pack(side="left", padx=2)
        ttk.Checkbutton(box.body, text="Polish the best grid point (Nelder-Mead / 1-D search)",
                        variable=self.polish).pack(anchor="w", padx=4, pady=2)
        ttk.Checkbutton(box.body, text="Accept only geometries inside the mask", variable=self.require_mask,
                        ).pack(anchor="w", padx=4, pady=2)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Button(row, text="Run grid + optimise", style="Accent.TButton",
                   command=self.action_optimise).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Go to optimum", command=self.action_goto).pack(side="left", padx=2)
        ttk.Button(row, text="Export map (CSV)", command=self.action_export).pack(side="left", padx=2)

        box = Collapsible(body, "Results", t)
        box.pack(fill="x", padx=4)
        self.txt = tk.Text(box.body, height=18, bg=t["card"], fg=t["fg"], relief="flat", font=("Consolas", 8),
                           wrap="none")
        xs = ttk.Scrollbar(box.body, orient="horizontal", command=self.txt.xview)
        self.txt.configure(xscrollcommand=xs.set)
        self.txt.pack(fill="x", padx=4)
        xs.pack(fill="x", padx=4)

        st = tk.Frame(self, bg=t["bg"])
        st.pack(fill="x", padx=10, pady=(0, 8))
        self.status = tk.Label(st, text="Move RL and L; press 'Run grid + optimise' for the map and the optimum",
                               bg=t["bg"], fg=t["muted"], anchor="w", font=("Segoe UI", 9))
        self.status.pack(side="left", fill="x", expand=True)
        self.fig = FigurePane(right, t)
        self.fig.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(80, self._pump)
        self.after(150, self._changed)

    # ------------------------------------------------------------------ widgets
    def _rewrap(self, event):
        wl = max(event.width - 60, 160)
        for lab in self._wrapped:
            try:
                lab.configure(wraplength=wl)
            except tk.TclError:
                pass

    def _entry_row(self, parent, key, label, tip=""):
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        lab = ttk.Label(row, text=label, style="Muted.TLabel", width=30, anchor="w")
        lab.pack(side="left", padx=(4, 4))
        e = ttk.Entry(row, textvariable=self.vars[key], width=12)
        e.pack(side="left", fill="x", expand=True)
        e.bind("<FocusOut>", lambda ev: self._changed())
        e.bind("<Return>", lambda ev: self._changed())
        if tip:
            self._Tooltip(lab, tip, self.theme)
        return e

    def _browse(self, key, ftypes):
        p = filedialog.askopenfilename(parent=self, filetypes=ftypes)
        if p:
            self.vars[key].set(p)
            self._changed()

    def mask(self):
        """Mask from the entries; the default name while the points are the default ones."""
        lo, up = _parse_pts(self.vars["mask_lower"].get()), _parse_pts(self.vars["mask_upper"].get())
        d = self._mask_default
        name = d["name"] if (lo == d["lower"] and up == d["upper"]) else "custom mask (edited points)"
        return {"name": name, "lower": lo, "upper": up}

    def _mask_reset(self):
        self.vars["mask_lower"].set(_pts(self._mask_default["lower"]))
        self.vars["mask_upper"].set(_pts(self._mask_default["upper"]))
        self._changed()

    def _num(self, key):
        return float(self.vars[key].get())

    def _set_scales(self):
        try:
            r = (self._num("RL_min"), self._num("RL_max"))
            l_ = (self._num("L_min"), self._num("L_max"))
        except ValueError:
            return
        self.scales["RL (ohm)"].configure(from_=r[0], to=r[1])
        self.scales["L (mm)"].configure(from_=l_[0], to=l_[1])
        self.RL.set(min(max(self.RL.get(), r[0]), r[1]))
        self.L.set(min(max(self.L.get(), l_[0]), l_[1]))
        self._redraw_soon()

    # ------------------------------------------------------------------ model
    def _make_setup(self, driver: bool) -> B.Setup:
        v = self._num
        return B.Setup(s2p=self.vars["s2p"].get().strip(), L_meas_mm=v("L_meas"), match_ng=self.match_ng.get(),
                       ng=v("ng"), Rs=v("Rs"), use_driver=driver, drv_path=self.vars["drv"].get().strip(),
                       drv_ports=self.vars["drv_ports"].get(), drv_data=self.vars["drv_data"].get(),
                       wb=self.wb.get(), wb_L_pH=v("wb_L"), wb_R=v("wb_R"), f_max=v("f_max"), step_MHz=v("step"),
                       norm=self.vars["norm"].get(), f_norm=v("f_norm"), level=v("level"))

    def _model(self, driver: bool) -> B.Model:
        s = self._make_setup(driver)
        key = repr(s)
        if key not in self._models:
            if len(self._models) > 6:
                self._models.clear()
            self._models[key] = B.Model(s, log=lambda *a: None)
        return self._models[key]

    def _cascade(self):
        return self.vars["structure"].get() == STRUCTURES[1]

    def _changed(self):
        try:
            self.ng_entry.configure(state="disabled" if self.match_ng.get() else "normal")
        except tk.TclError:
            pass
        self.opt = None                                     # the map belongs to the old settings
        self._redraw_soon()

    def _redraw_soon(self):
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
        self._job = self.after(120, self.redraw)

    # ------------------------------------------------------------------ drawing
    def redraw(self):                                       # noqa: C901
        self._job = None
        try:
            ml = self._model(False)
            mc = self._model(True) if self._cascade() else None
        except Exception as exc:
            self.status.config(text=f"model error: {type(exc).__name__}: {exc}")
            return
        RL, L = float(self.RL.get()), float(self.L.get())
        m = mc or ml
        try:
            MASK = self.mask()
            self.mask_info.configure(text=f"Mask: {MASK['name']}. Applied to the normalised response: the verdict "
                                          "depends on the normalisation chosen above.")
        except ValueError as exc:
            MASK = None
            self.mask_info.configure(text=str(exc))
        self._MASK = MASK
        p = m.point(RL, L)
        pl = ml.point(RL, L) if mc is not None else None
        self.line_info.configure(text=f"{os.path.basename(m.s.s2p)}: data {ml.f_floor:g}-{ml.f_data_top:g} GHz; "
                                      f"above {ml.f_data_top:g} GHz the line is extrapolated from its fits.")
        fl = "lowest recorded frequency of the line and the driver" if mc is not None else "lowest recorded frequency of the line"
        self.norm_info.configure(text=f"Reference starts at {m.f_floor:g} GHz ({fl}).")
        tf = self.theme["fig"]
        fig = Figure(figsize=(10, 7), facecolor=tf["bg"])
        if self.opt is not None:
            gs = fig.add_gridspec(2, 2, width_ratios=(1.25, 1))
            ax1, ax2, axm = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[:, 1])
        else:
            ax1, ax2, axm = fig.add_subplot(2, 1, 1), fig.add_subplot(2, 1, 2), None
        name = "cascade" if mc is not None else "line alone"
        bw_txt = (f"> {p.bw:.0f}" if p.clipped else f"{p.bw:.1f}")
        show_mask = self.mask_on.get() and MASK is not None
        mtxt = lambda q: (", mask " + ("pass" if B.mask_margin(q.f, q.norm_dB, MASK)[0] >= 0 else "FAIL")) \
            if show_mask else ""
        ax1.plot(p.f, p.norm_dB, color=C_MAIN, lw=1.5, label=f"{name}: BW {bw_txt} GHz{mtxt(p)}")
        ax2.plot(p.f, p.abs_dB, color=C_MAIN, lw=1.5, label=name)
        if pl is not None and self.overlay.get():
            bl = f"> {pl.bw:.0f}" if pl.clipped else f"{pl.bw:.1f}"
            ax1.plot(pl.f, pl.norm_dB, "--", color=C_REF, lw=1.2, label=f"line alone: BW {bl} GHz{mtxt(pl)}")
            ax2.plot(pl.f, pl.abs_dB, "--", color=C_REF, lw=1.2, label="line alone")
        lev = float(self.vars["level"].get())
        ax1.axhline(lev, color=tf["fg"], lw=0.7, alpha=0.5)
        if not p.clipped:
            ax1.axvline(p.bw, color=C_MAIN, lw=0.7, alpha=0.6)
        w = p.window
        if w[1] > w[0]:
            ax1.axvspan(w[0], w[1], color=C_ACC, alpha=0.25, lw=0, label="reference window")
        else:
            ax1.plot([w[0]], [0], "o", color=C_ACC, ms=5, ls="none", label="reference point")
        for a_ in (ax1, ax2):
            a_.axvspan(ml.f_data_top, p.f[-1], color=tf["grid"], alpha=0.12, lw=0)
        ax2.text(ml.f_data_top, ax2.get_ylim()[0], " line extrapolated beyond its data", fontsize=7,
                 color=tf["fg"], va="bottom")
        top = max(np.nanmax(p.norm_dB) + 1.5, 2)
        if show_mask:
            for side, c in (("lower", tf["fg"]), ("upper", C_BAD)):
                fx, yx = np.array(MASK[side], float).T
                ax1.plot(fx, yx, ":", color=c, lw=1.6, label=f"mask, {side} limit")
            top = max(top, 8.5)
        ax1.set_ylim(max(np.nanmin(p.norm_dB[p.f <= min(p.bw * 1.6, p.f[-1])]) - 1, -20), top)
        ax1.set_ylabel("EO response, normalised (dB)")
        ax2.set_ylabel("EO response, absolute (dB)")
        ax2.set_xlabel("Frequency (GHz)")
        fig.suptitle(f"RL {RL:g} ohm, L {L:g} mm, {NORMS[m.s.norm].lower()}"
                     + (f" at {w[0]:g} GHz" if m.s.norm == "point" else f" {w[0]:g}-{w[1]:.2f} GHz"),
                     fontsize=9, color=tf["fg"])
        for a_ in (ax1, ax2):
            a_.set_xlim(0, p.f[-1])
        # legends never on the curves: the normalised one above its plot, the absolute one in the empty lower left
        leg1 = ax1.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=3, fontsize=7, frameon=False,
                          borderaxespad=0.0)
        leg2 = ax2.legend(loc="lower left", fontsize=7, frameon=False)
        for leg in (leg1, leg2):
            for tx in leg.get_texts():
                tx.set_color(tf["fg"])
        if axm is not None:
            self._draw_map(fig, axm, tf, RL, L)
        for a_ in [ax1, ax2] + ([axm] if axm is not None else []):
            a_.set_facecolor(tf["axes"])
            a_.tick_params(colors=tf["fg"], labelsize=8)
            a_.xaxis.label.set_color(tf["fg"]); a_.yaxis.label.set_color(tf["fg"])
            for s_ in a_.spines.values():
                s_.set_color(tf["grid"])
        for a_ in (ax1, ax2):
            a_.grid(True, alpha=0.25, color=tf["grid"])
        fig.tight_layout(rect=(0, 0, 1, 0.97))
        self.fig.show(fig)
        self._write(p, pl, m)

    def _draw_map(self, fig, ax, tf, RL, L):
        o = self.opt
        kind = B.OBJECTIVES.index(o.objective)
        Z, lab = (o.ABS, f"absolute EO at {float(self.vars['f_spec'].get()):g} GHz (dB)") if kind == 2 else \
            (o.BW, "EO bandwidth (GHz)")
        ext = (o.RL_grid[0], o.RL_grid[-1], o.L_grid[0], o.L_grid[-1])
        im = ax.imshow(Z, origin="lower", aspect="auto", extent=ext, cmap="viridis", interpolation="nearest")
        cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.02)
        cb.set_label(lab, color=tf["fg"], fontsize=8)
        cb.ax.tick_params(colors=tf["fg"], labelsize=7)
        if len(o.RL_grid) > 1 and len(o.L_grid) > 1:
            cs = ax.contour(o.RL_grid, o.L_grid, Z, levels=8, colors="w", linewidths=0.5, alpha=0.6)
            ax.clabel(cs, fontsize=6, fmt="%.0f" if kind != 2 else "%.1f")
            if kind == 1:
                ax.contour(o.RL_grid, o.L_grid, o.BW, levels=[float(self.vars["target"].get())], colors=C_ACC,
                           linewidths=1.6)
        if o.MASK is not None and self.mask_on.get() and len(o.RL_grid) > 1 and len(o.L_grid) > 1:
            if (o.MASK < 0).any():
                ax.contourf(o.RL_grid, o.L_grid, (o.MASK < 0).astype(float), levels=[0.5, 1.5], colors="none",
                            hatches=["////"])
                if (o.MASK >= 0).any():
                    ax.contour(o.RL_grid, o.L_grid, o.MASK, levels=[0.0], colors=C_BAD, linewidths=1.6)
            ax.plot([], [], color=C_BAD, lw=1.6, label="mask limit (hatched: outside)")
        ax.plot(*o.best, marker="*", color=C_ACC, ms=16, mec="k", ls="none", label="optimum", clip_on=False, zorder=5)
        ax.plot(RL, L, marker="o", color="w", ms=7, mec="k", ls="none", label="sliders", clip_on=False, zorder=6)
        ax.margins(0)
        ax.set_xlabel("RL (ohm)")
        ax.set_ylabel("L (mm)")
        nrm = "plateau" if self.vars["norm"].get() == "plateau" else f"normalised at {self.vars['f_norm'].get()} GHz"
        ax.set_title(f"{o.objective}\n{'cascade' if self._cascade() else 'line alone'}, {nrm}", fontsize=8,
                     color=tf["fg"])
        leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3, fontsize=7, frameon=False)
        for tx in leg.get_texts():
            tx.set_color(tf["fg"])

    def _write(self, p, pl, m):
        fs = float(self.vars["f_spec"].get())
        lines = [f"RL {p.RL:g} ohm   L {p.L_mm:g} mm   n_g {'= n_m(f)' if m.s.match_ng else m.s.ng}",
                 f"normalisation: {NORMS[m.s.norm]}, window {p.window[0]:g}-{p.window[1]:.2f} GHz, "
                 f"reference {p.ref_dB:.2f} dB (absolute)", ""]
        for nm_, q in (("cascade" if pl is not None else "line alone", p), ("line alone", pl)):
            if q is None:
                continue
            w = (q.f >= q.window[0]) & (q.f <= q.window[1])
            rip = float(np.ptp(q.abs_dB[w])) if w.sum() > 1 else 0.0
            lines.append(f"{nm_:11s} BW {'> ' if q.clipped else ''}{q.bw:6.1f} GHz | absolute at reference "
                         f"{q.ref_dB:6.2f} dB | at {fs:g} GHz {np.interp(fs, q.f, q.abs_dB):6.2f} dB | "
                         f"ripple in window {rip:.2f} dB p-p")
            if self.mask_on.get() and self._MASK is not None:
                mg, viol = B.mask_margin(q.f, q.norm_dB, self._MASK)
                lines.append(f"{'':11s} mask: " + (f"pass, margin {mg:.2f} dB" if mg >= 0 else "FAIL: " + "; ".join(viol)))
        lines += [""] + m.notes
        if self.opt is not None:
            o = self.opt
            lines += ["", f"optimiser: {o.objective}", f"  grid {len(o.RL_grid)} x {len(o.L_grid)} = "
                      f"{len(o.RL_grid) * len(o.L_grid)} geometries; {o.message}; {o.n_eval} evaluations, {o.seconds:.1f} s"]
            if np.isfinite(o.best[0]):
                bp = o.best_point
                if o.MASK is not None:
                    lines.append(f"  mask: {int((o.MASK >= 0).sum())} of {o.MASK.size} grid geometries inside"
                                 + ("; only those accepted" if o.mask_required else ""))
                lines += [f"  best grid point  RL {o.best_grid[0]:.2f} ohm, L {o.best_grid[1]:.3f} mm",
                          f"  optimum          RL {o.best[0]:.2f} ohm, L {o.best[1]:.3f} mm: BW "
                          f"{'> ' if bp.clipped else ''}{bp.bw:.1f} GHz, absolute at {fs:g} GHz "
                          f"{np.interp(fs, bp.f, bp.abs_dB):.2f} dB"]
                edge = []
                if abs(o.best[0] - o.RL_grid[0]) < 1e-6 or abs(o.best[0] - o.RL_grid[-1]) < 1e-6:
                    edge.append("RL")
                if abs(o.best[1] - o.L_grid[0]) < 1e-6 or abs(o.best[1] - o.L_grid[-1]) < 1e-6:
                    edge.append("L")
                if edge:
                    lines.append(f"  NOTE: optimum on the range limit of {' and '.join(edge)}: the optimum may lie "
                                 "outside the range")
            else:
                lines.append("  " + o.message)
        self.txt.delete("1.0", "end")
        self.txt.insert("end", "\n".join(lines))

    # ------------------------------------------------------------------ actions
    def action_optimise(self):
        try:
            m = self._model(self._cascade())
            args = dict(RL_range=(self._num("RL_min"), self._num("RL_max")),
                        L_range=(self._num("L_min"), self._num("L_max")), dRL=self._num("dRL"), dL=self._num("dL"),
                        objective=self.vars["objective"].get(), target_bw=self._num("target"),
                        f_spec=self._num("f_spec"), polish=self.polish.get(), mask=self.mask(),
                        require_mask=self.require_mask.get())
        except Exception as exc:
            self.status.config(text=f"error: {exc}")
            return

        def work():
            return B.optimise(m, progress=lambda x: self._post("status", f"grid {100 * x:.0f} %"), **args)

        def done(o):
            self.opt = o
            if np.isfinite(o.best[0]):
                self.RL.set(round(o.best[0], 2)); self.L.set(round(o.best[1], 3))
            self.redraw()
        self._run("grid + optimise", work, done)

    def action_goto(self):
        if self.opt is not None and np.isfinite(self.opt.best[0]):
            self.RL.set(round(self.opt.best[0], 2)); self.L.set(round(self.opt.best[1], 3))
            self.redraw()

    def action_export(self):
        if self.opt is None:
            self.status.config(text="run the optimiser first")
            return
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        o = self.opt
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["RL_ohm", "L_mm", "BW_GHz", f"abs_EO_at_{self.vars['f_spec'].get()}GHz_dB", "mask_margin_dB"])
            for i, L in enumerate(o.L_grid):
                for j, R in enumerate(o.RL_grid):
                    w.writerow([f"{R:g}", f"{L:g}", f"{o.BW[i, j]:.3f}", f"{o.ABS[i, j]:.3f}",
                                "" if o.MASK is None else f"{o.MASK[i, j]:.3f}"])
        self.status.config(text=f"map written to {path}")

    # ------------------------------------------------------------------ plumbing
    def close(self):
        self._closing = True
        try:
            self.app.bwtune_window = None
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
