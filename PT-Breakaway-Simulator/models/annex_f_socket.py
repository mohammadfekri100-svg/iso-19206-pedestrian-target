"""Physics-based Annex F 6-magnet breakaway socket model (Steel-plate Method of Images)."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class BreakawaySpec:
    num_magnets: int = 6
    br_tesla: float = 1.45              # N52 remanence [T]
    magnet_radius_mm: float = 10.0      # D = 20 mm (upgraded from 15 mm for accel stability)
    magnet_height_mm: float = 8.0
    pitch_circle_radius_mm: float = 45.0
    pivot_radius_mm: float = 65.0       # Outer flange rocking edge radius
    residual_air_gap_mm: float = 0.25   # Protective PTFE film / coating gap
    flux_efficiency: float = 0.78       # Steel saturation & leakage factor (calibrate with load cell)
    friction_coeff: float = 0.25        # Steel-to-PTFE/steel interface
    pin_taper_deg: float = 35.0         # Tapered dowel pin angle (prevents jamming)
    dummy_mass_kg: float = 6.0
    dummy_cog_height_m: float = 0.90
    carrier_max_accel_mps2: float = 2.5
    safety_factor_dyn: float = 1.5
    max_impact_lat_force_n: float = 80.0


def axial_field_steel_plate_tesla(spec: BreakawaySpec, gap_mm: float | None = None) -> float:
    """On-axis flux density at steel strike plate using Method of Images (h_eff = 2h, gap = 2g)."""
    g = spec.residual_air_gap_mm if gap_mm is None else gap_mm
    r = spec.magnet_radius_mm
    h = spec.magnet_height_mm
    # Image magnet sits at distance 2g behind the interface; superposition doubles field at g -> 0
    term1 = (h + g) / math.sqrt(r**2 + (h + g)**2)
    term2 = g / math.sqrt(r**2 + g**2)
    return spec.br_tesla * (term1 - term2)


def total_pull_force_n(spec: BreakawaySpec, gap_mm: float | None = None) -> float:
    b = axial_field_steel_plate_tesla(spec, gap_mm)
    area_m2 = math.pi * (spec.magnet_radius_mm * 1e-3) ** 2
    mu_0 = 4e-7 * math.pi
    f_single = (b**2 * area_m2 / (2.0 * mu_0)) * spec.flux_efficiency
    return spec.num_magnets * f_single


def tapered_shear_release_n(spec: BreakawaySpec, gap_mm: float | None = None) -> float:
    f_pull = total_pull_force_n(spec, gap_mm)
    alpha = math.radians(spec.pin_taper_deg)
    mu = spec.friction_coeff
    denom = max(1.0 - mu * math.tan(alpha), 0.15)
    return f_pull * (mu + math.tan(alpha)) / denom


def overturning_analysis(spec: BreakawaySpec, gap_mm: float | None = None) -> dict:
    f_pull = total_pull_force_n(spec, gap_mm)
    m_tip = f_pull * (spec.pivot_radius_mm * 1e-3)
    f_lat_break = m_tip / spec.dummy_cog_height_m
    m_accel = spec.dummy_mass_kg * spec.carrier_max_accel_mps2 * spec.dummy_cog_height_m
    m_req = m_accel * spec.safety_factor_dyn
    return {
        "total_pull_n": round(f_pull, 2),
        "shear_release_n": round(tapered_shear_release_n(spec, gap_mm), 2),
        "overturning_moment_nm": round(m_tip, 2),
        "required_accel_moment_nm": round(m_req, 2),
        "lateral_break_force_at_cog_n": round(f_lat_break, 2),
        "accel_stability_pass": m_tip >= m_req,
        "impact_release_pass": f_lat_break <= spec.max_impact_lat_force_n,
    }
