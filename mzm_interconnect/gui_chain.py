"""
The RF chain window: build a cascade from any blocks (touchstones, bond wires, analytic elements, the MZM model
from an s2p) and plot its EO / electrical response for a chosen excitation. Engine: chain.py.

  * Chain: ordered block list; each block can be switched off, so one block, two, or all can be cascaded.
    Pairs (4 ports: in P, in N, out P, out N) connect in series; an EO end (MZM) can only be last.
  * Touchstone blocks: port map in file numbering; 'Auto-detect' finds inputs/outputs of an active block from
    the gain direction (a passive block only reveals its through pairs). Several files = variants (swept).
  * Excitation: differential, single-ended (P, N terminated) or common mode. It is applied to the cascade at
    its input; no block changes with it.
  * Grid: intersection of the touchstone ranges; with only physical blocks (MZM model, bond wires, analytic)
    up to the requested f_max. Beyond the line-fit range the MZM model is extrapolated by its physical forms
    (shaded on the plot).
  * Bandwidth: MZM Studio book-keeping (plateau over one ripple period, or one point), with the other
    normalisation shown as a sensitivity check.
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
from tkinter import filedialog, messagebox, ttk

import numpy as np
from matplotlib.figure import Figure

from . import chain as C

EXCITATIONS = ("differential", "single-ended (P)", "common")
PLOTS = ("EO / transmission, normalised", "EO / transmission, raw", "Input reflection", "Mode conversion",
         "Group delay")
COLORS = ["#4f9cf9", "#eb6834", "#1baa7d", "#d94f8a", "#9b6cd9", "#d9b23f", "#4fc2d9", "#8a93a5"]


def _db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-300))


class ChainWindow(tk.Toplevel):

    def __init__(self, app):                       # noqa: C901 (layout code)
        super().__init__(app)
        from .gui import Collapsible, FigurePane, ScrollFrame, Tooltip
        self._Tooltip = Tooltip
        self.app = app
        t = self.theme = app.theme
        self.title("RF chain  --  cascade any blocks, plot the EO response")
        self.geometry("1500x920")
        self.minsize(1100, 700)
        self.configure(bg=t["bg"])
        self._q = queue.Queue()
        self._closing = False
        self._busy = None
        self.blocks: list = []
        self.results: list = []          # list of ChainResult of the last compute
        self.frozen: list = []           # list of (tag, ChainResult)
        self.vars = {k: tk.StringVar(value=v) for k, v in dict(
            Rs="50", RL="50", f_max="200", step="10", excitation="differential", norm="plateau",
            f_norm="1", level="-3", plot=PLOTS[0]).items()}
        self.mask_on = tk.BooleanVar(value=True)

        pane = ttk.Panedwindow(self, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=10, pady=8)
        left = ttk.Frame(pane, style="Panel.TFrame", width=500)
        pane.add(left, weight=0)
        right = ttk.Frame(pane, style="Bg.TFrame")
        pane.add(right, weight=1)
        sf = ScrollFrame(left, t)
        sf.canvas.configure(width=480)
        sf.pack(fill="both", expand=True)
        st_ = ttk.Style(self)
        st_.configure("Chain.Treeview", background=t["card"], fieldbackground=t["card"], foreground=t["fg"],
                      rowheight=20)
        st_.map("Chain.Treeview", background=[("selected", t["accent"])], foreground=[("selected", "#ffffff")])
        body = sf.inner
        self._wrapped = []
        left.bind("<Configure>", self._rewrap, add="+")

        def muted(parent, text):
            lab = ttk.Label(parent, text=text, style="Muted.TLabel", wraplength=440, justify="left")
            lab.pack(fill="x", padx=4, pady=(2, 4))
            self._wrapped.append(lab)
            return lab

        # ---- chain -------------------------------------------------------------
        box = Collapsible(body, "Chain (source -> modulator)", t)
        box.pack(fill="x", padx=4)
        muted(box.body, "Blocks in series from the source. Pairs: in P, in N -> out P, out N. An EO end (MZM) "
                        "is last. Untick a block (On/Off) to leave it out of the cascade.")
        tf = ttk.Frame(box.body, style="Panel.TFrame")
        tf.pack(fill="x", padx=4)
        self.tree = ttk.Treeview(tf, columns=("on", "name", "type", "info"), show="headings", height=8,
                                 selectmode="browse", style="Chain.Treeview")
        for c, w, txt in (("on", 36, "On"), ("name", 120, "Name"), ("type", 120, "Type"), ("info", 200, "Files / values")):
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w, stretch=(c == "info"), anchor="w")
        self.tree.pack(fill="x")
        self.tree.bind("<Double-1>", lambda e: self.action_edit())
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=(4, 0))
        mb = ttk.Menubutton(row, text="Add block")
        menu = tk.Menu(mb, tearoff=False)
        for kind in ("touchstone_pair", "bondwire", "series_r", "shunt_c", "ideal_line", "mzm_model", "touchstone_eo"):
            menu.add_command(label=C.KIND_LABEL[kind], command=lambda k=kind: self.action_add(k))
        mb["menu"] = menu
        mb.pack(side="left", padx=(4, 2))
        for txt, cmd in (("Edit", self.action_edit), ("On/Off", self.action_toggle), ("Up", lambda: self.action_move(-1)),
                         ("Down", lambda: self.action_move(1)), ("Remove", self.action_remove)):
            ttk.Button(row, text=txt, command=cmd).pack(side="left", padx=2)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=(4, 2))
        ttk.Button(row, text="Save chain", command=self.action_save).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Load chain", command=self.action_load).pack(side="left", padx=2)

        # ---- ends and grid -----------------------------------------------------
        box = Collapsible(body, "Ends and frequency grid", t)
        box.pack(fill="x", padx=4)
        self._entry_row(box.body, self.vars["Rs"], "Source R per line (ohm)",
                        "Reference / source impedance of each input port (P and N). 50 ohm per line = 100 ohm differential.")
        self._entry_row(box.body, self.vars["RL"], "Load R per line (ohm)",
                        "Load of each output port when the chain does not end with an EO block.")
        self._entry_row(box.body, self.vars["f_max"], "f max (GHz)",
                        "Upper limit. Touchstone blocks limit the grid to their common range; only physical blocks "
                        "(MZM model, bond wires, analytic) can go beyond.")
        self._entry_row(box.body, self.vars["step"], "Step (MHz)", "Common grid step.")

        # ---- excitation and analysis --------------------------------------------
        box = Collapsible(body, "Excitation and analysis", t)
        box.pack(fill="x", padx=4)
        for key, label, values, tip in (
                ("excitation", "Excitation", EXCITATIONS,
                 "Applied at the chain input. Differential: P = +1/sqrt2, N = -1/sqrt2. Single-ended: P only, N "
                 "terminated. Common: both +1/sqrt2. No block changes with it."),
                ("norm", "Normalisation", ("plateau", "point"),
                 "plateau: 0 dB = mean over one period of the dominant standing-wave ripple (MZM Studio). "
                 "point: value at f norm."),
                ("plot", "Plot", PLOTS, "")):
            row = ttk.Frame(box.body, style="Panel.TFrame")
            row.pack(fill="x", pady=2)
            lab = ttk.Label(row, text=label, style="Muted.TLabel", width=24, anchor="w")
            lab.pack(side="left", padx=(4, 4))
            cb = ttk.Combobox(row, textvariable=self.vars[key], state="readonly", values=values)
            cb.pack(side="left", fill="x", expand=True)
            cb.bind("<<ComboboxSelected>>", lambda e: self.replot())
            if tip:
                Tooltip(lab, tip, t)
        self._entry_row(box.body, self.vars["f_norm"], "f norm (GHz), point mode", "")
        self._entry_row(box.body, self.vars["level"], "Bandwidth level (dB)", "")
        ttk.Checkbutton(box.body, text="Show mask (normalised EO)", variable=self.mask_on,
                        command=self.replot).pack(anchor="w", padx=4, pady=2)

        # ---- run -----------------------------------------------------------------
        box = Collapsible(body, "Run", t)
        box.pack(fill="x", padx=4)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Compute", style="Accent.TButton", command=self.action_compute).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Freeze", command=self.action_freeze).pack(side="left", padx=2)
        ttk.Button(row, text="Clear frozen", command=self.action_clear_frozen).pack(side="left", padx=2)
        row = ttk.Frame(box.body, style="Panel.TFrame")
        row.pack(fill="x", pady=2)
        ttk.Button(row, text="Export touchstones", command=self.action_export_ts).pack(side="left", padx=(4, 2))
        ttk.Button(row, text="Export table (CSV)", command=self.action_export_csv).pack(side="left", padx=2)
        muted(box.body, "Freeze keeps the current curves on the plot to compare with the next compute.")

        box = Collapsible(body, "Results", t)
        box.pack(fill="x", padx=4)
        self.txt = tk.Text(box.body, height=16, bg=t["card"], fg=t["fg"], relief="flat", font=("Consolas", 8),
                           wrap="none")
        xs = ttk.Scrollbar(box.body, orient="horizontal", command=self.txt.xview)
        self.txt.configure(xscrollcommand=xs.set)
        self.txt.pack(fill="x", padx=4)
        xs.pack(fill="x", padx=4)

        st = tk.Frame(self, bg=t["bg"])
        st.pack(fill="x", padx=10, pady=(0, 8))
        self.status = tk.Label(st, text="Add blocks, then Compute", bg=t["bg"], fg=t["muted"], anchor="w",
                               font=("Segoe UI", 9))
        self.status.pack(side="left", fill="x", expand=True)
        self.fig = FigurePane(right, t)
        self.fig.pack(fill="both", expand=True)

        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(80, self._pump)

    # ------------------------------------------------------------------ widgets
    def _rewrap(self, event):
        wl = max(event.width - 40, 160)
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
        if tip:
            self._Tooltip(lab, tip, self.theme)
            self._Tooltip(e, tip, self.theme)
        return e

    # ------------------------------------------------------------------ block list
    def _info(self, b):
        p = b["params"]
        if b["kind"] in C.DATA_LIMITED:
            n = len(p["paths"])
            first = os.path.basename(p["paths"][0]) if n else "(no file)"
            pm = ",".join(str(i + 1) for i in p["port_map"])
            return f"{first}" + (f" +{n - 1} variants" if n > 1 else "") + f"  ports {pm}" + \
                   (f"  {p.get('model', '')}" if b["kind"] == "touchstone_pair" else "")
        if b["kind"] == "mzm_model":
            return (f"{os.path.basename(p['s2p_path']) or '(no s2p)'}  L {p['L_target_mm']} mm  Rt {p['Rt_R']} ohm  "
                    f"ng {p['ng']}")
        return "  ".join(f"{k} {v}" for k, v in p.items())

    def _refresh(self, select=None):
        self.tree.delete(*self.tree.get_children())
        for i, b in enumerate(self.blocks):
            self.tree.insert("", "end", iid=str(i), values=("x" if b.get("enabled", True) else "", b["name"],
                                                            C.KIND_LABEL[b["kind"]], self._info(b)),
                             tags=(() if b.get("enabled", True) else ("off",)))
        self.tree.tag_configure("off", foreground=self.theme["muted"])
        if select is not None and 0 <= select < len(self.blocks):
            self.tree.selection_set(str(select))

    def _sel(self):
        s = self.tree.selection()
        return int(s[0]) if s else None

    def action_add(self, kind):
        b = C.new_block(kind)
        if kind == "mzm_model":                       # start from the main window's file and circuit
            try:
                p = self.app._get_params()
                b["params"].update(s2p_path=str(p["s2p_path"]), L_meas_mm=float(p["L_meas_mm"]),
                                   L_target_mm=float(p["L_target_mm"]), Rt_R=float(p["Rt_R"]),
                                   Rt_L_pH=float(p["Rt_L_pH"]), Rt_C_fF=float(p["Rt_C_fF"]), ng=float(p["ng"]))
            except Exception:
                pass
        if BlockDialog(self, b).ok:
            self.blocks.append(b)
            self._refresh(len(self.blocks) - 1)

    def action_edit(self):
        i = self._sel()
        if i is None:
            return
        b = copy.deepcopy(self.blocks[i])
        if BlockDialog(self, b).ok:
            self.blocks[i] = b
            self._refresh(i)

    def action_toggle(self):
        i = self._sel()
        if i is not None:
            self.blocks[i]["enabled"] = not self.blocks[i].get("enabled", True)
            self._refresh(i)

    def action_move(self, d):
        i = self._sel()
        if i is None or not 0 <= i + d < len(self.blocks):
            return
        self.blocks[i], self.blocks[i + d] = self.blocks[i + d], self.blocks[i]
        self._refresh(i + d)

    def action_remove(self):
        i = self._sel()
        if i is not None:
            del self.blocks[i]
            self._refresh(min(i, len(self.blocks) - 1))

    def _settings(self):
        return {k: v.get() for k, v in self.vars.items()} | {"mask_on": bool(self.mask_on.get())}

    def action_save(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".json", filetypes=[("Chain", "*.json")])
        if path:
            with open(path, "w") as fh:
                json.dump(dict(blocks=self.blocks, settings=self._settings()), fh, indent=1)
            self.status.config(text=f"chain saved to {path}")

    def action_load(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("Chain", "*.json"), ("All", "*.*")])
        if not path:
            return
        with open(path) as fh:
            d = json.load(fh)
        self.blocks = d.get("blocks", [])
        base = os.path.dirname(os.path.abspath(path))          # relative file paths: relative to the chain file
        for bl in self.blocks:
            pp = bl.get("params", {})
            if "paths" in pp:
                pp["paths"] = [q if os.path.isabs(q) else os.path.normpath(os.path.join(base, q)) for q in pp["paths"]]
            if pp.get("s2p_path") and not os.path.isabs(pp["s2p_path"]):
                pp["s2p_path"] = os.path.normpath(os.path.join(base, pp["s2p_path"]))
        for k, v in d.get("settings", {}).items():
            if k == "mask_on":
                self.mask_on.set(bool(v))
            elif k in self.vars:
                self.vars[k].set(v)
        self._refresh(0)
        self.status.config(text=f"chain loaded from {path}")

    # ------------------------------------------------------------------ compute
    def action_compute(self):
        blocks = copy.deepcopy(self.blocks)
        try:
            fmax, step = float(self.vars["f_max"].get()), float(self.vars["step"].get())
            Rs, RL = float(self.vars["Rs"].get()), float(self.vars["RL"].get())
        except ValueError:
            self.status.config(text="check the numbers in 'Ends and frequency grid'")
            return
        log = []

        def work():
            res = C.build(blocks, f_max_GHz=fmax, step_MHz=step, Rs=Rs, RL=RL,
                          log=lambda m: (log.append(m), self._post("status", m.strip())))
            return res, log, blocks

        self._run("compute", work, self._done)

    def _done(self, out):
        self.results, self._log, self._blocks_used = out
        names = " > ".join(b["name"] for b in C.enabled(self._blocks_used))
        names = names if len(names) <= 70 else names[:67] + "..."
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
        mode = self.vars["excitation"].get()
        T = r.curves[mode]["T"]
        if np.max(np.abs(T)) < 1e-9:
            return None
        return C.analyse(r.f_GHz, T, norm=self.vars["norm"].get(), f_norm_GHz=float(self.vars["f_norm"].get()),
                         level=float(self.vars["level"].get()), mask=C.DEFAULT_MASK if r.ends_eo else None)

    def replot(self):
        if not self.results and not self.frozen:
            return
        t = self.theme["fig"]
        mode = self.vars["excitation"].get()
        what = self.vars["plot"].get()
        fig = Figure(figsize=(9, 7), facecolor=t["bg"])
        ax = fig.add_subplot(2, 1, 1)
        ax2 = fig.add_subplot(2, 1, 2, sharex=ax)
        lines = [("", r) for r in self.results] + self.frozen
        rows = []
        f_ext = min([r.extrapolated_from_GHz for _, r in lines] + [np.inf])
        for k, (tag, r) in enumerate(lines):
            c = COLORS[k % len(COLORS)]
            ls = "-" if not tag else "--"
            lab = (f"{tag} " if tag else "") + r.label
            a = self._analyse(r)
            cv = r.curves[mode]
            if what.startswith("EO / transmission, normalised") and a is not None:
                y = a["norm"]
            elif what.startswith("EO / transmission, raw"):
                y = _db(cv["T"])
            elif what == "Input reflection":
                y = _db(cv["R"])
            elif what == "Mode conversion":
                y = _db(cv["X"]) - _db(cv["T"])
            else:
                y = a["gd"] if a is not None else np.full_like(r.f_GHz, np.nan)
            ax.plot(r.f_GHz, y, ls, color=c, lw=1.4, label=lab)
            if a is not None:
                ax2.plot(r.f_GHz, a["gd"] if what != "Group delay" else _db(cv["R"]), ls, color=c, lw=1.0)
                if what.startswith("EO / transmission, normalised") and not a["clipped"]:
                    ax.axvline(a["bw"], color=c, ls=":", lw=1)
                rows.append((tag, r, a))
        if what.startswith("EO / transmission, normalised"):
            ax.axhline(float(self.vars["level"].get()), color=t["grid"], ls=":", lw=1)
            if self.mask_on.get() and any(r.ends_eo for _, r in lines):
                for side, c in (("lower", t["fg"]), ("upper", "#e2504a")):
                    fx, yx = np.array(C.DEFAULT_MASK[side], float).T
                    ax.plot(fx, yx, "--", color=c, lw=1.5)
            ax.set_ylim(max(-35, ax.get_ylim()[0]), max(5, ax.get_ylim()[1]))
        ylab = {"Input reflection": "|S_in| (dB)", "Mode conversion": "conversion / main (dB)",
                "Group delay": "group delay (ps)"}.get(what, "EO / transmission (dB)")
        ax.set_ylabel(f"{ylab}  [{mode}]")
        ax2.set_ylabel("group delay (ps)" if what != "Group delay" else "|S_in| (dB)")
        ax2.set_xlabel("Frequency (GHz)")
        ys = np.concatenate([l.get_ydata() for l in ax2.get_lines()]) if ax2.get_lines() else np.array([])
        ys = ys[np.isfinite(ys)]
        if ys.size:                                   # robust range: noisy bands make spikes of thousands of ps
            lo, hi = np.percentile(ys, [1, 99]); pad = 0.15 * max(hi - lo, 1.0)
            ax2.set_ylim(lo - pad, hi + pad)
        if np.isfinite(f_ext):
            for a_ in (ax, ax2):
                a_.axvspan(f_ext, max(r.f_GHz[-1] for _, r in lines), color=t["grid"], alpha=0.25, lw=0)
            ax.text(f_ext, ax.get_ylim()[1], " MZM model extrapolated", va="top", fontsize=8, color=t["fg"])
        for a_ in (ax, ax2):
            a_.set_facecolor(t["axes"]); a_.grid(True, alpha=0.25, color=t["grid"])
            a_.tick_params(colors=t["fg"], labelsize=8)
            a_.xaxis.label.set_color(t["fg"]); a_.yaxis.label.set_color(t["fg"])
            for s in a_.spines.values():
                s.set_color(t["grid"])
        if lines:
            leg = fig.legend(loc="upper center", ncol=min(4, len(lines)), fontsize=8, frameon=False)
            for txt in leg.get_texts():
                txt.set_color(t["fg"])
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        self.fig.show(fig)
        self._write_table(rows, mode)

    def _write_table(self, rows, mode):
        out = []
        if self.results and hasattr(self, "_log"):
            out += [l for l in self._log] + [""]
        hdr = f"{'curve':34s} {'BW (GHz)':>10s} {'BW other norm':>13s} {'ref (dB)':>9s} {'peak (dB)':>9s} " \
              f"{'ripple (GHz)':>12s} {'GD mean/pp (ps)':>16s}  mask"
        out += [f"excitation: {mode}; normalisation: {self.vars['norm'].get()}", hdr, "-" * len(hdr)]
        self._table = []
        for tag, r, a in rows:
            bw = f"> {a['bw']:.1f}" if a["clipped"] else f"{a['bw']:.1f}"
            bwa = f"> {a['bw_alt']:.1f}" if a["clipped_alt"] else f"{a['bw_alt']:.1f}"
            per = f"{a['period']:.2f}" if a["period"] == a["period"] else "none"
            name = ((tag + " ") if tag else "") + r.label
            out.append(f"{name[:34]:34s} {bw:>10s} {bwa:>13s} {a['ref']:9.2f} {a['peak']:9.2f} {per:>12s} "
                       f"{a['gd_mean']:7.0f}/{a['gd_pp']:<7.0f}  {a['mask'] if r.ends_eo else ''}")
            self._table.append(dict(curve=name, excitation=mode, norm=self.vars["norm"].get(), bw_GHz=a["bw"],
                                    bw_clipped=a["clipped"], bw_other_norm_GHz=a["bw_alt"], ref_dB=a["ref"],
                                    peak_dB=a["peak"], ripple_GHz=a["period"], gd_mean_ps=a["gd_mean"],
                                    gd_pp_ps=a["gd_pp"], mask=a["mask"] if r.ends_eo else ""))
        if any(np.isfinite(r.extrapolated_from_GHz) for _, r, _ in rows):
            out.append("shaded: MZM model beyond its line-fit range (physical forms extrapolated)")
        warn = self._warnings(mode)
        if warn:
            out += [""] + warn
        self.txt.delete("1.0", "end")
        self.txt.insert("end", "\n".join(out))

    def _warnings(self, mode):
        w = []
        for b in getattr(self, "_blocks_used", []):
            if b["kind"] == "touchstone_eo" and b.get("enabled", True) and mode != "differential":
                try:
                    n = C.reorder(C.read_touchstone(b["params"]["paths"][0]), b["params"]["port_map"])
                    if np.max(np.abs(n.s[:, 0, 0] + n.s[:, 0, 1] + 1)) < 1e-6:
                        w.append(f"WARNING '{b['name']}': S11 + S12 = -1 (common mode = ideal short in the file): "
                                 f"single-ended and common-mode results are not physical.")
                except Exception:
                    pass
        return w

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


# ======================================================================================================================
# block editor
# ======================================================================================================================
class BlockDialog(tk.Toplevel):
    """Edits a block dict in place; .ok tells whether it was accepted."""

    FIELDS = {
        "mzm_model": [("L_meas_mm", "Length in the s2p (mm)"), ("L_target_mm", "Electrode length (mm)"),
                      ("Rt_R", "Termination R (ohm)"), ("Rt_L_pH", "Termination L (pH)"),
                      ("Rt_C_fF", "Termination C (fF)"), ("ng", "Optical group index")],
        "bondwire": [("L_pH", "Inductance per line (pH)"), ("R_ohm", "Resistance per line (ohm)")],
        "series_r": [("R_ohm", "Resistance per line (ohm)")],
        "shunt_c": [("C_fF", "Capacitance per line (fF)")],
        "ideal_line": [("Z0_ohm", "Z0 (ohm)"), ("delay_ps", "Delay (ps)"), ("loss_dB", "Loss (dB, flat)")],
        "touchstone_pair": [("smooth_window_GHz", "Smoothing window (GHz)"), ("n_poles_real", "VF real poles"),
                            ("n_poles_cmplx", "VF complex poles"), ("max_fit_error", "VF max error (rel.)")],
    }

    def __init__(self, parent, block):
        super().__init__(parent)
        self.b, self.ok = block, False
        t = parent.theme
        self.configure(bg=t["panel"])
        self.title(f"{C.KIND_LABEL[block['kind']]}")
        self.transient(parent)
        p = block["params"]
        frm = ttk.Frame(self, style="Panel.TFrame")
        frm.pack(fill="both", expand=True, padx=10, pady=10)
        self.name = tk.StringVar(value=block["name"])
        self._row(frm, "Name", self.name)
        k = block["kind"]
        self.vars = {}
        if k in C.DATA_LIMITED:
            ttk.Label(frm, text="Files (several = variants, swept one by one). Ports below in file numbering (1..n).",
                      style="Muted.TLabel").pack(anchor="w")
            self.lb = tk.Listbox(frm, height=5, width=80, bg=t["card"], fg=t["fg"], relief="flat")
            self.lb.pack(fill="x")
            for pth in p["paths"]:
                self.lb.insert("end", pth)
            r = ttk.Frame(frm, style="Panel.TFrame"); r.pack(fill="x", pady=2)
            ttk.Button(r, text="Add files", command=self._add_files).pack(side="left")
            ttk.Button(r, text="Remove", command=lambda: [self.lb.delete(i) for i in reversed(self.lb.curselection())]).pack(side="left", padx=4)
            lab = "Ports: in P, in N, out P, out N" if k == "touchstone_pair" else "Ports: electrode P, N, optical"
            self.pm = tk.StringVar(value=", ".join(str(i + 1) for i in p["port_map"]))
            self._row(frm, lab, self.pm)
            if k == "touchstone_pair":
                r = ttk.Frame(frm, style="Panel.TFrame"); r.pack(fill="x", pady=2)
                ttk.Button(r, text="Auto-detect ports", command=self._detect).pack(side="left")
                self.det = ttk.Label(frm, text="", style="Muted.TLabel", wraplength=600, justify="left")
                self.det.pack(fill="x", pady=2)
                self.model = tk.StringVar(value=p.get("model", "spline"))
                r = ttk.Frame(frm, style="Panel.TFrame"); r.pack(fill="x", pady=2)
                ttk.Label(r, text="Model", style="Muted.TLabel", width=30).pack(side="left")
                ttk.Combobox(r, textvariable=self.model, state="readonly",
                             values=("spline", "smoothed", "vector_fit")).pack(side="left", fill="x", expand=True)
                ttk.Label(frm, text="spline: simulated, clean data. smoothed: measured data, complex moving average "
                                    "(causal time gate). vector_fit: rational causal model of the smoothed data, "
                                    "falls back to smoothed if it shows narrow poles or misses the data.",
                          style="Muted.TLabel", wraplength=600, justify="left").pack(fill="x")
                self.passive = tk.BooleanVar(value=bool(p.get("passive", True)))
                self.sweep = tk.BooleanVar(value=bool(p.get("sweep", True)))
                ttk.Checkbutton(frm, text="Passive (enforce passivity in the vector fit; off for drivers)",
                                variable=self.passive).pack(anchor="w")
                ttk.Checkbutton(frm, text="Sweep the variants (else only the first file)", variable=self.sweep).pack(anchor="w")
        if k == "mzm_model":
            self.s2p = tk.StringVar(value=p["s2p_path"])
            r = ttk.Frame(frm, style="Panel.TFrame"); r.pack(fill="x", pady=2)
            ttk.Label(r, text="Line s2p (CST or measured)", style="Muted.TLabel", width=30).pack(side="left")
            ttk.Entry(r, textvariable=self.s2p, width=60).pack(side="left", fill="x", expand=True)
            ttk.Button(r, text="Browse", command=lambda: self.s2p.set(
                filedialog.askopenfilename(parent=self, filetypes=[("s2p", "*.s2p"), ("All", "*.*")]) or self.s2p.get())).pack(side="left")
            ttk.Label(frm, text="Two identical lines, P on one arm and N on the other (push-pull), each terminated in "
                                "Rt. Line parameters from MZM Studio's extraction (per unit length: any electrode "
                                "length); beyond the s2p range the physical fits are extrapolated.",
                      style="Muted.TLabel", wraplength=600, justify="left").pack(fill="x")
        for key, label in self.FIELDS.get(k, []):
            self.vars[key] = tk.StringVar(value=str(p.get(key, "")))
            self._row(frm, label, self.vars[key])
        r = ttk.Frame(frm, style="Panel.TFrame"); r.pack(fill="x", pady=(8, 0))
        ttk.Button(r, text="OK", style="Accent.TButton", command=self._ok).pack(side="right")
        ttk.Button(r, text="Cancel", command=self.destroy).pack(side="right", padx=4)
        self.grab_set()
        self.wait_window(self)

    def _row(self, parent, label, var):
        r = ttk.Frame(parent, style="Panel.TFrame"); r.pack(fill="x", pady=2)
        ttk.Label(r, text=label, style="Muted.TLabel", width=30).pack(side="left")
        ttk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True)

    def _add_files(self):
        for pth in filedialog.askopenfilenames(parent=self, filetypes=[("Touchstone", "*.s*p *.ts"), ("All", "*.*")]):
            self.lb.insert("end", pth)

    def _detect(self):
        if self.lb.size() == 0:
            return
        try:
            n = C.read_touchstone(self.lb.get(0))
            d = C.detect_ports(n)
            if d["port_map"] is not None:
                self.pm.set(", ".join(str(i + 1) for i in d["port_map"]))
                self.passive.set(not d["active"])
            self.det.config(text=d["text"])
        except Exception as exc:
            self.det.config(text=f"{type(exc).__name__}: {exc}")

    def _ok(self):
        b, p = self.b, self.b["params"]
        try:
            b["name"] = self.name.get().strip() or C.KIND_LABEL[b["kind"]]
            if b["kind"] in C.DATA_LIMITED:
                p["paths"] = list(self.lb.get(0, "end"))
                pm = [int(x) - 1 for x in self.pm.get().replace(";", ",").split(",") if x.strip()]
                need = 4 if b["kind"] == "touchstone_pair" else 3
                if len(pm) != need:
                    raise ValueError(f"the port map needs {need} ports")
                p["port_map"] = pm
                if b["kind"] == "touchstone_pair":
                    p["model"], p["passive"], p["sweep"] = self.model.get(), bool(self.passive.get()), bool(self.sweep.get())
            if b["kind"] == "mzm_model":
                p["s2p_path"] = self.s2p.get()
            for key, var in self.vars.items():
                p[key] = float(var.get())
        except ValueError as exc:
            messagebox.showerror("Block", str(exc), parent=self)
            return
        self.ok = True
        self.destroy()
