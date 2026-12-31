"""Configuration parameters for Annex F magnetic breakaway socket (v03 baseline)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SocketConfig:
    num_magnets: int = 6
    magnet_grade: str = "N52"
    magnet_radius_mm: float = 6.0
    magnet_height_mm: float = 5.0
    pitch_circle_radius_mm: float = 28.0
    dowel_pin_count: int = 2
    dowel_pin_diameter_mm: float = 6.0
    residual_air_gap_mm: float = 0.25
    target_breakaway_force_n: float = 220.0
    carrier_mass_kg: float = 16.0
    friction_coeff: float = 0.55
    gravity_mps2: float = 9.81
