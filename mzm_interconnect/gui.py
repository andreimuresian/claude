"""
MZM Studio -- a Tk front end over the whole toolkit.

Everything on the left is generated from ``parameters.PARAMS``: to expose a new
physical knob you add one ``ParamSpec`` and the widget, the tooltip, the sweep
menu entry and the CLI flag all appear by themselves.

Tabs
  Response          normalised EO S21 + electrical S11 and S21, with the KPI strip
  Line diagnostics  alpha(f), Zc(f), n_m(f): de-embedded points vs the fit
  Sweep             pick any sweepable parameter, sweep it, plot any metric
  INTERCONNECT      export tables, build the schematic, overlay the solver
  Log               everything the engine said
"""

from __future__ import annotations

import gc
import os
import queue
import threading
import traceback
import webbrowser
from typing import Callable, Optional

import matplotlib
matplotlib.use("TkAgg")

import numpy as np
import tkinter as tk
from matplotlib.backends.backend_tkagg import (FigureCanvasTkAgg,
                                               NavigationToolbar2Tk)
from tkinter import filedialog, messagebox, ttk

from . import parameters as P
from . import sweep as SW
from .extractor import (DARK as FIG_DARK, LIGHT as FIG_LIGHT, bandwidth_spread,
                        diagnostic_figure, eo_figure, export_lumerical_tables,
                        export_touchstone, extraction_warnings, eye_figure,
                        touchstone_ext)
from .physics import device_response, eo_response, link_metrics

APP_TITLE = "MZM Studio  --  traveling-wave Mach-Zehnder modulator explorer"

THEMES = {
    "dark": dict(bg="#12151c", panel="#1b1f27", card="#232833", fg="#dfe4ec",
                 muted="#8a93a5", accent="#4f9cf9", ok="#4fae7c", warn="#d99b2e",
                 err="#e2504a", entry="#2a3040", border="#3a4152", fig=FIG_DARK),
    "light": dict(bg="#eef1f6", panel="#ffffff", card="#ffffff", fg="#1c2028",
                  muted="#66707f", accent="#2f6fd0", ok="#2e8b57", warn="#b8860b",
                  err="#c0392b", entry="#ffffff", border="#cfd6e0", fig=FIG_LIGHT),
}


# =====================================================================
# Small widgets
# =====================================================================
class Tooltip:
    """Hover help, so every parameter can carry its physical meaning."""

    DELAY_MS = 550

    def __init__(self, widget, text: str, theme: dict):
        self.widget, self.text, self.theme = widget, text, theme
        self.tip = None
        self._job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<Button>", self._hide, add="+")

    def _schedule(self, _evt=None):
        # A hover delay keeps a pointer sweeping across the sidebar from
        # creating (and tearing down) dozens of override-redirect Toplevels.
        self._cancel()
        try:
            self._job = self.widget.after(self.DELAY_MS, self._show)
        except tk.TclError:
            pass

    def _cancel(self):
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _show(self, _evt=None):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 18
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, justify="left", wraplength=330,
                 bg=self.theme["card"], fg=self.theme["fg"],
                 relief="solid", bd=1, padx=8, pady=6,
                 font=("Segoe UI", 8)).pack()

    def _hide(self, _evt=None):
        self._cancel()
        if self.tip:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


class ScrollFrame(ttk.Frame):
    """Vertically scrollable container (the parameter sidebar)."""

    def __init__(self, master, theme, **kw):
        super().__init__(master, **kw)
        self.canvas = tk.Canvas(self, bd=0, highlightthickness=0,
                                bg=theme["panel"], width=330)
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = ttk.Frame(self.canvas, style="Panel.TFrame")
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind_all(seq, self._wheel, add="+")

    def _wheel(self, event):
        try:
            if not str(self.canvas.winfo_containing(event.x_root, event.y_root)
                       ).startswith(str(self.canvas)):
                return
        except Exception:
            return
        delta = 1 if getattr(event, "num", None) == 5 else (
            -1 if getattr(event, "num", None) == 4 else -int(event.delta / 120))
        self.canvas.yview_scroll(delta, "units")


class Collapsible(ttk.Frame):
    """A titled, click-to-fold group of parameters."""

    def __init__(self, master, title: str, theme: dict, open_: bool = True):
        super().__init__(master, style="Panel.TFrame")
        self.theme = theme
        self._open = tk.BooleanVar(value=open_)
        self.header = tk.Frame(self, bg=theme["card"], cursor="hand2")
        self.header.pack(fill="x", pady=(6, 0))
        self.arrow = tk.Label(self.header, text="v" if open_ else ">",
                              bg=theme["card"], fg=theme["accent"],
                              font=("Segoe UI", 8, "bold"), width=2)
        self.arrow.pack(side="left", padx=(8, 0), pady=4)
        self.title = tk.Label(self.header, text=title.upper(), bg=theme["card"],
                              fg=theme["muted"], font=("Segoe UI", 8, "bold"),
                              anchor="w")
        self.title.pack(side="left", fill="x", expand=True, pady=4)
        self.body = ttk.Frame(self, style="Panel.TFrame")
        if open_:
            self.body.pack(fill="x", padx=4)
        for w in (self.header, self.arrow, self.title):
            w.bind("<Button-1>", self.toggle)

    def toggle(self, _evt=None):
        self._open.set(not self._open.get())
        if self._open.get():
            self.body.pack(fill="x", padx=4)
            self.arrow.config(text="v")
        else:
            self.body.forget()
            self.arrow.config(text=">")


class KpiStrip(ttk.Frame):
    """The row of headline numbers above the plots."""

    FIELDS = [
        ("bw", "EO bandwidth", "GHz", "accent"),
        ("bwe", "Electrical S21 BW", "GHz (-3 dB)", "accent"),
        ("vpi", "V_pi (device)", "V", "fg"),
        ("vpil", "V_pi x L", "V.cm", "fg"),
        ("er", "Extinction ratio", "dB", "fg"),
        ("chirp", "Chirp alpha", "", "fg"),
        ("walk", "|n_m - n_g| @BW", "", "fg"),
        ("s11", "Worst S11", "dB", "fg"),
    ]

    def __init__(self, master, theme):
        super().__init__(master, style="Panel.TFrame")
        self.theme = theme
        self.values = {}
        self.units = {}
        for i, (key, label, unit, color) in enumerate(self.FIELDS):
            card = tk.Frame(self, bg=theme["card"], bd=0,
                            highlightbackground=theme["border"], highlightthickness=1)
            card.grid(row=0, column=i, sticky="nsew", padx=3, pady=3)
            self.columnconfigure(i, weight=1)
            tk.Label(card, text=label.upper(), bg=theme["card"], fg=theme["muted"],
                     font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=9, pady=(6, 0))
            v = tk.Label(card, text="--", bg=theme["card"], fg=theme[color],
                         font=("Segoe UI", 16, "bold"))
            v.pack(anchor="w", padx=9)
            u = tk.Label(card, text=unit, bg=theme["card"], fg=theme["muted"],
                         font=("Segoe UI", 7))
            u.pack(anchor="w", padx=9, pady=(0, 6))
            self.values[key] = v
            self.units[key] = u

    def set_unit(self, key, text):
        if key in self.units:
            self.units[key].config(text=text)

    def update_values(self, res, lm, clipped=False):
        def fmt(x, n=2):
            if x is None or not np.isfinite(x):
                return "inf"
            return f"{x:.{n}f}"
        self.values["bw"].config(
            text=fmt(res.bw_GHz) + (" +" if clipped else ""),
            fg=self.theme["warn"] if clipped else self.theme["accent"])
        bwe = getattr(res, "bw_elec_GHz", float("nan"))
        clip_e = bool(getattr(res, "bw_elec_clipped", False))
        self.values["bwe"].config(
            text=fmt(bwe) + (" +" if clip_e else ""),
            fg=self.theme["warn"] if clip_e else self.theme["accent"])
        self.values["vpi"].config(text=fmt(lm.vpi_eff_V))
        self.values["vpil"].config(text=fmt(lm.vpi_L_Vcm))
        self.values["er"].config(text=fmt(lm.er_dB, 1))
        self.values["chirp"].config(text=fmt(lm.chirp_alpha, 3))
        self.values["walk"].config(text=fmt(res.walkoff_at_bw, 3))
        self.values["s11"].config(text=fmt(res.s11_worst_dB, 1))


