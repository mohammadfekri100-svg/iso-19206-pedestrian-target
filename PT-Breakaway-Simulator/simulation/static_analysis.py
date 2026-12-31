"""Static breakaway margin and carrier slip check."""

from config import SocketConfig
from models.annex_f_socket import nominal_pull_force_n


def evaluate_static_release(cfg: SocketConfig, shear_ratio: float = 0.35) -> dict:
    f_pull = nominal_pull_force_n(cfg)
    f_shear = f_pull * shear_ratio
    f_fric = cfg.carrier_mass_kg * cfg.gravity_mps2 * cfg.friction_coeff
    return {
        "nominal_pull_n": round(f_pull, 2),
        "estimated_shear_n": round(f_shear, 2),
        "carrier_friction_n": round(f_fric, 2),
        "target_breakaway_n": cfg.target_breakaway_force_n,
    }
