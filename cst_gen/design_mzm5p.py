"""
Design 'mzm5p': line 6IS0001-D1 (= mzm5, flat GSG with stepped tees) with its GSG input and
output pads, as on the layout:

  signal pad PAD_WS x PAD_L, ground pads PAD_WG x PAD_L, PAD_GAP between them;
  linear tapers TAP_L long from the pads to the line (signal PAD_WS -> WS,
  ground inner edge PAD_WS/2+PAD_GAP -> GE, outer edge -> GE+WG).

z: input pad -TAP_L-PAD_L .. -TAP_L, taper -TAP_L .. 0, line 0 .. EL_L, then the mirror image.
Ports: lumped, signal pad top -> PEC bridge joining both ground pads (as a GSG probe), at
P_OFF inside the pads' outer edge.
Oxide over the pads (PAD_OX = 1): opened over a rectangle covering pads and tapers plus the
M_OX margin, as over the line. PAD_OX = 0: the cladding stays around the gold.

Edit PARAMS below (or use --set NAME=EXPR). Lengths in mm.
"""
import model
import settings as ST
import design_mzm5 as _b
from expr import evaluate_all
from model import brick, mirror_copy_y, insert, add, _f
from design_mzm4 import extrude_rib, repeat_united, subtract, mesh_steps

NAME = "mzm5p"
C = "component1"
FIXED_SETTINGS = False

PARAMS = dict(_b.PARAMS)
PARAMS.update({
    "PAD_L":   ("80/1000",   "pad length (z)"),
    "PAD_WS":  ("80/1000",   "signal pad width (y)"),
    "PAD_WG":  ("200/1000",  "ground pad width (y)"),
    "PAD_GAP": ("50/1000",   "signal pad to ground pad gap"),
    "TAP_L":   ("50/1000",   "taper length, pad -> line"),
    "CHIP_E":  ("20/1000",   "chip beyond the pads' outer edge (z)"),
    "P_OFF":   ("0",         "port plane inside the pads' outer edge (0 = at the edge)"),
    "PAD_OX":  ("1",         "1 = oxide opened over pads + tapers (+ M_OX); 0 = cladding kept around the gold"),
    "Z_IN":    ("-(TAP_L+PAD_L)", "pads' outer edge, input side (z)"),
    "Z_CH":    ("Z_IN-CHIP_E", "chip start (z)"),
    "Z_MID":   ("EL_L/2",    "centre of the device (mirror plane)"),
    "DEV_W":   ("0.8",       "chip width (y)"),
})


SIM = dict(_b.SIM)


def _mirror_z(solid):
    """Mirror copy about z = Z_MID (output side = image of the input side)."""
    return (f"transform: mirror {C}:{solid}", f'''With Transform
     .Reset
     .Name "{C}:{solid}"
     .Origin "Free"
     .Center "0", "0", "Z_MID"
     .PlaneNormal "0", "0", "1"
     .MultipleObjects "True"
     .GroupObjects "False"
     .Repetitions "1"
     .MultipleSelection "False"
     .Destination ""
     .Material ""
     .AutoDestination "True"
     .Transform "Shape", "Mirror"
End With''')


def extrude_yz(name, mat, pts, height):
    """Convex profile in (y, z), extruded along +x from x = 0 by `height`."""
    body = "\n".join([f'     .Point "{pts[0][0]}", "{pts[0][1]}"'] +
                     [f'     .LineTo "{u}", "{w}"' for u, w in pts[1:] + [pts[0]]])
    return (f"define extrude: {C}:{name}", f'''With Extrude
     .Reset
     .Name "{name}"
     .Component "{C}"
     .Material "{mat}"
     .Mode "Pointlist"
     .Height "{height}"
     .Twist "0.0"
     .Taper "0.0"
     .Origin "0.0", "0.0", "0.0"
     .Uvector "0.0", "1.0", "0.0"
     .Vvector "0.0", "0.0", "1.0"
{body}
     .Create
End With''')