class FigurePane(ttk.Frame):
    """
    Holds one matplotlib figure and swaps it out cleanly on redraw.

    Matplotlib binds <Configure> straight to a full Agg re-render, and a single
    redraw of these figures costs ~90 ms. A window-manager resize drag emits
    Configure continuously, so the events arrive faster than they can be served
    and the whole application stops responding. We therefore take over the
    <Configure> binding and coalesce a storm of them into one redraw once the
    resize has settled, skipping panes on notebook tabs that are not visible.
    """

    RESIZE_DEBOUNCE_MS = 120

    class _SizeEvent:
        __slots__ = ("width", "height")

    def __init__(self, master, theme, toolbar=True):
        super().__init__(master, style="Panel.TFrame")
        self.theme, self.toolbar = theme, toolbar
        self.canvas = None
        self.tb = None
        self.figure = None
        self._resize_job = None
        self._pending_size = None
        self.placeholder = tk.Label(
            self, text="Load a Touchstone file and press  Extract + analyse",
            bg=theme["panel"], fg=theme["muted"], font=("Segoe UI", 10))
        self.placeholder.pack(expand=True)

    def show(self, fig):
        self._cancel_resize()
        if self.placeholder is not None:
            self.placeholder.destroy()
            self.placeholder = None
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
        if self.tb is not None:
            self.tb.destroy()
        self.canvas = self.tb = None
        # The old canvas holds a Tk PhotoImage and the old toolbar Tk variables.
        # Free them HERE, on the main thread: left to the cyclic garbage
        # collector they are freed by whichever thread allocates next -- often a
        # worker -- and a Tcl object deleted from another thread aborts the whole
        # process ("Tcl_AsyncDelete: async handler deleted by the wrong thread").
        gc.collect()
        self.figure = fig
        self.canvas = FigureCanvasTkAgg(fig, master=self)
        self.canvas.draw()
        if self.toolbar:
            # The toolbar's icons are light-background PNGs, so it keeps its
            # native colour even in the dark theme -- recolouring it makes the
            # icons unreadable.
            self.tb = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
            self.tb.update()
            self.tb.pack(side="bottom", fill="x")
        widget = self.canvas.get_tk_widget()
        widget.pack(side="top", fill="both", expand=True)
        # Replace matplotlib's own <Configure> -> resize binding with ours.
        widget.bind("<Configure>", self._queue_resize)
        widget.bind("<Map>", self._on_map, add="+")

    def _cancel_resize(self):
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except Exception:
                pass
            self._resize_job = None

    def _queue_resize(self, event):
        self._pending_size = (event.width, event.height)
        self._cancel_resize()
        try:
            self._resize_job = self.after(self.RESIZE_DEBOUNCE_MS, self._apply_resize)
        except tk.TclError:
            pass

    def _apply_resize(self):
        self._resize_job = None
        if self.canvas is None or self._pending_size is None:
            return
        widget = self.canvas.get_tk_widget()
        try:
            if not widget.winfo_ismapped():
                return            # hidden tab: keep the size, redraw on <Map>
        except tk.TclError:
            return
        w, h = self._pending_size
        self._pending_size = None
        evt = self._SizeEvent()
        evt.width, evt.height = w, h
        try:
            self.canvas.resize(evt)
        except Exception:
            pass

    def _on_map(self, _evt=None):
        if self._pending_size is not None:
            self._apply_resize()


