"""
Parameter registry for the TW-MZM modelling toolkit.

Every knob the model understands is declared here, exactly once. The GUI
builds its input panel from this registry, the sweep engine builds its
"what can I sweep?" menu from it, and the CLI builds its argument list from
it. Adding a new physical parameter therefore means adding one ``ParamSpec``
here plus the few lines of physics that consume it -- nothing in the GUI has
to be touched.

``affects`` tells the engine how expensive a change is:

  "extract"   -> the S-parameter de-embedding/fit must be redone (slow, ~1 s)
  "circuit"   -> only the closed-form EO transfer function is re-evaluated
                 (fast, ~1 ms) -- this is what makes sweeps interactive
  "link"      -> affects only static link metrics (Vpi, ER, chirp), not the
                 microwave bandwidth
  "lumerical" -> only used when building/running the INTERCONNECT schematic
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence


@dataclass(frozen=True)
class ParamSpec:
    key: str
    label: str
    default: Any
    group: str
    unit: str = ""
    kind: str = "float"           # float | int | bool | choice | path | dirpath | text
    choices: Sequence[str] = ()
    sweepable: bool = False
    sweep_default: Optional[tuple] = None   # (start, stop, n_points)
    log_sweep: bool = False
    affects: str = "circuit"
    help: str = ""
    vmin: Optional[float] = None       # below this the model is not meaningful
    vmax: Optional[float] = None       # above this it is degenerate or unphysical
    typical: str = ""                  # what a real process actually delivers
    # Shown in the GUI only when this returns True for the current parameter
    # values (e.g. the per-section lengths only exist once there are bends).
    visible_if: Optional[Callable[[dict], bool]] = None

    @property
    def display(self) -> str:
        return f"{self.label} [{self.unit}]" if self.unit else self.label

    @property
    def range_text(self) -> str:
        """One line describing the usable range, for tooltips and docs."""
        bits = []
        if self.vmin is not None or self.vmax is not None:
            lo = "-inf" if self.vmin is None else f"{self.vmin:g}"
            hi = "+inf" if self.vmax is None else f"{self.vmax:g}"
            bits.append(f"usable range {lo} to {hi} {self.unit}".rstrip())
        if self.typical:
            bits.append(f"typical: {self.typical}")
        return "   |   ".join(bits)

    @property
    def tooltip(self) -> str:
        r = self.range_text
        return f"{self.help}\n\n{r}" if r else self.help


# ---------------------------------------------------------------------------
# The registry.  Order inside a group is the order shown in the GUI.
# ---------------------------------------------------------------------------
def _bend_xs(p: dict) -> bool:
    """True when the bend line comes from its cross-section (not fitted values)."""
    return str(p.get("bend_model", "cross-section")) == "cross-section"


PARAMS: list[ParamSpec] = [

    # ---------------- Source data / de-embedding -------------------------
    ParamSpec("s2p_path", "Touchstone file", "", "Line under test", kind="path",
              affects="extract",
              help="CST (or lab VNA) .s2p of the bare traveling-wave electrode."),
    ParamSpec("L_meas_mm", "Length in the .s2p", 8.0, "Line under test", "mm",
              affects="extract",
              help="Physical length of the line that produced the S-parameters. "
                   "Used only to turn alpha and beta into per-unit-length quantities."),
    ParamSpec("z0_sys_ohm", "S-param reference Z0", 50.0, "Line under test", "ohm",
              affects="extract",
              help="Reference impedance of the .s2p file (almost always 50 ohm)."),
    ParamSpec("nm_model", "Microwave index model", "saturating", "Line under test",
              kind="choice", choices=("saturating", "cubic-beta"), affects="extract",
              help="How n_m(f) is extrapolated past the measured band. 'saturating' "
                   "is bounded and pins its corner inside the data. 'cubic-beta' is "
                   "the older polynomial fit, which keeps climbing outside the data "
                   "and can invent a large fake velocity mismatch -- kept only to "
                   "reproduce earlier numbers."),
    ParamSpec("f_fit_min_GHz", "Fit lower cut-off", 0.5, "Line under test", "GHz",
              affects="extract",
              help="Points below this are discarded before de-embedding; the "
                   "ABCD inversion is numerically poor near DC."),

    # ---------------- Device geometry ------------------------------------
    ParamSpec("L_target_mm", "Electrode length L", 8.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(2.0, 20.0, 37), affects="circuit",
              visible_if=lambda p: int(p.get("n_bends", 0)) == 0,
              help="Length of the straight modulating electrode. Hidden once there "
                   "are bends: the device length is then the sum of the electrode "
                   "lengths below."),
    ParamSpec("n_bends", "Number of bends", 0, "Device geometry", "-", kind="int",
              affects="circuit", vmin=0, vmax=4,
              help="Bends in the electrode (folded layout). With N bends each arm "
                   "has N+1 modulating electrodes joined by N bends: electrode 1, "
                   "bend, electrode 2, ... The electrodes are the measured line "
                   "(the Touchstone tables); the bends are a different line with "
                   "their own impedance, loss and index, set below. 0 = one "
                   "straight electrode of length L.",
              typical="0 for a straight device, 1-2 for a folded one."),
    ParamSpec("tw_len_1_mm", "Electrode 1 length", 0.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(1.0, 12.0, 23), affects="circuit", vmin=0.0,
              visible_if=lambda p, k=1: 0 < int(p.get("n_bends", 0)) >= k - 1,
              help="Length of modulating electrode 1 (the RF input end). Uses the measured "
                   "line tables. Filled in automatically when bends are switched on "
                   "(the straight length split equally), then free to edit."),
    ParamSpec("tw_len_2_mm", "Electrode 2 length", 0.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(1.0, 12.0, 23), affects="circuit", vmin=0.0,
              visible_if=lambda p, k=2: 0 < int(p.get("n_bends", 0)) >= k - 1,
              help="Length of modulating electrode 2 (after bend 1). Uses the measured "
                   "line tables. Filled in automatically when bends are switched on "
                   "(the straight length split equally), then free to edit."),
    ParamSpec("tw_len_3_mm", "Electrode 3 length", 0.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(1.0, 12.0, 23), affects="circuit", vmin=0.0,
              visible_if=lambda p, k=3: 0 < int(p.get("n_bends", 0)) >= k - 1,
              help="Length of modulating electrode 3 (after bend 2). Uses the measured "
                   "line tables. Filled in automatically when bends are switched on "
                   "(the straight length split equally), then free to edit."),
    ParamSpec("tw_len_4_mm", "Electrode 4 length", 0.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(1.0, 12.0, 23), affects="circuit", vmin=0.0,
              visible_if=lambda p, k=4: 0 < int(p.get("n_bends", 0)) >= k - 1,
              help="Length of modulating electrode 4 (after bend 3). Uses the measured "
                   "line tables. Filled in automatically when bends are switched on "
                   "(the straight length split equally), then free to edit."),
    ParamSpec("tw_len_5_mm", "Electrode 5 length", 0.0, "Device geometry", "mm",
              sweepable=True, sweep_default=(1.0, 12.0, 23), affects="circuit", vmin=0.0,
              visible_if=lambda p, k=5: 0 < int(p.get("n_bends", 0)) >= k - 1,
              help="Length of modulating electrode 5 (after bend 4). Uses the measured "
                   "line tables. Filled in automatically when bends are switched on "
                   "(the straight length split equally), then free to edit."),
    ParamSpec("bend_len_mm", "Bend length", 0.8, "Device geometry", "mm",
              sweepable=True, sweep_default=(0.0, 3.0, 31), affects="circuit", vmin=0.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0,
              help="RF length of each bend, measured along the signal electrode: the "
                   "bent part plus the straight compensation lengths. The bend is a "
                   "transmission line that carries the RF but does not modulate. The "
                   "readout on the right is the length at which the RF crosses the bend "
                   "in the same time as the light (bend optical delay); 'use' copies it."),
    ParamSpec("bend_model", "Bend line from", "cross-section", "Device geometry",
              kind="choice", choices=("cross-section", "fitted values"), affects="circuit",
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0,
              help="Where the bend's loss, microwave index and impedance come from. "
                   "'cross-section': computed at every frequency from the bend's CPW "
                   "cross-section below (signal, gap, ground, gold thickness, layer "
                   "stack) by the analytical line model of the Bend window, validated "
                   "against the 2D FEM reference. 'fitted values': the fixed impedance "
                   "and index and the a.sqrt(f) + b.f loss fit (or a simulated bend "
                   "S21 file), e.g. to use a 3D simulation of the real bend."),
    ParamSpec("bend_S_um", "Bend signal width", 35.0, "Device geometry", "um",
              sweepable=True, sweep_default=(20.0, 60.0, 21), affects="circuit", vmin=1.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Width of the signal electrode in the bend cross-section."),
    ParamSpec("bend_W_um", "Bend gap", 4.5, "Device geometry", "um",
              sweepable=True, sweep_default=(3.0, 8.0, 26), affects="circuit", vmin=0.5,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Gap between the signal and each ground in the bend."),
    ParamSpec("bend_Wg_um", "Bend ground width", 50.0, "Device geometry", "um",
              sweepable=True, sweep_default=(30.0, 80.0, 26), affects="circuit", vmin=1.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Width of each ground electrode in the bend."),
    ParamSpec("bend_t_um", "Bend gold thickness", 2.0, "Device geometry", "um",
              affects="circuit", vmin=0.1,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Gold thickness of the bend electrodes."),
    ParamSpec("bend_sigma_MSm", "Gold conductivity", 45.6, "Device geometry", "MS/m",
              affects="circuit", vmin=1.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Conductivity of the bend gold (CST library gold: 45.61 MS/m)."),
    ParamSpec("bend_buf_um", "Bend SiO2 buffer", 3.6, "Device geometry", "um",
              affects="circuit", vmin=0.01,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="SiO2 between the bend electrodes and the LN slab (eps 3.9)."),
    ParamSpec("bend_slab_um", "Bend LN slab", 0.275, "Device geometry", "um",
              affects="circuit", vmin=0.001,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="LN slab under the bend (eps 28 in-plane, 44 vertical; ribs removed)."),
    ParamSpec("bend_box_um", "Bend buried oxide", 4.7, "Device geometry", "um",
              affects="circuit", vmin=0.01,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and _bend_xs(p),
              help="Buried SiO2 between the LN slab and the 550 um Si substrate."),
    ParamSpec("bend_Z_ohm", "Bend impedance", 60.0, "Device geometry", "ohm",
              sweepable=True, sweep_default=(30.0, 80.0, 51), affects="circuit", vmin=1.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p),
              help="Characteristic impedance of the bend line: real and the same at "
                   "every frequency. Where it differs from the electrode impedance "
                   "there is a reflection at each end of the bend.",
              typical="chosen close to the electrode impedance (the Jerez line is ~62 ohm)."),
    ParamSpec("bend_alpha_sqrt", "Bend loss, sqrt(f) term", 0.3519, "Device geometry",
              "dB/cm/sqrt(GHz)", sweepable=True, sweep_default=(0.0, 1.0, 21),
              affects="circuit", vmin=0.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p),
              help="Bend attenuation alpha(f) = a.sqrt(f) + b.f in dB/cm (f in GHz); "
                   "this is a. Default: fitted to BEND200GHZ.csv (0.8 mm bend, "
                   "0-200 GHz). Loss of one bend = alpha(f) x bend length."),
    ParamSpec("bend_alpha_lin", "Bend loss, f term", 0.03419, "Device geometry",
              "dB/cm/GHz", sweepable=True, sweep_default=(0.0, 0.1, 21),
              affects="circuit", vmin=0.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p),
              help="The b of alpha(f) = a.sqrt(f) + b.f (dB/cm, f in GHz)."),
    ParamSpec("bend_loss_file", "Bend loss file (optional)", "", "Device geometry",
              kind="path", affects="circuit",
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p),
              help="CSV with columns f (GHz), S21 (dB) of a simulated bend, like "
                   "BEND200GHZ.csv. When set, a and b above are fitted to it and "
                   "the two coefficients are ignored."),
    ParamSpec("bend_loss_file_len_mm", "Length of the bend in that file", 0.8,
              "Device geometry", "mm", affects="circuit", vmin=0.001,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p) and bool(p.get("bend_loss_file")),
              help="Physical length of the bend the file was simulated for; turns "
                   "its dB into dB/cm."),
    ParamSpec("bend_nm", "Bend microwave index", 1.7, "Device geometry", "-",
              sweepable=True, sweep_default=(1.4, 2.6, 25), affects="circuit", vmin=1.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0 and not _bend_xs(p),
              help="Microwave index of the bend line: sets how long the RF takes to "
                   "cross the bend (n_b x bend length / c). Where the waveguides "
                   "cross, the electrodes sit on the SiO2 buffer instead of the LN "
                   "slab, and the index drops to about 1.7."),
    ParamSpec("bend_opt_delay_ps", "Bend optical delay", 5.0, "Device geometry", "ps",
              sweepable=True, sweep_default=(0.0, 10.0, 41), affects="circuit", vmin=0.0,
              visible_if=lambda p: int(p.get("n_bends", 0)) > 0,
              help="Time the light takes through one bend (waveguide U-turn with its "
                   "crossing), from the end of one electrode to the start of the next. "
                   "The RF takes n_b x bend length / c; when the two are equal the bend "
                   "is skew-free. The 'matched' readout next to the bend length gives "
                   "the bend length that achieves it. Default 5 ps. With an arm "
                   "group-index imbalance, an arm at n_g + d sees this delay scaled "
                   "by (n_g + d) / n_g."),

    # ---------------- Bend inverse design (edited in the Bend window) ----
    ParamSpec("bend_S_min_um", "Signal width, min", 30.0, "Bend design", "um", vmin=0.5,
              help="Lower end of the signal width the inverse design may use."),
    ParamSpec("bend_S_max_um", "Signal width, max", 40.0, "Bend design", "um", vmin=0.5,
              help="Upper end of the signal width the inverse design may use."),
    ParamSpec("bend_W_min_um", "Gap, min", 4.0, "Bend design", "um", vmin=0.1,
              help="Smallest gap the inverse design may use (lithography)."),
    ParamSpec("bend_W_max_um", "Gap, max", 5.0, "Bend design", "um", vmin=0.1,
              help="Largest gap the inverse design may use."),
    ParamSpec("bend_Wg_min_um", "Ground width, min", 50.0, "Bend design", "um", vmin=0.5,
              help="Lower end of the ground width the inverse design may use."),
    ParamSpec("bend_Wg_max_um", "Ground width, max", 60.0, "Bend design", "um", vmin=0.5,
              help="Upper end of the ground width the inverse design may use."),
    ParamSpec("bend_Z_target_ohm", "Target bend Z0", 0.0, "Bend design", "ohm", vmin=0.0,
              help="|Zc| the bend must have at 60 GHz. 0 = the modulating line's "
                   "|Zc| at 60 GHz from the Touchstone fit (impedance matching)."),
    ParamSpec("bend_delay_rule", "Bend RF delay", "walk-off compensated", "Bend design",
              kind="choice", choices=("walk-off compensated", "bend optical delay"),
              help="RF transit time the bend length is set for. 'bend optical delay': "
                   "the RF crosses the bend in the same time as the light. 'walk-off "
                   "compensated': that delay plus the skew that re-aligns consecutive "
                   "electrode sections when the line's n_m differs from n_g (the "
                   "correct one when the modulating line is not velocity-matched; the "
                   "two coincide when n_m = n_g)."),

    # ---------------- Microwave line 'what-if' knobs ---------------------
    ParamSpec("alpha_scale", "Total loss scale", 1.0, "Microwave line", "x",
              sweepable=True, sweep_default=(0.5, 2.0, 31), affects="circuit",
              help="Multiplies the whole fitted alpha(f). 1.0 = exactly what CST gave."),
    ParamSpec("alpha_skin_scale", "Conductor-loss scale", 1.0, "Microwave line", "x",
              sweepable=True, sweep_default=(0.5, 2.0, 31), affects="circuit",
              help="Scales only the sqrt(f) term: metal conductivity, plating, "
                   "thickness, surface roughness."),
    ParamSpec("alpha_diel_scale", "Dielectric-loss scale", 1.0, "Microwave line", "x",
              sweepable=True, sweep_default=(0.5, 2.0, 31), affects="circuit",
              help="Scales only the linear-f term: substrate/buffer tan(delta)."),
    ParamSpec("alpha_offset_dB_cm", "Loss offset", 0.0, "Microwave line", "dB/cm",
              sweepable=True, sweep_default=(0.0, 2.0, 21), affects="circuit",
              help="Flat excess loss added on top of the fit (bends, transitions, probes)."),
    ParamSpec("nm_offset", "Microwave index offset", 0.0, "Microwave line", "-",
              sweepable=True, sweep_default=(-0.40, 0.40, 41), affects="circuit",
              help="Adds to the fitted n_m(f). This is the velocity-matching knob: "
                   "sweep it to see how much walk-off your bandwidth can tolerate."),
    ParamSpec("zc_offset_ohm", "Impedance offset", 0.0, "Microwave line", "ohm",
              sweepable=True, sweep_default=(-15.0, 15.0, 31), affects="circuit",
              help="Adds to Re(Zc). Lets you explore impedance matching without "
                   "re-running CST."),

    # ---------------- Source / termination -------------------------------
    ParamSpec("Zs_R", "Source resistance", 50.0, "Source & termination", "ohm",
              sweepable=True, sweep_default=(10.0, 100.0, 46), affects="circuit"),
    ParamSpec("Zs_L_pH", "Source series L", 0.0, "Source & termination", "pH",
              sweepable=True, sweep_default=(0.0, 300.0, 31), affects="circuit",
              help="Bond-wire / probe-transition inductance on the drive side."),
    ParamSpec("Zs_C_fF", "Source shunt C", 0.0, "Source & termination", "fF",
              sweepable=True, sweep_default=(0.0, 200.0, 21), affects="circuit",
              help="Pad capacitance on the drive side."),
    ParamSpec("Rt_R", "Termination resistance", 40.0, "Source & termination", "ohm",
              sweepable=True, sweep_default=(10.0, 100.0, 46), affects="circuit",
              help="On-chip or off-chip load. The classic first sweep."),
    ParamSpec("Rt_L_pH", "Termination series L", 0.0, "Source & termination", "pH",
              sweepable=True, sweep_default=(0.0, 300.0, 31), affects="circuit",
              help="Parasitic inductance of the terminating resistor / its bond wire. "
                   "This is usually what kills a nominally perfect 50 ohm load above 50 GHz."),
    ParamSpec("Rt_C_fF", "Termination shunt C", 0.0, "Source & termination", "fF",
              sweepable=True, sweep_default=(0.0, 200.0, 21), affects="circuit",
              help="Pad / parasitic capacitance across the load."),

    # ---------------- Optical --------------------------------------------
    ParamSpec("ng", "Optical group index n_g", 2.27, "Optical", "-",
              sweepable=True, sweep_default=(2.00, 2.60, 31), affects="circuit",
              help="Group index of the optical mode. Together with n_m it sets walk-off."),
    ParamSpec("lambda_nm", "Wavelength", 1550.0, "Optical", "nm",
              sweepable=True, sweep_default=(1500.0, 1600.0, 21), affects="link"),
    ParamSpec("P_laser_dBm", "Laser power", 13.0, "Optical", "dBm",
              sweepable=True, sweep_default=(0.0, 20.0, 21), affects="link"),
    ParamSpec("Vpi_V", "V_pi (single arm)", 4.0, "Optical", "V",
              sweepable=True, sweep_default=(1.0, 10.0, 37), affects="link",
              help="Half-wave voltage of ONE arm at this length. The effective "
                   "device V_pi is derived from this and the drive configuration."),
    ParamSpec("drive_config", "Drive configuration", "push-pull", "Optical",
              kind="choice", choices=("push-pull", "single-arm"), affects="link",
              help="X-cut LN with G-S-G normally gives true single-drive push-pull: "
                   "the two waveguides sit in the two gaps and see opposite E-field."),
    ParamSpec("bias_phase_deg", "Bias point", 90.0, "Optical", "deg",
              sweepable=True, sweep_default=(0.0, 180.0, 37), affects="link",
              help="90 deg = quadrature."),

    # ---------------- Arm imbalance / fabrication defects -----------------
    ParamSpec("arm_loss_imbalance_dB", "Arm loss imbalance", 0.0, "Arm imbalance", "dB",
              sweepable=True, sweep_default=(0.0, 1.0, 21), affects="link",
              help="Excess propagation loss of arm 2 vs arm 1 -- e.g. asymmetric "
                   "rib over-etch. Sets the static extinction ratio.",
              vmin=0.0, vmax=3.0,
              typical="0.0-0.3 dB. Above ~1 dB suspect a localised defect, not a gradual asymmetry: 5 % difference in loss coefficient over a 16.5 mm arm at 0.2 dB/cm is only 0.017 dB."),
    ParamSpec("arm_phase_imbalance_deg", "Arm phase imbalance", 0.0, "Arm imbalance", "deg",
              sweepable=True, sweep_default=(0.0, 180.0, 37), affects="link",
              help="Static optical path-length mismatch between the arms; shifts "
                   "the bias point and makes it wavelength dependent.",
              vmin=-180.0, vmax=180.0,
              typical="any value -- a bias controller nulls it continuously, so it is a demand on control range rather than a performance limit. Beyond about 60 deg the levels invert and the eye shuts."),
    ParamSpec("vpi_imbalance_frac", "V_pi imbalance", 0.0, "Arm imbalance", "-",
              sweepable=True, sweep_default=(0.0, 0.20, 21), affects="link",
              help="Fractional V_pi mismatch between the two arms (different overlap "
                   "integral after over-etch). Arm 2's V_pi is V_pi*(1+d). It raises the "
                   "device's effective V_pi, so at a FIXED drive amplitude the eye "
                   "shrinks (positive d: under-driven) or over-drives (negative d). "
                   "Re-set the drive to the new effective V_pi and the back-to-back eye "
                   "is exactly the balanced one again; what remains is residual chirp, "
                   "which only matters after fibre dispersion.",
              vmin=-0.5, vmax=0.5,
              typical="0.01-0.05. A 100 nm gap difference on a 5 um gap is exactly 0.02; 150 nm of waveguide-to-electrode overlay error is of that order too."),
    ParamSpec("split_err", "Splitter imbalance", 0.0, "Arm imbalance", "-",
              sweepable=True, sweep_default=(0.0, 0.10, 21), affects="link",
              help="Power split deviation from 0.5 (0.02 = 52:48). Caps the ER.",
              vmin=0.0, vmax=0.45,
              typical="0.005-0.02 (50.5:49.5 to 52:48) for a good Y branch or MMI. This is the deviation of the POWER fraction from 0.5, so 0.01 means 51:49. At 0.5 all the light is in one arm and the device stops being an interferometer."),
    ParamSpec("y_branch_loss_dB", "Y-branch excess loss", 0.0, "Arm imbalance", "dB",
              sweepable=True, sweep_default=(0.0, 1.0, 21), affects="link",
              help="Excess loss of ONE Y branch. A real thin-film LN Y is "
                   "0.1-0.3 dB; there are two of them, so this is counted "
                   "twice in the power budget. It is common-mode, so it does "
                   "not touch the extinction ratio, the chirp or the "
                   "bandwidth -- only the absolute received power, which is "
                   "what decides whether the eye is noise-limited.",
              vmin=0.0, vmax=2.0,
              typical="0.1-0.3 dB per branch for a well-made thin-film LN Y. Counted twice, once at each end."),
    ParamSpec("ng_imbalance", "Group-index imbalance", 0.0, "Arm imbalance", "-",
              sweepable=True, sweep_default=(0.0, 0.02, 21), affects="link",
              help="Fractional n_g mismatch between the arms (arm 1 gets "
                   "+dn/2, arm 2 -dn/2). This is the ONLY imbalance that can "
                   "change the -3 dB bandwidth, because it is the only one "
                   "that makes the two arms see different walk-off. The other "
                   "four are frequency-flat and move the eye without moving "
                   "the bandwidth. In INTERCONNECT each arm gets its own "
                   "traveling-wave electrode carrying its own optical index.",
              vmin=0.0, vmax=0.02,
              typical="below 0.001 between two arms on the same die. The values above that are there to show the mechanism, not because they are reachable."),

    # ---------------- Eye diagram / time domain ---------------------------
    ParamSpec("bitrate_Gbps", "Bit rate", 100.0, "Eye diagram", "Gb/s",
              sweepable=True, sweep_default=(25.0, 250.0, 19), affects="link",
              help="Symbol rate is this divided by the bits per symbol "
                   "(1 for NRZ, 2 for PAM4)."),
    ParamSpec("mod_format", "Modulation format", "NRZ", "Eye diagram",
              kind="choice", choices=("NRZ", "PAM4"), affects="link"),
    ParamSpec("prbs_order", "PRBS order", 9, "Eye diagram", "-", kind="int",
              affects="link",
              help="Maximal-length LFSR of this order, so the pattern is a "
                   "genuine PRBS-N and the run lengths stress the low-frequency "
                   "response the way a real BERT does."),
    ParamSpec("drive_Vpp_V", "Drive amplitude", 2.0, "Eye diagram", "Vpp",
              sweepable=True, sweep_default=(0.5, 6.0, 23), affects="link",
              help="Peak-to-peak drive swing at the electrode input."),
    ParamSpec("drive_bw_GHz", "Driver bandwidth", 0.0, "Eye diagram", "GHz",
              sweepable=True, sweep_default=(20.0, 150.0, 27), affects="link",
              help="4th-order Bessel low-pass standing in for the driver's own "
                   "response and finite rise time. 0 means auto (0.7 x symbol "
                   "rate), which is the usual design point."),
    ParamSpec("rx_bw_GHz", "Receiver bandwidth", 0.0, "Eye diagram", "GHz",
              sweepable=True, sweep_default=(20.0, 150.0, 27), affects="link",
              help="4th-order Bessel low-pass after the photodiode. 0 means "
                   "auto (0.75 x symbol rate), the usual eye-mask convention."),
    ParamSpec("samples_per_symbol", "Samples per symbol", 32, "Eye diagram", "-",
              kind="int", affects="link"),
    ParamSpec("fibre_km", "Fibre length", 0.0, "Eye diagram", "km",
              sweepable=True, sweep_default=(0.0, 80.0, 17), affects="link",
              help="Standard single-mode fibre after the modulator. Chirp is "
                   "invisible in a back-to-back eye -- it only turns into "
                   "distortion once dispersion converts phase into amplitude, "
                   "so leave this at 0 to see the modulator alone and raise it "
                   "to make V_pi imbalance visible."),
    ParamSpec("fibre_D_ps_nm_km", "Fibre dispersion", 17.0, "Eye diagram",
              "ps/nm/km", affects="link"),
    ParamSpec("eye_noise", "Include receiver noise", True, "Eye diagram",
              kind="bool", affects="link",
              help="Shot noise on the photocurrent plus a thermal term. Turn "
                   "off for a clean look at the modulator's own distortion."),
    ParamSpec("rx_thermal_pA_rtHz", "Receiver noise density", 10.0, "Eye diagram",
              "pA/rtHz", affects="link"),
    ParamSpec("sweep_eye", "Sweep the eye too", False, "Eye diagram", kind="bool",
              affects="link",
              help="Adds the eye metrics to the Sweep tab. Off by default "
                   "because one eye costs a few hundred milliseconds against "
                   "the circuit evaluation's millisecond, so a large sweep goes "
                   "from a second to a minute."),

    # ---------------- Analysis --------------------------------------------
    ParamSpec("norm_mode", "Normalisation", "plateau", "Analysis",
              kind="choice", choices=("plateau", "point"), affects="circuit",
              help="'plateau' averages the low-frequency response over one "
                   "standing-wave period from the lowest measured frequency, so "
                   "the 0 dB reference does not land on a random phase of the "
                   "mismatch ripple (shortened on a short line so it stays "
                   "below 15 % of the bandwidth). 'point' "
                   "anchors on a single frequency (the older behaviour, and the "
                   "usual textbook convention) -- on a mismatched line that makes "
                   "the bandwidth swing by 15 GHz depending on the frequency you "
                   "happen to pick."),
    ParamSpec("f_norm_GHz", "Anchor frequency (point mode)", 1.0, "Analysis", "GHz",
              affects="circuit",
              help="Only used when Normalisation = 'point'. 0 means DC."),
    ParamSpec("f_max_GHz", "Sweep ceiling", 150.0, "Analysis", "GHz",
              affects="circuit"),
    ParamSpec("y_eo_min_dB", "EO S21 axis min", -40.0, "Analysis", "dB", affects="circuit",
              help="Vertical range of the Response tab panels, set like the sweep "
                   "ceiling sets the horizontal one. If min >= max the panel falls "
                   "back to its automatic range."),
    ParamSpec("y_eo_max_dB", "EO S21 axis max", 3.0, "Analysis", "dB", affects="circuit"),
    ParamSpec("y_s11_min_dB", "S11 axis min", -40.0, "Analysis", "dB", affects="circuit"),
    ParamSpec("y_s11_max_dB", "S11 axis max", 0.0, "Analysis", "dB", affects="circuit"),
    ParamSpec("y_s21_min_dB", "Electrical S21 axis min", -20.0, "Analysis", "dB",
              affects="circuit"),
    ParamSpec("y_s21_max_dB", "Electrical S21 axis max", 1.0, "Analysis", "dB",
              affects="circuit"),
    ParamSpec("n_points", "Frequency points", 1000, "Analysis", "-", kind="int",
              affects="circuit"),
    ParamSpec("bw_level_dB", "Bandwidth criterion", -3.0, "Analysis", "dB",
              kind="choice", choices=("-3.0", "-6.0"), affects="circuit",
              help="-3 dB = electrical (EO,e) bandwidth, the usual quote. "
                   "-6 dB on the same electrical trace = optical (EO,o) bandwidth."),
    ParamSpec("f_probe_GHz", "Probe frequency", 67.0, "Analysis", "GHz",
              sweepable=True, sweep_default=(10.0, 150.0, 29), affects="circuit",
              help="The 'EO S21 at f_probe' metric is evaluated here -- useful when "
                   "the -3 dB point runs off the top of the sweep."),

    # ---------------- Touchstone export -----------------------------------
    ParamSpec("ts_format", "Touchstone data format", "DB", "Export",
              kind="choice", choices=("DB", "MA", "RI"), affects="circuit",
              help="DB = dB magnitude + angle in degrees (matches the plots). "
                   "MA = linear magnitude + angle. RI = real + imaginary."),
    ParamSpec("ts_content", "Touchstone content", "S11 + S21 (.s2p)", "Export",
              kind="choice", choices=("S11 + S21 (.s2p)", "S11 + EO S21 (.s2p)", "S11 + S21 + EO S21 (.s3p)"),
              affects="circuit",
              help="S11 + S21: the electrical two-port of the Response tab (S11, S21, "
                   "S12, S22), a standard .s2p like a CST export. S11 + EO S21: a .s2p "
                   "whose port 2 is the optical output, S21 = EO S21 in place of the "
                   "electrical S21; S12 = 0 (unidirectional) and S22 not modelled (0). "
                   "S11 + S21 + EO S21: a .s3p whose port 3 is the optical output, "
                   "S31 = EO S21; S13 = 0, and S23, S32, S33 are not modelled (0)."),
    ParamSpec("ts_normalised", "Export normalised EO S21", True, "Export",
              kind="bool", affects="circuit",
              help="Only used by the exports with EO S21. On: the EO magnitude matches the plot (0 dB at the low-frequency "
                   "reference). Off: the raw transfer function. The header records "
                   "the reference either way, so the two are interconvertible."),

    # ---------------- Lumerical -------------------------------------------
    ParamSpec("lumapi_path", "lumapi directory", r"C:\Program Files\Lumerical\v242\api\python",
              "Lumerical", kind="dirpath", affects="lumerical"),
    ParamSpec("out_dir", "Working / export folder", "", "Lumerical", kind="dirpath",
              affects="lumerical",
              help="Where loss.txt / z0.txt / nm.txt / sim_params.json / the .icp go. "
                   "Defaults to the folder holding the .s2p."),
    ParamSpec("ic_sample_rate_GHz", "Sample rate", 320.0, "Lumerical", "GHz",
              affects="lumerical"),
    ParamSpec("ic_ena_points", "ENA points", 16384, "Lumerical", "-", kind="int",
              affects="lumerical"),
    ParamSpec("ic_hide", "Run INTERCONNECT hidden", False, "Lumerical", kind="bool",
              affects="lumerical"),
    ParamSpec("ic_electrode_model", "Electrode model", "TL line", "Lumerical",
              kind="choice", choices=("TL line", "TW block"), affects="lumerical",
              help="TL line: the scripted transmission-line element validated by Step 0. "
                   "Source, electrode sections, bends and termination are one Compound, "
                   "so INTERCONNECT solves every reflection, the source and termination "
                   "keep their full R+L+C frequency dependence, each arm sees its own n_g "
                   "on the same line, and the voltage across the termination is read "
                   "back (ENA input 2 / eye EYE_2). TW block: the Ansys Traveling Wave "
                   "Electrode, as before (reactances frozen at the probe frequency; "
                   "bends through per-section drive files)."),
    ParamSpec("tl_library_name", "TL line library element", "", "Lumerical", kind="text",
              affects="lumerical",
              help="Name under which a TL line scripted element was saved in the Custom "
                   "library (made once with lumerical/create_tl_element.lsf). Leave empty "
                   "to let the build create the scripted elements itself."),

    # ---- Crosstalk (edited in the Crosstalk window, saved with the session) ----
    ParamSpec("xt_model", "Electrode model", "Single line", "Crosstalk", kind="choice",
              choices=("Single line", "Crosstalk (two lines)", "Crosstalk from s4p"),
              affects="lumerical",
              help="Single line: the device as before, untouched. Crosstalk: two "
                   "adjacent electrodes A (aggressor) and B (victim) of the 200 um pitch "
                   "uniform (non slow-wave) line ONLY, from its own CST crosstalk "
                   "simulations; the sidebar Touchstone file is not used. Crosstalk "
                   "from s4p: any coupled pair from its own 4-port Touchstone file, at "
                   "the simulated length (no length extrapolation)."),
    ParamSpec("xt_L_mm", "Crosstalk electrode length", 14.0, "Crosstalk", "mm",
              affects="lumerical", vmin=0.1, vmax=100.0,
              help="Length of the two coupled 200 um pitch electrodes. Independent of "
                   "the single-line device length."),
    ParamSpec("xs_s4p_path", "Pair Touchstone (.s4p)", "", "Crosstalk", kind="path",
              affects="lumerical",
              help="4-port Touchstone file of the coupled pair, simulated at the device "
                   "length."),
    ParamSpec("xs_L_mm", "Simulated length", 8.75, "Crosstalk", "mm", affects="lumerical",
              vmin=0.1, vmax=100.0,
              help="Length of the line in the .s4p. It is also the device length: the "
                   "pair is used as simulated, without length extrapolation."),
    ParamSpec("xs_port_order", "Port order", "1 A near, 2 A far, 3 B near, 4 B far",
              "Crosstalk", kind="choice",
              choices=("1 A near, 2 A far, 3 B near, 4 B far",
                       "1 A near, 2 B near, 3 A far, 4 B far"), affects="lumerical"),
    ParamSpec("xs_field_dir", "Field monitor folder", "", "Crosstalk", kind="dirpath",
              affects="lumerical",
              help="Optional. Folder with the E-field gap exports of the SAME run as the "
                   ".s4p (e-field_f<f>_<p>_<A|B>.txt). The EO crosstalk is then also "
                   "computed exactly from CST's fields, at the monitor frequencies, with "
                   "the device's source and termination (xtalk_fields.py)."),
    ParamSpec("xs_variant", "Equivalent line for EO / INTERCONNECT",
              "Ze = Zo (forward waves)", "Crosstalk", kind="choice",
              choices=("Ze = Zo (forward waves)", "exact terminals"), affects="lumerical",
              help="Exact terminals: reproduces the .s4p exactly (NEXT included), but a "
                   "NEXT that is not two-mode physics becomes an impedance split that "
                   "overstates the EO crosstalk. Ze = Zo: same even/odd propagation, "
                   "mean impedance; FEXT kept, NEXT not. Against CST's fields (5 mm): "
                   "30 GHz -56 dB true, -52 Ze = Zo, -33 exact; 60 GHz -38 true, -42 "
                   "Ze = Zo, -36 exact. Over 10-80 GHz Ze = Zo is off by -7..+12 dB."),
]

BY_KEY: dict[str, ParamSpec] = {p.key: p for p in PARAMS}

GROUPS: list[str] = []
for _p in PARAMS:
    if _p.group not in GROUPS:
        GROUPS.append(_p.group)

SWEEPABLE: list[ParamSpec] = [p for p in PARAMS if p.sweepable]


def defaults() -> dict:
    """A fresh parameter dictionary with every registry default applied."""
    return {p.key: p.default for p in PARAMS}


def coerce(key: str, raw: Any) -> Any:
    """Turn a GUI/CLI string into the type the physics layer expects."""
    spec = BY_KEY[key]
    if spec.kind == "float":
        return float(raw)
    if spec.kind == "int":
        return int(float(raw))
    if spec.kind == "bool":
        if isinstance(raw, str):
            return raw.strip().lower() in ("1", "true", "yes", "on")
        return bool(raw)
    if spec.kind == "choice" and spec.key == "bw_level_dB":
        return float(raw)
    return raw


def normalise(params: dict) -> dict:
    """Coerce every known key of *params*, filling in missing ones."""
    out = defaults()
    for k, v in params.items():
        if k in BY_KEY:
            try:
                out[k] = coerce(k, v)
            except (TypeError, ValueError):
                pass
        else:
            out[k] = v
    return out
