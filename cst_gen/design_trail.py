"""Design 'trail': the verified T-rail CPW (your CST project), parameters in params.py.
It keeps its original mesh/solver blocks; the accuracy profile does not change it."""
import model
import params as P
from check import bbox, pieces

NAME = "trail"
PARAMS = P.PARAMS
SIM = P.SIM
FIXED_SETTINGS = True          # profile ignored: blocks copied from the verified project


def build_history(params, sim, profile="normal"):
    return model.build_history(params, sim)


def expected_solids(params):
    return model.expected_solids(params)


def critical_gaps(v):
    """(label, axis, u0, u1): gaps whose cell count matters (axis 0=x, 1=y, 2=z)."""
    y0 = -v["BEND_RADIUS"] + v["WS"] / 2
    return [("signal-ground gap", 1, y0, y0 + v["GAP"])]


def line_footprint(v):
    """Lateral span (mm) between the outer edges of the two gaps."""
    return v["WS"] + 2 * v["GAP"]


def design_checks(v, R):
    problems = []
    for p in R.ports:
        if p.get("wg"):
            continue
        rect = "component1:PORT RECT" + ("" if p["n"] == "1" else "_1")
        if rect not in R.S:
            continue
        b = bbox(pieces(R.S[rect]))
        e1 = [b[0], (b[2] + b[3]) / 2, b[4]]
        e2 = [b[1], (b[2] + b[3]) / 2, b[4]]
        if max(abs(x - y) for x, y in zip(e1 + e2, p["p1"] + p["p2"])) > 1e-9:
            problems.append(f"port {p['n']} points {p['p1']}->{p['p2']} not on PORT RECT edges {e1}->{e2}")
    if v["W1"] + v["W2"] >= v["WG"]:
        problems.append("design: W1 + W2 >= WG (notch cuts through the ground)")
    if max(v["L1"], v["L2"]) >= v["PITCH"]:
        problems.append("design: L1 or L2 >= PITCH (notches merge)")
    if v["CAP_W"] > v["GAP"]:
        problems.append("design: CAP_W > GAP (cap overlaps electrodes)")
    last = v["PITCH"] / 2 + round(v["N_CELL"]) * v["PITCH"] + v["L2"] / 2
    if last > v["EL_L"]:
        problems.append(f"design: last notch ends at z = {last:.4f} mm > EL_L")
    if v["EL_L"] > v["DEV_L"]:
        problems.append("design: EL_L > DEV_L (electrodes longer than the chip)")
    edge = v["BEND_RADIUS"] + v["WS"] / 2 + v["GAP"] + v["WG"]
    if edge > v["DEV_W"] / 2:
        problems.append("design: electrodes extend beyond DEV_W/2")
    return problems