# =====================================================================
# The application
# =====================================================================
class MZMStudio(tk.Tk):

    def __init__(self, theme_name: str = "dark", initial: Optional[dict] = None):
        super().__init__()
        self.theme_name = theme_name
        self.theme = THEMES[theme_name]
        self.title(APP_TITLE)
        self.geometry("1580x960")
        self.minsize(1180, 740)
        self.configure(bg=self.theme["bg"])

        self.vars: dict[str, tk.Variable] = {}
        self.fit = None
        self.result = None
        self.sweep_result = None
        self.lumerical_overlay = None
        self.eye_result = None
        # The lumapi session object owns the INTERCONNECT process: if nothing
        # holds a reference it is garbage-collected and the window closes by
        # itself. Keep it on the app, not in a local variable.
        self.ic_builder = None
        self._closing = False
        self._busy = False
        self._cancel = threading.Event()
        self._q: queue.Queue = queue.Queue()

        self._init_style()
        self._build_header()
        self._build_body()
        self._build_model_selector()
        self._build_status()

        params = P.defaults()
        if initial:
            params.update(initial)
        self._set_params(params)

        self.bind("<F5>", lambda e: self.action_analyse())
        self.bind("<Control-s>", lambda e: self.action_save_session())
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(80, self._pump)

    def _on_close(self):
        self._closing = True
        if self.ic_builder is not None:
            try:
                self.ic_builder.close()
            except Exception:
                pass
            self.ic_builder = None
        self.destroy()

    # ---------------- styling ----------------------------------------
    def _init_style(self):
        t = self.theme
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=t["panel"], foreground=t["fg"],
                    fieldbackground=t["entry"], bordercolor=t["border"],
                    font=("Segoe UI", 9))
        s.configure("TFrame", background=t["panel"])
        s.configure("Panel.TFrame", background=t["panel"])
        s.configure("Bg.TFrame", background=t["bg"])
        s.configure("TLabel", background=t["panel"], foreground=t["fg"])
        s.configure("Muted.TLabel", background=t["panel"], foreground=t["muted"],
                    font=("Segoe UI", 8))
        s.configure("TEntry", fieldbackground=t["entry"], foreground=t["fg"],
                    insertcolor=t["fg"], bordercolor=t["border"])
        s.configure("TCombobox", fieldbackground=t["entry"], background=t["entry"],
                    foreground=t["fg"], arrowcolor=t["fg"], bordercolor=t["border"])
        s.map("TCombobox", fieldbackground=[("readonly", t["entry"])],
              foreground=[("readonly", t["fg"])])
        self.option_add("*TCombobox*Listbox.background", t["entry"])
        self.option_add("*TCombobox*Listbox.foreground", t["fg"])
        self.option_add("*TCombobox*Listbox.selectBackground", t["accent"])
        s.configure("TCheckbutton", background=t["panel"], foreground=t["fg"])
        s.map("TCheckbutton", background=[("active", t["panel"])])
        s.configure("TButton", background=t["card"], foreground=t["fg"],
                    bordercolor=t["border"], focuscolor=t["panel"], padding=(10, 5))
        s.map("TButton", background=[("active", t["border"])])
        s.configure("Accent.TButton", background=t["accent"], foreground="#ffffff",
                    font=("Segoe UI", 9, "bold"), padding=(14, 6))
        s.map("Accent.TButton", background=[("active", t["accent"])])
        s.configure("TNotebook", background=t["bg"], bordercolor=t["border"])
        s.configure("TNotebook.Tab", background=t["panel"], foreground=t["muted"],
                    padding=(16, 7), font=("Segoe UI", 9))
        s.map("TNotebook.Tab", background=[("selected", t["card"])],
              foreground=[("selected", t["fg"])])
        s.configure("TProgressbar", background=t["accent"], troughcolor=t["card"],
                    bordercolor=t["border"])
        s.configure("TPanedwindow", background=t["bg"])
        s.configure("TSeparator", background=t["border"])

    # ---------------- header ------------------------------------------
    def _build_header(self):
        t = self.theme
        bar = tk.Frame(self, bg=t["bg"])
        bar.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(bar, text="MZM STUDIO", bg=t["bg"], fg=t["fg"],
                 font=("Segoe UI", 14, "bold")).pack(side="left")
        tk.Label(bar, text="traveling-wave Mach-Zehnder  |  CST S-parameters "
                           "-> EO bandwidth -> INTERCONNECT",
                 bg=t["bg"], fg=t["muted"], font=("Segoe UI", 9)).pack(side="left", padx=12)
        self._header_bar = bar

        ttk.Button(bar, text="Load session", command=self.action_load_session).pack(side="right", padx=3)
        ttk.Button(bar, text="Bend window", command=self.action_open_bend).pack(side="right", padx=3)
        ttk.Button(bar, text="EO BW tuning", command=self.action_open_bwtune).pack(side="right", padx=3)
        ttk.Button(bar, text="RF chain", command=self.action_open_chain).pack(side="right", padx=3)
        ttk.Button(bar, text="Save session", command=self.action_save_session).pack(side="right", padx=3)
        ttk.Button(bar, text=("Light theme" if self.theme_name == "dark" else "Dark theme"),
                   command=self.action_toggle_theme).pack(side="right", padx=3)

        # A non-modal banner. Errors must never be reported with a modal dialog
        # from a background job: INTERCONNECT takes focus when it launches, the
        # dialog ends up behind it, and its grab makes the app look frozen.
        self.banner = tk.Frame(self, bg=t["err"])
        self.banner_text = tk.Label(self.banner, text="", bg=t["err"], fg="#ffffff",
                                    anchor="w", justify="left", padx=12, pady=7,
                                    font=("Segoe UI", 9))
        self.banner_text.pack(side="left", fill="x", expand=True)
        tk.Button(self.banner, text="Show log", bg=t["err"], fg="#ffffff", bd=0,
                  activebackground=t["err"], cursor="hand2",
                  font=("Segoe UI", 8, "bold"),
                  command=lambda: self.nb.select(self.tab_log)).pack(side="right", padx=4)
        tk.Button(self.banner, text="X", bg=t["err"], fg="#ffffff", bd=0,
                  activebackground=t["err"], cursor="hand2",
                  font=("Segoe UI", 9, "bold"),
                  command=self.hide_banner).pack(side="right", padx=(4, 10))

    def _build_model_selector(self):
        """Single line (the device, unchanged) or Crosstalk (two adjacent
        electrodes, in their own window). The variable is a registry
        parameter, so sessions keep the choice."""
        t = self.theme
        bar = self._header_bar
        tk.Label(bar, text="Model:", bg=t["bg"], fg=t["muted"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(18, 4))
        var = self.vars["xt_model"]
        cb = ttk.Combobox(bar, textvariable=var, state="readonly", width=24,
                          values=P.BY_KEY["xt_model"].choices)
        cb.pack(side="left")
        Tooltip(cb, P.BY_KEY["xt_model"].help, t)
        var.trace_add("write", lambda *a: self.after_idle(self._on_model_change))

    def _on_model_change(self):
        model = str(self.vars["xt_model"].get())
        wanted = ("xtalk_s4p_window" if "s4p" in model else
                  "xtalk_window" if model.startswith("Crosstalk") else None)
        for attr in ("xtalk_window", "xtalk_s4p_window"):
            win = getattr(self, attr, None)
            if win is not None and attr != wanted:
                try:
                    win.close()
                except tk.TclError:
                    setattr(self, attr, None)
        if wanted == "xtalk_window":
            self.action_open_xtalk()
        elif wanted == "xtalk_s4p_window":
            self.action_open_xtalk_s4p()

    def _raise_window(self, attr: str) -> bool:
        win = getattr(self, attr, None)
        if win is None:
            return False
        try:
            win.deiconify()
            win.lift()
            win.focus_set()
            return True
        except tk.TclError:
            setattr(self, attr, None)
            return False

    def action_open_chain(self):
        """The RF chain window (gui_chain.py): cascade touchstones, bond wires and the MZM model."""
        if self._raise_window("chain_window"):
            return
        from .gui_chain import ChainWindow
        self.chain_window = ChainWindow(self)

    def action_open_bwtune(self):
        """The EO BW tuning window (gui_bwtune.py): EO bandwidth versus RL and L, predictor and optimiser."""
        if self._raise_window("bwtune_window"):
            return
        from .gui_bwtune import BWTuneWindow
        self.bwtune_window = BWTuneWindow(self)

    def action_open_xtalk(self):
        """The Crosstalk window (gui_xtalk.py): two adjacent electrodes as one
        coupled line. The single-line model is not touched."""
        if self._raise_window("xtalk_window"):
            return
        from .gui_xtalk import XtalkWindow
        self.xtalk_window = XtalkWindow(self)

    def action_open_xtalk_s4p(self):
        """The Crosstalk-from-s4p window (gui_xtalk_s4p.py): a coupled pair from
        its own 4-port Touchstone file, at the simulated length."""
        if self._raise_window("xtalk_s4p_window"):
            return
        from .gui_xtalk_s4p import XtalkS4PWindow
        self.xtalk_s4p_window = XtalkS4PWindow(self)

    def show_banner(self, message: str):
        try:
            self.banner_text.config(text=message)
            self.banner.pack(fill="x", padx=12, pady=(0, 2), before=self._body_pane)
        except tk.TclError:
            pass

    def hide_banner(self):
        try:
            self.banner.pack_forget()
        except tk.TclError:
            pass

    # ---------------- body ---------------------------------------------
    def _build_body(self):
        t = self.theme
        pane = ttk.Panedwindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=12, pady=6)
        self._body_pane = pane

        # ---- left: parameters ----
        left = ttk.Frame(pane, style="Panel.TFrame")
        pane.add(left, weight=0)

        act = ttk.Frame(left, style="Panel.TFrame")
        act.pack(fill="x", padx=8, pady=8)
        ttk.Button(act, text="Extract + analyse   (F5)", style="Accent.TButton",
                   command=self.action_analyse).pack(fill="x")
        self.auto_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(act, text="Re-analyse when a value changes",
                        variable=self.auto_var).pack(anchor="w", pady=(6, 0))

        self.sidebar = ScrollFrame(left, t)
        self.sidebar.pack(fill="both", expand=True)
        self._build_param_widgets(self.sidebar.inner)

        # ---- right: results ----
        right = ttk.Frame(pane, style="Bg.TFrame")
        pane.add(right, weight=1)

        self.kpi = KpiStrip(right, t)
        self.kpi.pack(fill="x", padx=2, pady=(0, 6))

        self.nb = ttk.Notebook(right)
        self.nb.pack(fill="both", expand=True)

        self.tab_response = ttk.Frame(self.nb, style="Panel.TFrame")
        self.tab_diag = ttk.Frame(self.nb, style="Panel.TFrame")
        self.tab_eye = ttk.Frame(self.nb, style="Panel.TFrame")
        self.tab_sweep = ttk.Frame(self.nb, style="Panel.TFrame")
        self.tab_lum = ttk.Frame(self.nb, style="Panel.TFrame")
        self.tab_log = ttk.Frame(self.nb, style="Panel.TFrame")
        for f, n in ((self.tab_response, "Response"), (self.tab_diag, "Line diagnostics"),
                     (self.tab_eye, "Eye diagram"), (self.tab_sweep, "Sweep"),
                     (self.tab_lum, "INTERCONNECT"), (self.tab_log, "Log")):
            self.nb.add(f, text=n)

        rbar = ttk.Frame(self.tab_response, style="Panel.TFrame")
        rbar.pack(fill="x", padx=8, pady=(8, 0))
        ttk.Button(rbar, text="Export Touchstone", style="Accent.TButton",
                   command=self.action_export_touchstone).pack(side="left")
        ttk.Label(rbar, text="writes S11 and electrical S21 (.s2p), S11 and EO S21 (.s2p), "
                            "or both S21 with EO as port 3 (.s3p) -- set 'Touchstone content' under Export -- "
                            "at the settings currently in the sidebar, with every one of "
                            "them recorded in the header",
                  style="Muted.TLabel", wraplength=740, justify="left").pack(side="left", padx=12)
        self.fig_response = FigurePane(self.tab_response, t)
        self.fig_response.pack(fill="both", expand=True)
        self.fig_diag = FigurePane(self.tab_diag, t)
        self.fig_diag.pack(fill="both", expand=True)

        self._build_eye_tab()
        self._build_sweep_tab()
        self._build_lumerical_tab()
        self._build_log_tab()

    # ---------------- parameter widgets --------------------------------
    def _build_param_widgets(self, parent):
        t = self.theme
        self._rows = []                     # (spec, row frame) in display order
        for group in P.GROUPS:
            specs = [s for s in P.PARAMS if s.group == group]
            if group in ("Bend design", "Crosstalk"):
                # edited in the Bend / Crosstalk window; the variables live here so that
                # sessions save and load them with everything else
                for spec in specs:
                    self.vars[spec.key] = tk.StringVar(value=str(spec.default))
                continue
            box = Collapsible(parent, group, t,
                              open_=group not in ("Lumerical", "Arm imbalance"))
            box.pack(fill="x", padx=4)
            for spec in specs:
                self._add_param_row(box.body, spec)
        self._refresh_visibility()
        self._update_bend_match()

    def _refresh_visibility(self):
        """Show only the parameters that exist for the current settings, e.g.
        one length field per electrode section once there are bends. Rows are
        re-packed in registry order so they never shuffle."""
        try:
            p = self._get_params()
        except Exception:
            return
        for spec, row in self._rows:
            if spec.visible_if is not None:
                row.pack_forget()
        prev = None
        for spec, row in self._rows:
            show = spec.visible_if is None or bool(spec.visible_if(p))
            if spec.visible_if is not None and show:
                if prev is not None and prev.master is row.master:
                    row.pack(fill="x", pady=2, after=prev)
                else:
                    row.pack(fill="x", pady=2)
            if show:
                prev = row

    def _add_param_row(self, parent, spec: P.ParamSpec):
        t = self.theme
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=2)

        lab = ttk.Label(row, text=spec.display, style="Muted.TLabel", width=24, anchor="w")
        lab.pack(side="left", padx=(4, 4))
        if spec.help:
            Tooltip(lab, f"{spec.label}\n\n{spec.tooltip}", t)

        if spec.kind == "bool":
            var = tk.BooleanVar(value=bool(spec.default))
            w = ttk.Checkbutton(row, variable=var, command=self._on_change)
            w.pack(side="left")
        elif spec.kind == "choice":
            var = tk.StringVar(value=str(spec.default))
            w = ttk.Combobox(row, textvariable=var, values=list(spec.choices),
                             state="readonly", width=14)
            w.pack(side="left", fill="x", expand=True)
            w.bind("<<ComboboxSelected>>", lambda e: self._on_change())
            if spec.key == "bend_model":
                ttk.Button(row, text="Bend window", command=self.action_open_bend).pack(
                    side="left", padx=2)
        elif spec.kind in ("path", "dirpath"):
            var = tk.StringVar(value=str(spec.default))
            w = ttk.Entry(row, textvariable=var)
            w.pack(side="left", fill="x", expand=True)
            ttk.Button(row, text="...", width=3,
                       command=lambda s=spec, v=var: self._browse(s, v)).pack(side="left", padx=2)
        else:
            var = tk.StringVar(value=str(spec.default))
            w = ttk.Entry(row, textvariable=var, width=12)
            w.pack(side="left", fill="x", expand=True)
            w.bind("<Return>", lambda e: self._on_change())
            w.bind("<FocusOut>", lambda e: self._on_change())
        if spec.help:
            Tooltip(w, f"{spec.label}\n\n{spec.tooltip}", t)
        self.vars[spec.key] = var
        self._rows.append((spec, row))
        if spec.key == "bend_len_mm":
            # Matched-length calculator, on its own line under the bend length (it
            # shows and hides with it): the bend length at which the RF crosses the
            # bend in the bend optical delay, n_b.L_b/c = tau.
            row2 = ttk.Frame(parent, style="Panel.TFrame")
            row2.pack(fill="x", pady=2)
            ttk.Label(row2, text="  -> matched bend length", style="Muted.TLabel", width=24,
                      anchor="w").pack(side="left", padx=(4, 4))
            self.bend_match_lbl = ttk.Label(row2, text="", style="Muted.TLabel")
            self.bend_match_lbl.pack(side="left", fill="x", expand=True)
            ttk.Button(row2, text="use", width=4,
                       command=self._use_matched_bend).pack(side="left", padx=2)
            Tooltip(self.bend_match_lbl,
                    "Matched bend length = bend optical delay x c / bend microwave index. "
                    "At this length the RF reaches the next electrode together with the "
                    "light. Skew = RF transit minus optical delay, per bend: positive = "
                    "RF late. 'use' copies the matched length into Bend length; you stay "
                    "free to type any other value.", t)
            self._rows.append((spec, row2))
            # Walk-off compensated length: when n_m differs from n_g the sections
            # drift from the light, and the best bend makes up the drift between
            # section centres (physics.bend_walkoff_skew_ps). Needs the line fit,
            # so it appears after the first analysis.
            row3 = ttk.Frame(parent, style="Panel.TFrame")
            row3.pack(fill="x", pady=2)
            ttk.Label(row3, text="  -> walk-off compensated", style="Muted.TLabel", width=24,
                      anchor="w").pack(side="left", padx=(4, 4))
            self.bend_walk_lbl = ttk.Label(row3, text="", style="Muted.TLabel")
            self.bend_walk_lbl.pack(side="left", fill="x", expand=True)
            ttk.Button(row3, text="use", width=4,
                       command=self._use_walkoff_bend).pack(side="left", padx=2)
            Tooltip(self.bend_walk_lbl,
                    "Bend length that maximises the bandwidth when the line's microwave "
                    "index n_m differs from the optical group index n_g. Inside each "
                    "section the RF drifts from the light by (n_m - n_g) x L / c; the bend "
                    "then has to make up the drift between the centres of the sections "
                    "before and after it, so the best skew is -(n_m - n_g) x (mean of the "
                    "two section lengths) / c, with n_m at the current -3 dB frequency. "
                    "Close to the numerical optimum when the bend impedance is near the "
                    "line's; with a strongly mismatched bend, reflections shift the "
                    "optimum further (sweep the bend length to find it).", t)
            self._rows.append((spec, row3))

    def _update_bend_match(self, p=None):
        """Matched and walk-off compensated bend lengths next to Bend length.
        With a cross-section bend they need the bend line model (seconds for a
        new cross-section), so they are computed on a thread and posted back."""
        lbl = getattr(self, "bend_match_lbl", None)
        if lbl is None:
            return
        try:
            p = p or self._get_params()
        except Exception:
            return
        fit, f_ref = self._walkoff_ref()
        self._bend_match_seq = getattr(self, "_bend_match_seq", 0) + 1
        seq = self._bend_match_seq

        def work():
            from .physics import (bend_matched_length_mm, bend_skew_ps, bend_walkoff_length_mm,
                                  bend_walkoff_skew_ps)
            try:
                t1 = (f"{bend_matched_length_mm(p):.3f} mm   "
                      f"(now: skew {bend_skew_ps(p):+.2f} ps/bend)")
            except Exception:
                t1 = "matched: -"
            if fit is None:
                t2 = "(after the first analysis)"
            else:
                try:
                    t2 = (f"{bend_walkoff_length_mm(fit, p, f_ref):.3f} mm   "
                          f"(skew {bend_walkoff_skew_ps(fit, p, f_ref):+.2f} ps, "
                          f"n_m at {f_ref:.0f} GHz)")
                except Exception:
                    t2 = "-"

            def show():
                if seq != self._bend_match_seq:
                    return
                lbl.configure(text=t1)
                wl = getattr(self, "bend_walk_lbl", None)
                if wl is not None:
                    wl.configure(text=t2)
            self._ui(show)
        threading.Thread(target=work, daemon=True).start()

    def _walkoff_ref(self):
        """(fit, f_ref) for the walk-off length: the last analysis' -3 dB
        frequency, or 50 GHz before one has run."""
        fit = getattr(self, "fit", None)
        res = getattr(self, "result", None)
        f_ref = float(res.bw_GHz) if res is not None and np.isfinite(res.bw_GHz) else 50.0
        return fit, f_ref

    def _use_walkoff_bend(self):
        from .physics import bend_walkoff_length_mm
        fit, f_ref = self._walkoff_ref()
        if fit is None:
            self.log("Run an analysis first: the walk-off length needs the line's n_m.", "warn")
            return
        p = self._get_params()
        self.vars["bend_len_mm"].set(f"{bend_walkoff_length_mm(fit, p, f_ref):.4f}")
        self._on_change()

    def _use_matched_bend(self):
        from .physics import bend_matched_length_mm
        try:
            p = self._get_params()
            self.vars["bend_len_mm"].set(f"{bend_matched_length_mm(p):.4f}")
        except Exception as exc:
            self.log(f"Could not compute the matched bend length: {exc}", "warn")
            return
        self._on_change()

    def _browse(self, spec, var):
        if spec.kind == "dirpath":
            path = filedialog.askdirectory(title=spec.label)
        else:
            types = ([("CSV", "*.csv"), ("All files", "*.*")] if spec.key == "bend_loss_file"
                     else [("Touchstone 2-port", "*.s2p"), ("All files", "*.*")])
            path = filedialog.askopenfilename(title=spec.label, filetypes=types)
        if path:
            var.set(path)
            if spec.key == "bend_loss_file":
                from .physics import fit_bend_loss
                try:
                    a, b, rms = fit_bend_loss(path, float(self.vars["bend_loss_file_len_mm"].get()))
                    self.vars["bend_alpha_sqrt"].set(f"{a:.5g}")
                    self.vars["bend_alpha_lin"].set(f"{b:.5g}")
                    self.log(f"Bend loss fitted from {os.path.basename(path)}: alpha(f) = "
                             f"{a:.4f}.sqrt(f) + {b:.5f}.f dB/cm (rms residual {rms*1e3:.2f} mdB).", "ok")
                except Exception as exc:
                    self.log(f"Could not fit {path}: {exc}", "warn")
                self._on_change()
            if spec.key == "s2p_path":
                if not self.vars["out_dir"].get():
                    self.vars["out_dir"].set(os.path.dirname(path))
                self.fit = None
                self.action_analyse()

    # ---------------- sweep tab ----------------------------------------
    def _build_eye_tab(self):
        t = self.theme
        bar = ttk.Frame(self.tab_eye, style="Panel.TFrame")
        bar.pack(fill="x", padx=8, pady=8)
        ttk.Button(bar, text="Compute eye", style="Accent.TButton",
                   command=self.action_eye).pack(side="left", padx=3)
        self.eye_auto = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Recompute with every analysis",
                        variable=self.eye_auto).pack(side="left", padx=14)
        ttk.Button(bar, text="Save PNG",
                   command=self.action_save_eye_png).pack(side="left", padx=3)

        self.eye_note = ttk.Label(
            self.tab_eye, style="Muted.TLabel", justify="left", wraplength=980,
            text="The eye is driven by the same transfer function as the Response "
                 "tab, so the two always describe the same device. Of the arm "
                 "imbalances, only a group-index mismatch can move the -3 dB "
                 "point; loss, splitter and V_pi imbalance and bias error are "
                 "frequency-flat, so they close the eye without touching the "
                 "bandwidth. Set the drive swing near V_pi,eff -- over-driving "
                 "past the null is the usual reason an eye will not open.")
        self.eye_note.pack(fill="x", padx=12, pady=(0, 4))

        self.fig_eye = FigurePane(self.tab_eye, t)
        self.fig_eye.pack(fill="both", expand=True, padx=4, pady=4)

    def _build_sweep_tab(self):
        t = self.theme
        ctrl = ttk.Frame(self.tab_sweep, style="Panel.TFrame")
        ctrl.pack(fill="x", padx=8, pady=8)

        self.sweep_labels = [s.display for s in P.SWEEPABLE]
        self._sweep_by_label = {s.display: s for s in P.SWEEPABLE}

        r1 = ttk.Frame(ctrl, style="Panel.TFrame"); r1.pack(fill="x", pady=3)
        ttk.Label(r1, text="Sweep", style="Muted.TLabel").pack(side="left", padx=(0, 6))
        self.sw_param = tk.StringVar(value=P.BY_KEY["Rt_R"].display)
        cb = ttk.Combobox(r1, textvariable=self.sw_param, values=self.sweep_labels,
                          state="readonly", width=32)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._autofill_sweep())

        ttk.Label(r1, text="from", style="Muted.TLabel").pack(side="left", padx=(12, 4))
        self.sw_start = tk.StringVar(value="10")
        ttk.Entry(r1, textvariable=self.sw_start, width=9).pack(side="left")
        ttk.Label(r1, text="to", style="Muted.TLabel").pack(side="left", padx=4)
        self.sw_stop = tk.StringVar(value="100")
        ttk.Entry(r1, textvariable=self.sw_stop, width=9).pack(side="left")
        ttk.Label(r1, text="points", style="Muted.TLabel").pack(side="left", padx=(12, 4))
        self.sw_n = tk.StringVar(value="46")
        ttk.Entry(r1, textvariable=self.sw_n, width=6).pack(side="left")
        self.sw_log = tk.BooleanVar(value=False)
        ttk.Checkbutton(r1, text="log spacing", variable=self.sw_log).pack(side="left", padx=12)

        r2 = ttk.Frame(ctrl, style="Panel.TFrame"); r2.pack(fill="x", pady=3)
        self.sw_use_series = tk.BooleanVar(value=False)
        ttk.Checkbutton(r2, text="Second parameter (family of curves)",
                        variable=self.sw_use_series,
                        command=self._toggle_series).pack(side="left")
        self.sw_series = tk.StringVar(value=P.BY_KEY["L_target_mm"].display)
        self.cb_series = ttk.Combobox(r2, textvariable=self.sw_series,
                                      values=self.sweep_labels, state="disabled", width=28)
        self.cb_series.pack(side="left", padx=8)
        ttk.Label(r2, text="from", style="Muted.TLabel").pack(side="left", padx=(6, 4))
        self.sw_s_start = tk.StringVar(value="4")
        self.e_s_start = ttk.Entry(r2, textvariable=self.sw_s_start, width=8, state="disabled")
        self.e_s_start.pack(side="left")
        ttk.Label(r2, text="to", style="Muted.TLabel").pack(side="left", padx=4)
        self.sw_s_stop = tk.StringVar(value="12")
        self.e_s_stop = ttk.Entry(r2, textvariable=self.sw_s_stop, width=8, state="disabled")
        self.e_s_stop.pack(side="left")
        ttk.Label(r2, text="curves", style="Muted.TLabel").pack(side="left", padx=(10, 4))
        self.sw_s_n = tk.StringVar(value="5")
        self.e_s_n = ttk.Entry(r2, textvariable=self.sw_s_n, width=5, state="disabled")
        self.e_s_n.pack(side="left")

        r3 = ttk.Frame(ctrl, style="Panel.TFrame"); r3.pack(fill="x", pady=(8, 0))
        ttk.Label(r3, text="Plot", style="Muted.TLabel").pack(side="left", padx=(0, 6))
        self.metric_labels = [m.display for m in SW.METRICS]
        self._metric_by_label = {m.display: m for m in SW.METRICS}
        self.sw_metric = tk.StringVar(value=SW.METRIC_BY_KEY["bw_GHz"].display)
        mcb = ttk.Combobox(r3, textvariable=self.sw_metric, values=self.metric_labels,
                           state="readonly", width=34)
        mcb.pack(side="left")
        mcb.bind("<<ComboboxSelected>>", lambda e: self._redraw_sweep())

        ttk.Button(r3, text="Run sweep", style="Accent.TButton",
                   command=self.action_sweep).pack(side="left", padx=(16, 4))
        ttk.Button(r3, text="Stop", command=lambda: self._cancel.set()).pack(side="left", padx=2)
        ttk.Button(r3, text="Export CSV", command=self.action_export_sweep).pack(side="left", padx=(16, 2))
        ttk.Button(r3, text="Save PNG", command=self.action_save_sweep_png).pack(side="left", padx=2)

        self.fig_sweep = FigurePane(self.tab_sweep, t)
        self.fig_sweep.pack(fill="both", expand=True, padx=4, pady=4)
        self._autofill_sweep()

    def _toggle_series(self):
        state = "readonly" if self.sw_use_series.get() else "disabled"
        estate = "normal" if self.sw_use_series.get() else "disabled"
        self.cb_series.config(state=state)
        for e in (self.e_s_start, self.e_s_stop, self.e_s_n):
            e.config(state=estate)

    def _autofill_sweep(self):
        spec = self._sweep_by_label.get(self.sw_param.get())
        if spec and spec.sweep_default:
            a, b, n = spec.sweep_default
            self.sw_start.set(f"{a:g}")
            self.sw_stop.set(f"{b:g}")
            self.sw_n.set(str(int(n)))
            self.sw_log.set(bool(spec.log_sweep))

    # ---------------- INTERCONNECT tab ---------------------------------
    def _build_lumerical_tab(self):
        t = self.theme
        ctrl = ttk.Frame(self.tab_lum, style="Panel.TFrame")
        ctrl.pack(fill="x", padx=8, pady=8)
        ttk.Button(ctrl, text="Export tables only",
                   command=self.action_export_tables).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Build + run in INTERCONNECT", style="Accent.TButton",
                   command=self.action_build_interconnect).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Build eye in INTERCONNECT",
                   command=self.action_build_interconnect_eye).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Step 0: TL line vs TW",
                   command=self.action_tl_step0).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Step 0: run wired S5",
                   command=self.action_tl_step0_saved).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Step 1: diagnose TL build",
                   command=self.action_tl_diagnose).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Step 1: bends 0-4 check",
                   command=self.action_bend_ladder).pack(side="left", padx=3)
        ttk.Button(ctrl, text="Step 1: eye bends 0-4 check",
                   command=self.action_eye_ladder).pack(side="left", padx=3)
        self.lum_keep = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctrl, text="Leave INTERCONNECT open afterwards",
                        variable=self.lum_keep).pack(side="left", padx=14)
        ttk.Button(ctrl, text="Close INTERCONNECT session",
                   command=self.action_close_interconnect).pack(side="left", padx=3)

        info = tk.Text(self.tab_lum, height=9, bg=t["card"], fg=t["muted"],
                       insertbackground=t["fg"], relief="flat", wrap="word",
                       font=("Segoe UI", 9), padx=10, pady=8)
        info.pack(fill="x", padx=8)
        info.insert("1.0",
            "The Python model and INTERCONNECT solve the same device two different ways.\n\n"
            "Python evaluates the closed-form traveling-wave transfer function: milliseconds "
            "per point, which is what makes the Sweep tab usable.\n\n"
            "INTERCONNECT runs the real circuit solver on a schematic you and your colleagues "
            "can open, extend and reuse -- and it is the only one of the two that will take you "
            "to eye diagrams, PAM-4/BER, fibre propagation and nested IQ structures later.\n\n"
            "Exporting writes loss.txt, z0.txt, nm.txt and sim_params.json into the working "
            "folder; the build then wires the schematic from exactly the same numbers the "
            "Python model just used, so any disagreement is a real modelling difference and "
            "not a bookkeeping one.")
        info.config(state="disabled")

        self.fig_lum = FigurePane(self.tab_lum, t)
        self.fig_lum.pack(fill="both", expand=True, padx=4, pady=4)

    # ---------------- log tab ------------------------------------------
    def _build_log_tab(self):
        t = self.theme
        self.log_text = tk.Text(self.tab_log, bg=t["card"], fg=t["fg"], relief="flat",
                                insertbackground=t["fg"], wrap="word",
                                font=("Consolas", 9), padx=10, pady=8)
        sb = ttk.Scrollbar(self.tab_log, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log_text.pack(fill="both", expand=True)
        for tag, col in (("err", t["err"]), ("ok", t["ok"]), ("warn", t["warn"])):
            self.log_text.tag_config(tag, foreground=col)

    # ---------------- status bar ---------------------------------------
    def _build_status(self):
        t = self.theme
        bar = tk.Frame(self, bg=t["panel"])
        bar.pack(fill="x", side="bottom")
        self.status = tk.Label(bar, text="ready", bg=t["panel"], fg=t["muted"],
                               anchor="w", font=("Segoe UI", 8), padx=12, pady=5)
        self.status.pack(side="left", fill="x", expand=True)
        self.progress = ttk.Progressbar(bar, mode="determinate", length=260)
        self.progress.pack(side="right", padx=12, pady=5)

    # =================================================================
    # parameter I/O
    # =================================================================
    def _get_params(self) -> dict:
        raw = {}
        for k, v in self.vars.items():
            raw[k] = v.get()
        return P.normalise(raw)

    def _set_params(self, params: dict):
        for k, v in params.items():
            if k in self.vars:
                if isinstance(self.vars[k], tk.BooleanVar):
                    self.vars[k].set(bool(v))
                else:
                    self.vars[k].set(str(v))
        try:
            self._last_nb = int(float(self.vars["n_bends"].get() or 0))
        except (KeyError, ValueError):
            pass
        self._refresh_visibility()

    # =================================================================
    # background worker plumbing
    # =================================================================
    def log(self, msg, tag=None):
        self._q.put(("log", (str(msg), tag)))

    def _write_log(self, msg, tag=None):
        try:
            self.log_text.insert("end", msg + "\n", tag or ())
            self.log_text.see("end")
        except tk.TclError:
            pass

    def _dispatch(self, kind, payload):
        if kind == "log":
            msg, tag = payload
            self._write_log(msg, tag)
        elif kind == "status":
            self.status.config(text=payload)
        elif kind == "progress":
            done, total = payload
            self.progress["maximum"] = max(total, 1)
            self.progress["value"] = done
        elif kind == "call":
            payload()
        elif kind == "banner":
            self.show_banner(payload)

    def _pump(self):
        """
        Drain the worker queue.

        Every step is defended, and the next tick is scheduled in a finally
        block, because a single exception escaping here used to kill the
        rescheduling chain for good: after that no log line, status update,
        figure or error ever reached the window again and the application
        looked frozen while its widgets were still technically alive.
        """
        if self._closing:
            return
        try:
            while True:
                try:
                    kind, payload = self._q.get_nowait()
                except queue.Empty:
                    break
                try:
                    self._dispatch(kind, payload)
                except Exception:
                    self._write_log("UI update failed (the interface stays "
                                    "usable):\n" + traceback.format_exc(), "err")
        except Exception:
            try:
                self._write_log("pump error:\n" + traceback.format_exc(), "err")
            except Exception:
                pass
        finally:
            if not self._closing:
                try:
                    self.after(80, self._pump)
                except tk.TclError:
                    pass

    def _set_status(self, msg):
        self._q.put(("status", msg))

    def _ui(self, fn):
        self._q.put(("call", fn))

    def _run_async(self, work: Callable, name: str):
        if self._busy:
            self.log("busy -- wait for the current job to finish", "warn")
            return
        self._busy = True
        self._cancel.clear()
        self.hide_banner()
        self._set_status(f"{name}...")

        def runner():
            try:
                work()
                self._set_status(f"{name}: done")
            except Exception as exc:
                self.log(f"[{name}] {type(exc).__name__}: {exc}", "err")
                self.log(traceback.format_exc(), "err")
                self._set_status(f"{name}: failed -- see the Log tab")
                self._q.put(("banner", f"{name} failed -- {type(exc).__name__}: {exc}"))
            finally:
                self._busy = False
                self._q.put(("progress", (0, 1)))

        threading.Thread(target=runner, daemon=True).start()

    # =================================================================
    # actions
    # =================================================================
    def _sync_bend_lengths(self):
        """Switching bends on splits the straight length L equally over the
        electrodes (only fields still at 0 are filled); switching them off puts
        the summed electrode length back into L. The device keeps its length
        either way, and L never silently coexists with explicit electrodes."""
        try:
            nb = int(float(self.vars["n_bends"].get() or 0))
        except ValueError:
            return
        prev = getattr(self, "_last_nb", 0)
        self._last_nb = nb
        if nb == prev:
            return
        keys = [f"tw_len_{k}_mm" for k in range(1, 6) if f"tw_len_{k}_mm" in self.vars]
        vals = {}
        for k in keys:
            try:
                vals[k] = float(self.vars[k].get() or 0)
            except ValueError:
                vals[k] = 0.0
        if nb > 0:
            active = keys[:nb + 1]
            set_ = [vals[k] for k in active if vals[k] > 0]
            if set_:
                fill = sum(set_) / len(set_)
            else:
                fill = float(self.vars["L_target_mm"].get() or 0) / (nb + 1)
            for k in active:
                if vals[k] <= 0:
                    self.vars[k].set(f"{fill:.4g}")
            total = sum(float(self.vars[k].get()) for k in active)
            self.log(f"Bends on: {nb + 1} electrodes, total modulating length "
                     f"{total:.3f} mm (edit the electrode lengths; L is no longer used).")
        elif prev > 0:
            total = sum(vals[k] for k in keys[:prev + 1])
            if total > 0:
                self.vars["L_target_mm"].set(f"{total:.4g}")
                self.log(f"Bends off: L set to the summed electrode length, {total:.3f} mm.")

    def _on_change(self):
        self._sync_bend_lengths()
        self._refresh_visibility()
        self._update_bend_match()
        if self.auto_var.get() and self.fit is not None and not self._busy:
            self.action_analyse()

    def action_analyse(self):
        p = self._get_params()
        if not p["s2p_path"] or not os.path.isfile(str(p["s2p_path"])):
            self._set_status("pick a Touchstone (.s2p) file first")
            return

        def work():
            fit = SW.get_fit(p)
            self.fit = fit
            self.log(f"Fitted {fit.source_file}: data {fit.f_min_sim_GHz:.2f}-"
                     f"{fit.f_max_sim_GHz:.2f} GHz, L_meas = {fit.L_meas_m*1e3:.2f} mm")
            res = device_response(fit, p)
            lm = link_metrics(p)
            self.result = res
            if res.bw_clipped:
                self.log(f"EO S21 never reaches {p['bw_level_dB']:.0f} dB below "
                         f"{p['f_max_GHz']:.0f} GHz -- reported bandwidth is a lower bound.",
                         "warn")
            else:
                self.log(f"EO bandwidth = {res.bw_GHz:.2f} GHz "
                         f"({p['bw_level_dB']:.0f} dB), V_pi,eff = {lm.vpi_eff_V:.2f} V, "
                         f"chirp = {lm.chirp_alpha:.3f}", "ok")
            if int(p.get("n_bends", 0)) > 0:
                from .physics import bend_efficiency_dB, electrode_layout
                lay = electrode_layout(p)
                secs = " + ".join(f"{x['L_rf']*1e3:.2f}" for x in lay if x["kind"] == "mod")
                from .physics import (bend_line, bend_matched_length_mm, bend_skew_ps,
                                      bend_summary, bend_walkoff_length_mm,
                                      bend_walkoff_skew_ps)
                a10, a100 = bend_line(p, np.array([10.0, 100.0]))["bend_alpha_dB_cm"]
                Lb_cm = float(p['bend_len_mm']) / 10
                self.log(f"  {int(p['n_bends'])} bend(s): electrodes {secs} mm "
                         f"(total {sum(x['L_rf'] for x in lay if x['kind'] == 'mod')*1e3:.2f} mm); "
                         f"bend {float(p['bend_len_mm']):.3f} mm, {bend_summary(p)}; optical delay "
                         f"{float(p['bend_opt_delay_ps']):.2f} ps (matched length "
                         f"{bend_matched_length_mm(p):.3f} mm, skew {bend_skew_ps(p):+.2f} ps "
                         f"per bend, RF minus light; walk-off compensated length "
                         f"{bend_walkoff_length_mm(fit, p, res.bw_GHz):.3f} mm, skew "
                         f"{bend_walkoff_skew_ps(fit, p, res.bw_GHz):+.2f} ps); loss "
                         f"{a10 * Lb_cm:.3f} / {a100 * Lb_cm:.3f} dB per bend at 10 / 100 GHz. "
                         f"Low-frequency modulation vs the same electrodes without bends: "
                         f"{bend_efficiency_dB(fit, p):+.2f} dB.")
            if abs(res.bw_GHz - res.bw_electrode_GHz) > 0.005:
                self.log(f"  Group-index imbalance moves it from {res.bw_electrode_GHz:.2f} "
                         f"GHz (both arms at n_g) to {res.bw_GHz:.2f} GHz "
                         f"({res.bw_GHz - res.bw_electrode_GHz:+.2f} GHz).")
            for w in extraction_warnings(fit, res):
                self.log("NOTE: " + w, "warn")

            spread = bandwidth_spread(fit, p)
            sub = "GHz"
            if spread:
                self.log(f"Bandwidth across every defensible fit of the same data: "
                         f"{spread['min']:.0f} - {spread['max']:.0f} GHz "
                         f"(median {spread['median']:.0f}).")
                for lbl, v in spread["rows"]:
                    self.log(f"    {lbl:46s} {v:7.2f} GHz")
                if spread["max"] - spread["min"] > 0.1 * max(spread["median"], 1e-9):
                    self.log("    The spread is the honest uncertainty: outside the measured "
                             "band the number is set by the fitting form, not by the data.",
                             "warn")
                    sub = f"GHz   (fit spread {spread['min']:.0f}-{spread['max']:.0f})"
            self._ui(lambda: self.kpi.set_unit("bw", sub))

            fig_theme = self.theme["fig"]
            f_eo = eo_figure(fit, res, p, fig_theme, lumerical=self.lumerical_overlay)
            f_dg = diagnostic_figure(fit, p, fig_theme)
            self._ui(lambda: (self.kpi.update_values(res, lm, res.bw_clipped),
                              self.fig_response.show(f_eo),
                              self.fig_diag.show(f_dg),
                              self._update_bend_match(p)))
            if bool(self.eye_auto.get()):
                self._ui(self.action_eye)

        self._run_async(work, "analyse")

    def action_eye(self):
        p = self._get_params()
        if self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .eye import simulate_eye
            from .physics import link_response
            res = self.result if self.result is not None else device_response(self.fit, p)
            lk = link_response(self.fit, p, res)
            ey = simulate_eye(self.fit, p)
            self.eye_result = ey
            fmt = "PAM4" if ey.levels == 4 else "NRZ"
            self.log(f"Eye: {ey.bitrate_Gbps:.0f} Gb/s {fmt} "
                     f"({ey.symbol_rate_GBd:.0f} GBd), PRBS-{int(p['prbs_order'])}, "
                     f"driver {ey.drive_bw_GHz:.0f} GHz, receiver {ey.rx_bw_GHz:.0f} GHz"
                     + (f", {ey.fibre_km:.1f} km SSMF" if ey.fibre_km else ""))
            self.log(f"  ER {ey.er_dB:.2f} dB | OMA {ey.oma_A*1e3:.3f} mA | "
                     f"eye height {ey.eye_height_A*1e3:.3f} mA | Q {ey.q_factor:.2f} | "
                     f"crossing {ey.crossing_pct:.1f} % | jitter {ey.jitter_rms_ps:.3f} ps",
                     "ok")
            if abs(lk.bw_GHz - lk.bw_electrode_GHz) > 0.01:
                self.log(f"  Link bandwidth {lk.bw_GHz:.2f} GHz vs bare electrode "
                         f"{lk.bw_electrode_GHz:.2f} GHz -- the difference is the "
                         f"group-index imbalance between the arms, which is the only "
                         f"imbalance that can reshape the response.", "warn")
            for n in ey.notes:
                self.log("  NOTE: " + n, "warn")
            fig = eye_figure(self.fit, p, ey, lk, self.theme["fig"])
            self._ui(lambda: (self.fig_eye.show(fig), self.nb.select(self.tab_eye)))

        self._run_async(work, "eye")

    def action_save_eye_png(self):
        if getattr(self, "eye_result", None) is None:
            self.log("Compute an eye first.", "warn")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG", "*.png")])
        if not path:
            return
        fig = self.fig_eye.figure
        if fig is not None:
            fig.savefig(path, dpi=160, facecolor=fig.get_facecolor())
            self.log(f"Eye saved: {path}", "ok")

    def action_sweep(self):
        p = self._get_params()
        if not p["s2p_path"] or not os.path.isfile(str(p["s2p_path"])):
            self._set_status("pick a Touchstone (.s2p) file first")
            return
        spec = self._sweep_by_label.get(self.sw_param.get())
        if spec is None:
            return
        try:
            values = SW.make_values(float(self.sw_start.get()), float(self.sw_stop.get()),
                                    int(float(self.sw_n.get())), self.sw_log.get())
        except ValueError as exc:
            messagebox.showerror("Sweep range", str(exc))
            return

        series_key = series_values = None
        if self.sw_use_series.get():
            sspec = self._sweep_by_label.get(self.sw_series.get())
            if sspec is not None and sspec.key != spec.key:
                series_key = sspec.key
                series_values = SW.make_values(float(self.sw_s_start.get()),
                                               float(self.sw_s_stop.get()),
                                               int(float(self.sw_s_n.get())))
            elif sspec is not None:
                self.log("The second parameter must differ from the swept one; ignoring it.",
                         "warn")

        def work():
            n_total = len(values) * (len(series_values) if series_values is not None else 1)
            self.log(f"Sweeping {spec.label}: {len(values)} points"
                     + (f" x {len(series_values)} curves of {P.BY_KEY[series_key].label}"
                        if series_key else "")
                     + f"  ({n_total} evaluations)")

            def prog(done, total, msg):
                self._q.put(("progress", (done, total)))
                if "failed" in msg or "cancel" in msg:
                    self.log(f"  {msg}", "warn")

            r = SW.run_sweep(p, spec.key, values, series_key, series_values,
                             progress=prog, cancel=self._cancel.is_set)
            self.sweep_result = r
            y = r.metrics["bw_GHz"]
            finite = y[np.isfinite(y)]
            if finite.size:
                self.log(f"  EO bandwidth over the sweep: {finite.min():.2f} - "
                         f"{finite.max():.2f} GHz", "ok")
            if r.clipped.any():
                self.log(f"  {int(r.clipped.sum())} point(s) never crossed the criterion "
                         f"inside {p['f_max_GHz']:.0f} GHz -- shown as open triangles; "
                         f"raise 'Sweep ceiling' to resolve them.", "warn")
            self._ui(self._redraw_sweep)

        self._run_async(work, "sweep")

    def _redraw_sweep(self):
        if self.sweep_result is None:
            return
        mspec = self._metric_by_label.get(self.sw_metric.get())
        key = mspec.key if mspec else "bw_GHz"
        fig = SW.sweep_figure(self.sweep_result, key, self.theme["fig"])
        self.fig_sweep.show(fig)
        self.nb.select(self.tab_sweep)

    def action_export_sweep(self):
        if self.sweep_result is None:
            messagebox.showinfo("Export", "Run a sweep first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")],
                                            initialfile="mzm_sweep.csv")
        if path:
            self.sweep_result.to_csv(path)
            self.log(f"Sweep written to {path}", "ok")

    def action_save_sweep_png(self):
        if self.fig_sweep.figure is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".png",
                                            filetypes=[("PNG", "*.png")],
                                            initialfile="mzm_sweep.png")
        if path:
            self.fig_sweep.figure.savefig(path, dpi=200,
                                          facecolor=self.fig_sweep.figure.get_facecolor())
            self.log(f"Figure written to {path}", "ok")

    def _resolve_out_dir(self, p) -> str:
        out = str(p["out_dir"]).strip() or os.path.dirname(str(p["s2p_path"]))
        os.makedirs(out, exist_ok=True)
        return out

    def action_export_touchstone(self):
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return
        stem = os.path.splitext(os.path.basename(str(p["s2p_path"])))[0]
        ext = touchstone_ext(p["ts_content"])
        path = filedialog.asksaveasfilename(
            defaultextension=ext, initialdir=self._resolve_out_dir(p),
            initialfile=f"{stem}_L{float(p['L_target_mm']):g}mm_Rt{float(p['Rt_R']):g}{ext}",
            filetypes=[("Touchstone", "*" + ext), ("All files", "*.*")])
        if not path:
            return

        def work():
            info = export_touchstone(self.fit, self.result, p, path)
            self.log(f"Touchstone written to {path}", "ok")
            self.log(f"  {info['points']} points, {info['format']} format, {info['content']}"
                     + (f", EO magnitude {'normalised' if info['normalised'] else 'raw'}."
                        if info["eo"] else "."))
            if (float(p["Rt_R"]) != float(p["z0_sys_ohm"]) or float(p["Rt_L_pH"])
                    or float(p["Rt_C_fF"])):
                self.log("  Port 2 is referenced to the termination Z_T, not "
                         f"{float(p['z0_sys_ohm']):g} ohm (recorded in the header); a "
                         "Touchstone 1.0 reader assumes the '# ... R' value for all ports.",
                         "warn")
        self._run_async(work, "Touchstone export")

    def action_export_tables(self):
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            out = self._resolve_out_dir(p)
            paths = export_lumerical_tables(self.fit, p, self.result, out)
            self.log(f"Tables written to {out} "
                     f"(up to {paths['table_f_max_GHz']:.1f} GHz, {paths['n_points']} pts"
                     + (f"; data ends at {paths['f_measured_max_GHz']:.1f} GHz, "
                        f"above that the tables are the fitted model"
                        if paths["extrapolated"] else "")
                     + ")", "ok")
        self._run_async(work, "export")

    def action_build_interconnect_eye(self):
        self.action_build_interconnect(mode="eye")

    def action_tl_step0(self):
        """Step 0 of the scripted TL line element: the same straight electrode as
        the Ansys TW block and as the new element, side by side, compared in
        numbers. Uses the current length, n_g, Zs and Rt (bends are ignored)."""
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .scripted_test import run_step0
            out = os.path.join(self._resolve_out_dir(p), "tl_step0")
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            try:
                rep, b = run_step0(self.fit, p, out_dir=out, log=lambda m: self.log(m),
                                   keep_open=self.lum_keep.get())
            except Exception as exc:
                msg = f"{type(exc).__name__}: {exc}"
                self._ui(lambda: (self.nb.select(self.tab_log),
                                  messagebox.showerror("Step 0 failed", msg[:1500])))
                raise
            self.ic_builder = b
            self.log(f"Step 0 report written to {os.path.join(out, 'step0_report.txt')}", "ok")
            self._ui(lambda: self.nb.select(self.tab_log))
        self._run_async(work, "Step 0")

    def action_tl_step0_saved(self):
        """Run the Compound stages of Step 0 from their saved projects, once the
        wire the report names has been drawn by hand and the project saved.
        Keep the parameters of the Step 0 run: the model rows use them."""
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .scripted_test import run_saved_stages
            out = os.path.join(self._resolve_out_dir(p), "tl_step0")
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            run_saved_stages(self.fit, p, out, log=lambda m: self.log(m))
            self.log(f"Step 0 report written to {os.path.join(out, 'step0_report.txt')}", "ok")
            self._ui(lambda: self.nb.select(self.tab_log))
        self._run_async(work, "Step 0 (saved S5)")

    def action_bend_ladder(self):
        """The current device with 0..4 bends (TL line build), each run in
        INTERCONNECT and compared with the Python response (bends_check.txt/png)."""
        p = self._get_params()
        if self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .interconnect import run_bend_ladder
            out = os.path.join(self._resolve_out_dir(p), "bends_check")
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            run_bend_ladder(self.fit, p, out, log=lambda m: self.log(m))
            self.log(f"Bend check written to {os.path.join(out, 'bends_check.txt')} and "
                     f"bends_check.png", "ok")
            self._ui(lambda: self.nb.select(self.tab_log))
        self._run_async(work, "Step 1 bend check")

    def action_eye_ladder(self):
        """The current device with 0..4 bends, eye build (TL line): the
        INTERCONNECT photocurrent is recorded and folded by the same code as
        the Python eye (eye_check/eye_check.txt, .csv, eye_traces_<n>.npz)."""
        p = self._get_params()
        if self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .interconnect import run_eye_ladder
            out = os.path.join(self._resolve_out_dir(p), "eye_check")
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            run_eye_ladder(self.fit, p, out, log=lambda m: self.log(m))
            self.log(f"Eye check written to {os.path.join(out, 'eye_check.txt')}", "ok")
            self._ui(lambda: self.nb.select(self.tab_log))
        self._run_async(work, "Step 1 eye check")

    def action_tl_diagnose(self):
        """Three ENA runs of the current device -- TL line with the far end read,
        TL line without it, TW block -- each with the voltage driving the first
        modulator also on the analyser; every dataset dumped and compared with
        the Python model (tl_diag/tl_diagnosis.txt)."""
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .interconnect import run_tl_diagnosis
            out = os.path.join(self._resolve_out_dir(p), "tl_diag")
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            run_tl_diagnosis(self.fit, p, self.result, out, log=lambda m: self.log(m))
            self.log(f"Diagnosis written to {os.path.join(out, 'tl_diagnosis.txt')}", "ok")
            self._ui(lambda: self.nb.select(self.tab_log))
        self._run_async(work, "Step 1 diagnosis")

    def action_build_interconnect(self, mode: str = "ena"):
        p = self._get_params()
        if self.result is None or self.fit is None:
            self.log("Run 'Extract + analyse' first.", "warn")
            return

        def work():
            from .interconnect import InterconnectBuilder
            out = self._resolve_out_dir(p)
            files = export_lumerical_tables(self.fit, p, self.result, out)
            self.log(f"Tables exported to {out}")
            # Close a previous session before opening another, otherwise each
            # build leaks an INTERCONNECT process.
            if self.ic_builder is not None:
                try:
                    self.ic_builder.close()
                except Exception:
                    pass
                self.ic_builder = None
            b = InterconnectBuilder(str(p["lumapi_path"]), hide=bool(p["ic_hide"]),
                                    log=lambda m: self.log(m))
            self.ic_builder = b            # keeps the process alive
            try:
                topo = b.build(p, files, mode=mode)
            except Exception as exc:
                from .interconnect import PortNameError
                if isinstance(exc, PortNameError):
                    self.log(str(exc), "warn")
                    self.log("Asking this build what its ports are actually "
                             "called -- paste the lines below and the candidate "
                             "list can be corrected in one step:", "warn")
                    try:
                        b.report_ports('CWL_1', 'SPLT_1', 'SPLT_2', 'PHS_1',
                                       *getattr(b, 'tw_names', ['TW_1']),
                                       'PIN_1', 'OM_1',
                                       *(('PRBS_1', 'NRZ_1', 'EYE_1')
                                         if mode == "eye" else ('ENA_1',)))
                    except Exception as exc2:
                        self.log(f"  port report failed too: {exc2}", "warn")
                # A failed build must never look like a button that does nothing.
                msg = f"{type(exc).__name__}: {exc}"
                self._ui(lambda: (self.nb.select(self.tab_log),
                                  messagebox.showerror("INTERCONNECT build failed",
                                                       msg[:1500])))
                raise
            self.log(f"Schematic built ({topo}, {mode} mode).")
            name = "TWMZM_eye.icp" if mode == "eye" else "TWMZM_EO_response.icp"
            from .interconnect import ManualWiringNeeded
            try:
                b.run(os.path.join(out, name))
            except ManualWiringNeeded as exc:
                msg = str(exc)
                self.log(msg, "warn")
                self._ui(lambda: (self.nb.select(self.tab_log),
                                  messagebox.showwarning("One wire to draw by hand",
                                                         msg[:1500])))
                return
            if mode == "eye":
                m = b.eye_metrics()
                if m:
                    self.log("INTERCONNECT eye: " + "  ".join(
                        f"{k} {v:.4g}" for k, v in m.items()), "ok")
                if b.far_end == "EYE_2":
                    m2 = b.eye_metrics('EYE_2')
                    self.log("Voltage across the termination (EYE_2): " + ("  ".join(
                        f"{k} {v:.4g}" for k, v in m2.items()) if m2 else
                        "no scalar metrics exposed; look at EYE_2 in INTERCONNECT."))
                else:
                    self.log("The eye was built and run, but this INTERCONNECT "
                             "build exposed no scalar eye metrics to read back. "
                             "Open the saved .icp and look at EYE_1 directly.",
                             "warn")
                self.log("The Python eye on the Eye diagram tab and this one are "
                         "driven from the same fitted line, the same V_pi and the "
                         "same imbalances, so a real difference between them is a "
                         "modelling difference and not a bookkeeping one.")
                if self.lum_keep.get():
                    self.log("  INTERCONNECT is left open.")
                else:
                    b.close()
                    self.ic_builder = None
                return
            # Same reference window the closed-form curve used -- without this
            # the two are normalised differently and the bandwidths disagree
            # even though the underlying physics is identical.
            f_GHz, s_dB, bw = b.ena_trace(p, norm_window=self.result.norm_window_GHz)
            self.lumerical_overlay = (f_GHz, s_dB, bw)
            py = self.result.bw_GHz
            topo = getattr(b, "topology", "")
            if "lumped" in str(topo) and abs(py - self.result.bw_electrode_GHz) > 0.005:
                py = self.result.bw_electrode_GHz
                self.log("  This schematic is the lumped fallback and cannot carry "
                         "the group-index imbalance, so it is compared with the "
                         "bare-electrode bandwidth.", "warn")
            self.log(f"Python  {py:.2f} GHz  |  INTERCONNECT  {bw:.2f} GHz  |  "
                     f"difference {abs(py-bw):.2f} GHz "
                     f"({abs(py-bw)/max(py,1e-9)*100:.1f} %)",
                     "ok" if abs(py - bw) < 0.05 * max(py, 1e-9) else "warn")
            far = self._far_end_overlay(b, files, p)
            fig = eo_figure(self.fit, self.result, p, self.theme["fig"],
                            lumerical=self.lumerical_overlay, far_end=far)
            fig2 = eo_figure(self.fit, self.result, p, self.theme["fig"],
                             lumerical=self.lumerical_overlay)
            self._ui(lambda: (self.fig_lum.show(fig), self.fig_response.show(fig2),
                              self.nb.select(self.tab_lum)))
            if self.lum_keep.get():
                self.log("  INTERCONNECT is left open. Use 'Close INTERCONNECT "
                         "session' when you are done with it, or it closes with "
                         "this window.")
            else:
                b.close()
                self.ic_builder = None
        self._run_async(work, "INTERCONNECT")

    def _far_end_overlay(self, b, files, p):
        """(f, V/EMF Python, f, V/EMF INTERCONNECT) for the TL line build, with
        the low-frequency ratio logged as a check of the analyser's scale."""
        if not files.get("tl"):
            return None
        from .scripted_line import far_end_model
        f_p, v_p = far_end_model(files["tl"], float(p["f_max_GHz"]))
        f_i = v_i = None
        try:
            tr = b.far_end_trace()
        except Exception as exc:
            tr = None
            self.log(f"  far-end voltage could not be read from ENA_1 input 2: {exc}", "warn")
        if tr is not None:
            f_i, v_i = tr
            band = (f_p >= 0.5) & (f_p <= 3.0)
            ratio = float(np.median(np.abs(np.interp(f_p[band], f_i, np.abs(v_i)))
                                    / np.abs(v_p[band])))
            self.log(f"Voltage across the termination: INTERCONNECT / Python = {ratio:.3f} "
                     f"at 0.5-3 GHz", "ok" if abs(ratio - 1) < 0.02 else "warn")
        return f_p, v_p, f_i, v_i

    def action_close_interconnect(self):
        if self.ic_builder is None:
            self.log("No INTERCONNECT session is open.", "warn")
            return
        try:
            self.ic_builder.close()
            self.log("INTERCONNECT session closed.", "ok")
        except Exception as exc:
            self.log(f"Could not close the session cleanly: {exc}", "warn")
        finally:
            self.ic_builder = None

    # ---------------- session save/load ---------------------------------
    def action_open_bend(self):
        """The bend line's own window: cross-section, figures of merit at 60 GHz,
        inverse design and FEM verification (gui_bend.py)."""
        win = getattr(self, "bend_window", None)
        if win is not None:
            try:
                win.deiconify()
                win.lift()
                win.focus_set()
                return
            except tk.TclError:
                self.bend_window = None
        from .gui_bend import BendWindow
        self.bend_window = BendWindow(self)

    def action_save_session(self):
        import json
        path = filedialog.asksaveasfilename(defaultextension=".json",
                                            filetypes=[("JSON", "*.json")],
                                            initialfile="mzm_session.json")
        if not path:
            return
        with open(path, "w") as fh:
            json.dump({k: v.get() for k, v in self.vars.items()}, fh, indent=2)
        self.log(f"Session saved to {path}", "ok")

    def action_load_session(self):
        import json
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path) as fh:
            self._set_params(json.load(fh))
        self.fit = None
        self.log(f"Session loaded from {path}", "ok")
        self.action_analyse()

    def action_toggle_theme(self):
        # Tearing the root down from inside a callback while the pump's own
        # after() is still pending leaves Tk trying to run a command that no
        # longer exists ("invalid command name ..._pump"). Stop the chain and
        # hand the Lumerical session over before destroying anything.
        params = {k: v.get() for k, v in self.vars.items()}
        new_theme = "light" if self.theme_name == "dark" else "dark"
        builder = self.ic_builder
        self.ic_builder = None
        self._closing = True
        self.after(1, lambda: self._restart(new_theme, params, builder))

    def _restart(self, theme_name, params, builder):
        try:
            self.destroy()
        except tk.TclError:
            pass
        app = MZMStudio(theme_name=theme_name, initial=params)
        app.ic_builder = builder
        app.mainloop()


def launch(initial: Optional[dict] = None, theme: str = "dark"):
    app = MZMStudio(theme_name=theme, initial=initial)
    app.mainloop()
