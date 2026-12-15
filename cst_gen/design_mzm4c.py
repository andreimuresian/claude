"""
Design 'mzm4c': mzm4 (with trenches) + convergence refinement (MESH_FINE = 1).
Same geometry; finer mesh only at the gap-facing gold edges (0.2 um) and at every
window/opening edge along z (2 um). Compare its n, Z, loss with M4_trench.
"""
from design_mzm4 import *          # noqa: F401,F403  (geometry, checks, history)
import design_mzm4 as _b

NAME = "mzm4c"
PARAMS = dict(_b.PARAMS)
PARAMS["MESH_FINE"] = ("1", _b.PARAMS["MESH_FINE"][1])
SIM = dict(_b.SIM)
