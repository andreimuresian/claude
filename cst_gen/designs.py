"""Registry of the designs the generator can build."""
import importlib

NAMES = ["trail", "yue2024", "mzm4", "mzm4c", "mzm4r", "mzm4f", "mzm4s", "mzm5", "mzm5p", "mzm6p", "mzm6b", "joint1_fused_pads", "joint2_wire_single", "joint3_wire_double", "joint4_wire_vee", "joint5_ribbon", "joint6_flip_contact", "joint7_flip_pillar", "joint8_flip_pillar_1cap", "joint9_flip_pillar_2caps", "flip1_pillar"]


def get(name):
    if name not in NAMES:
        raise SystemExit(f"unknown design '{name}'. Choose from: {', '.join(NAMES)}")
    return importlib.import_module(f"design_{name}")
