"""Annex F 6-magnet breakaway socket model."""

import math
from config import SocketConfig


def magnet_ring_coordinates_mm(cfg: SocketConfig) -> list[tuple[float, float]]:
    return [
        (
            cfg.pitch_circle_radius_mm * math.cos(2 * math.pi * i / cfg.num_magnets),
            cfg.pitch_circle_radius_mm * math.sin(2 * math.pi * i / cfg.num_magnets),
        )
        for i in range(cfg.num_magnets)
    ]


def nominal_pull_force_n(cfg: SocketConfig, br_tesla: float = 1.45) -> float:
    area_m2 = math.pi * (cfg.magnet_radius_mm * 1e-3) ** 2
    mu_0 = 4e-7 * math.pi
    gap_m = max(cfg.residual_air_gap_mm * 1e-3, 1e-4)
    # Simplified dipole/pole approximation scaled for engineering sweep
    single_n = (br_tesla ** 2) * area_m2 / (2 * mu_0) * (cfg.magnet_height_mm / (cfg.magnet_height_mm + gap_m * 1e3))
    return cfg.num_magnets * single_n