def pads():
    """Input pads + tapers, mirrored to the output, united with the line electrodes."""
    mt = ("0", "MTX")
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    return [
        brick("PAD S", "Gold", mt, ("-PAD_WS/2", "PAD_WS/2"), ("Z_IN", "-TAP_L")),
        extrude_yz("TAP S", "Gold", [("-PAD_WS/2", "-TAP_L"), ("PAD_WS/2", "-TAP_L"),
                                     ("WS/2", "0"), ("-WS/2", "0")], "MTX"),
        add("PAD S", "TAP S"),
        brick("PAD G", "Gold", mt, (gi, go), ("Z_IN", "-TAP_L")),
        extrude_yz("TAP G", "Gold", [(gi, "-TAP_L"), (go, "-TAP_L"), ("GE+WG", "0"), ("GE", "0")], "MTX"),
        add("PAD G", "TAP G"),
        _mirror_z("PAD S"), _mirror_z("PAD G"),                                     # -> PAD S_1, PAD G_1
        add("EL WS", "PAD S"), add("EL WS", "PAD S_1"),
        add("EL WG", "PAD G"), add("EL WG", "PAD G_1"),
    ]


def build_history(params, sim, profile="normal"):
    v = evaluate_all(params)
    prof = ST.profile(profile)
    zr = ("0", "EL_L")
    zc = ("Z_CH", "EL_L-Z_CH")                       # chip (dielectrics)
    yw = ("-DEV_W/2", "DEV_W/2")
    mt = ("0", "MTX")
    yo = "PAD_WS/2+PAD_GAP+PAD_WG+M_OX"
    H = [model.UNITS, ("new component: component1", f'Component.New "{C}"'),
         model.MAT_SILICON, model.MAT_SIO2, model.MAT_LN, model.MAT_GOLD]
    H += [
        brick("SI", "Silicon (lossy)", ("-SI_H-BOX_H-SLAB_H", "-BOX_H-SLAB_H"), yw, ("Z_CH-L_OFF", "EL_L-Z_CH+L_OFF")),
        brick("SIO2 BOX", "SIO2", ("-BOX_H-SLAB_H", "-SLAB_H"), yw, zc),
        brick("SLAB", "LN", ("-SLAB_H", "0"), yw, zc),
        brick("SIO2 CLAD", "SIO2", ("0", "CLAD_H"), yw, zc),
        brick("OX OPEN", "Vacuum", ("0", "CLAD_H"), ("-GE-WG-M_OX", "GE+WG+M_OX"), zr),
        subtract("SIO2 CLAD", "OX OPEN"),
    ]
    if v["PAD_OX"] >= 0.5:
        H += [brick("OX PAD", "Vacuum", ("0", "CLAD_H"), (f"-({yo})", yo), ("Z_IN-M_OX", "0")),
              _mirror_z("OX PAD"),                                                  # -> OX PAD_1
              subtract("SIO2 CLAD", "OX PAD"), subtract("SIO2 CLAD", "OX PAD_1")]
    H += [
        extrude_rib("RIB"), mirror_copy_y("RIB"),                                  # line only: 0..EL_L
        brick("SIO2 CAP", "SIO2", ("0", "CAP_H"), ("YC-CAP_W/2", "YC+CAP_W/2"), zr),
        mirror_copy_y("SIO2 CAP"),
        insert("SIO2 CAP", "RIB"), insert("SIO2 CAP_1", "RIB_1"),
        brick("EL WS", "Gold", mt, ("-WS/2", "WS/2"), zr),
        brick("EL WG", "Gold", mt, ("GE", "GE+WG"), zr),
    ] + pads() + [
        mirror_copy_y("EL WG"),                                                    # -> EL WG_1 (with pads)
    ]
    if v["PAD_OX"] < 0.5:
        H += [insert("SIO2 CLAD", "EL WS"), insert("SIO2 CLAD", "EL WG"), insert("SIO2 CLAD", "EL WG_1")]
    if v["TEE_ON"] >= 0.5:
        H += _b.tee_aperture() + [
            repeat_united("TEE"),
            mirror_copy_y("TEE"),
            subtract("EL WG", "TEE"), subtract("EL WG_1", "TEE_1"),
        ]
    top = "MTX"
    gi, go = "PAD_WS/2+PAD_GAP", "PAD_WS/2+PAD_GAP+PAD_WG"
    zp1 = "Z_IN+P_OFF"
    H += [
        brick("PEC BRIDGE LAT", "PEC", (top, f"{top}+BR_H"), (gi, go), (zp1, zp1)),
        mirror_copy_y("PEC BRIDGE LAT"),
        brick("PEC BRIDGE CENTRAL", "PEC", (f"{top}+PORT_H", f"{top}+BR_H"), (f"-({gi})", gi), (zp1, zp1)),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT"),
        add("PEC BRIDGE CENTRAL", "PEC BRIDGE LAT_1"),
        _mirror_z("PEC BRIDGE CENTRAL"),                                           # -> PEC BRIDGE CENTRAL_1
        ("define frequency range", f'Solver.FrequencyRange "{_f(sim["F_MIN"])}", "{_f(prof.get("fmax", sim["F_MAX"]))}"'),
        brick("PORT RECT", "Vacuum", (top, f"{top}+PORT_H"), ("-PAD_WS/2", "PAD_WS/2"), (zp1, zp1)),
        _mirror_z("PORT RECT"),                                                    # -> PORT RECT_1
        ST.boundaries("open" if v["BOT_OPEN"] >= 0.5 else sim.get("XMIN_BOUNDARY", "electric"),
                      "magnetic" if v["SYM_Y"] >= 0.5 else "none"),
        model.clear_picks(),
        ST.mesh_global(prof),
        ST.background(v["AIR_X"]),
    ]
    H += [
        brick("MESH GAP", "Vacuum", ("-SLAB_H", "MTX"), ("YC-GAP/2", "YC+GAP/2"), zr),
        mirror_copy_y("MESH GAP"),
        ("create group: meshgroup1", 'Group.Add "meshgroup1", "mesh"'),
        ST.local_mesh("meshgroup1", mesh_steps(v, prof)),
        ('add items to group: "meshgroup1"',
         f'Group.AddItem "solid${C}:MESH GAP", "meshgroup1"\nGroup.AddItem "solid${C}:MESH GAP_1", "meshgroup1"'),
        ('add items to group: "Excluded from Simulation"',
         f'Group.AddItem "solid${C}:MESH GAP", "Excluded from Simulation"\n'
         f'Group.AddItem "solid${C}:MESH GAP_1", "Excluded from Simulation"'),
    ]
    if v["MESH_FINE"] >= 0.5:
        H += _b.fine_mesh(v)
    z1 = v["Z_IN"] + v["P_OFF"]
    z2 = v["EL_L"] - z1
    xa, xb = v["MTX"], v["MTX"] + v["PORT_H"]
    H += model.discrete_face_port(1, "PORT RECT", (xa, 0.0, z1), (xb, 0.0, z1))
    H += model.discrete_face_port(2, "PORT RECT_1", (xa, 0.0, z2), (xb, 0.0, z2))
    H += [ST.solver_td(prof), model.SOLVER_ACCEL, ("change solver type", 'ChangeSolverType "HF Time Domain"')]
    return H


def expected_solids(params):
    return _b.expected_solids(params)


critical_gaps = _b.critical_gaps
line_footprint = _b.line_footprint


def design_checks(v, R):
    p = _b.design_checks(dict(v, DEV_W=v["DEV_W"]), R)
    if v["PAD_WS"] / 2 + v["PAD_GAP"] + v["PAD_WG"] + v["M_OX"] >= v["DEV_W"] / 2:
        p.append("design: pads + oxide margin extend beyond the chip (DEV_W)")
    if v["PAD_WS"] < v["WS"] or v["PAD_WS"] / 2 + v["PAD_GAP"] < v["GE"]:
        p.append("design: tapers must widen from the line to the pads")
    if not (0 <= v["P_OFF"] < v["PAD_L"]):
        p.append("design: P_OFF must lie inside the pad (0 <= P_OFF < PAD_L)")
    if v["CHIP_E"] < 0:
        p.append("design: CHIP_E < 0")
    return p
