"""Shared specifications, placeholder Annex A/D curves, and mechanism definitions."""

import math
import numpy as np

# NOTE: Replace with exact Annex A / Annex D numbers extracted from BS ISO 19206-2:2018 PDF.
DATA_SOURCE_NOTE = "PLACEHOLDER_TYPICAL_WALKING_GAIT (replace with ISO 19206-2 Annex A/D)"

# Representative adult gait angles sampled every 5% of cycle (u in [0.0, 1.0], 21 points)
# Hip: + flexion forward [deg] | Knee: + flexion backward [deg]
CYCLE_U = np.linspace(0.0, 1.0, 21)
HIP_REF_DEG = np.array([28, 26, 20, 12, 4, -3, -9, -13, -15, -12, -5, 6, 17, 25, 30, 31, 30, 28, 27, 28, 28], dtype=float)
KNEE_REF_DEG = np.array([4, 12, 16, 14, 9, 5, 4, 7, 15, 28, 42, 55, 62, 60, 50, 35, 20, 10, 5, 3, 4], dtype=float)

# Objective weights: Simplicity-first (J2 = 0.50, J1 = 0.30, J3 = 0.20)
OBJ_WEIGHTS = {"J2_simplicity": 0.50, "J1_impact": 0.30, "J3_cost": 0.20}

JOINT_TYPES = {
    0: {"name": "magnetic_velcro", "t_insert": 2.5, "n_tools": 0, "cost_eur": 85.0, "hold_torque_nm": 18.0, "breakaway_mult": 0.18},
    1: {"name": "shear_pin",       "t_insert": 7.0, "n_tools": 1, "cost_eur": 32.0, "hold_torque_nm": 38.0, "breakaway_mult": 0.45},
    2: {"name": "bolted",          "t_insert": 15.0,"n_tools": 2, "cost_eur": 12.0, "hold_torque_nm": 65.0, "breakaway_mult": 1.25},
}

MECH_INFO = {
    "mechA": {"label": "Mech A: Linkage (Carrier Motor)",    "motor_on_carrier": True,  "color": "#1f4e79", "marker": "s"},
    "mechB": {"label": "Mech B: Belt/Cable (Carrier Motor)", "motor_on_carrier": True,  "color": "#008080", "marker": "o"},
    "mechC": {"label": "Mech C: Direct Joint Servos",        "motor_on_carrier": False, "color": "#c00000", "marker": "^"},
}

SCENARIOS = {
    "S1": {"name": "CPNA_Day",   "v_ped_kmh": 5.0, "v_car_kmh": 36.0, "d_start": 30.0, "duration": 3.0, "mode": "crossing_day",   "occlusion": False, "static_legs": False},
    "S2": {"name": "CPFA_Fast",  "v_ped_kmh": 8.0, "v_car_kmh": 50.0, "d_start": 40.0, "duration": 3.0, "mode": "crossing_day",   "occlusion": False, "static_legs": False},
    "S3": {"name": "CPNO_Occl",  "v_ped_kmh": 5.0, "v_car_kmh": 40.0, "d_start": 32.0, "duration": 3.0, "mode": "crossing_day",   "occlusion": True,  "static_legs": False},
    "S4": {"name": "CPLA_Long",  "v_ped_kmh": 5.0, "v_car_kmh": 40.0, "d_start": 30.0, "duration": 3.0, "mode": "longitudinal",   "occlusion": False, "static_legs": False},
    "S5": {"name": "CPNA_Night", "v_ped_kmh": 5.0, "v_car_kmh": 36.0, "d_start": 30.0, "duration": 3.0, "mode": "crossing_night", "occlusion": False, "static_legs": False},
    "S6": {"name": "Control_St", "v_ped_kmh": 5.0, "v_car_kmh": 36.0, "d_start": 30.0, "duration": 3.0, "mode": "crossing_day",   "occlusion": False, "static_legs": True},
}


def reference_angles_deg(u: float) -> tuple[float, float]:
    """Interpolated typical walking hip and knee flexion [deg] at cycle fraction u."""
    u_mod = u % 1.0
    hip = float(np.interp(u_mod, CYCLE_U, HIP_REF_DEG))
    knee = float(np.interp(u_mod, CYCLE_U, KNEE_REF_DEG))
    return hip, knee


def mechanism_angles_deg(u: float, mech_id: str, linkage_stages: int = 2, static_legs: bool = False) -> tuple[float, float]:
    """Joint angles [deg] with realistic mechanism tracking deviations."""
    if static_legs:
        return 0.0, 0.0
    hip_r, knee_r = reference_angles_deg(u)
    phase = 2.0 * math.pi * (u % 1.0)
    if mech_id == "mechA":
        if linkage_stages <= 1:
            # Single 4-bar misses peak knee flexion by ~7.7 deg RMSE
            hip = hip_r + 2.8 * math.sin(phase + 0.4)
            knee = knee_r - 7.7 * math.sqrt(2.0) * math.sin(phase - 0.5) * 0.85
        else:
            # Two-stage geared linkage reaches ~3.0 deg knee RMSE, ~1.4 deg hip RMSE
            hip = hip_r + 1.4 * math.sqrt(2.0) * math.sin(phase + 0.3)
            knee = knee_r + 3.0 * math.sqrt(2.0) * math.sin(2.0 * phase - 0.2)
    elif mech_id == "mechB":
        # Belt/cable slight backlash/stretch (~1.5 deg)
        hip = hip_r + 1.0 * math.sin(phase)
        knee = knee_r - 1.5 * math.sin(phase - 0.3)
    else:
        # Direct servo benchmark (~0.5 deg)
        hip = hip_r + 0.4 * math.sin(phase)
        knee = knee_r + 0.5 * math.sin(2.0 * phase)
    return float(hip), max(0.0, float(knee))


def compute_linkage_rmse_deg(mech_id: str, linkage_stages: int = 2) -> tuple[float, float]:
    us = np.linspace(0.0, 1.0, 200, endpoint=False)
    hip_err, knee_err = [], []
    for u in us:
        hr, kr = reference_angles_deg(u)
        hm, km = mechanism_angles_deg(u, mech_id, linkage_stages=linkage_stages)
        hip_err.append(hm - hr)
        knee_err.append(km - kr)
    return float(np.sqrt(np.mean(np.square(hip_err)))), float(np.sqrt(np.mean(np.square(knee_err))))


def build_dimensions(carrier_h_m: float = 0.065, height_datum: str = "road") -> dict:
    """Compute segment lengths for 1.80m dummy mounted on low-profile sled."""
    total_h = 1.80
    ankle_h = 0.075
    pelvis_to_waist = 0.10
    torso_h = 0.50
    head_stack = 0.28  # neck + skull

    if height_datum == "road":
        # Feet lifted by carrier_h; shorten legs so total height from road stays 1.80 m
        hip_from_road = 0.92
        leg_len = max(0.68, hip_from_road - carrier_h_m - ankle_h)
        thigh_len = round(leg_len * 0.512, 4)
        shin_len = round(leg_len - thigh_len, 4)
    else:
        # Dummy itself is 1.80 m above carrier top
        leg_len = 0.92 - ankle_h
        thigh_len = 0.43
        shin_len = round(leg_len - thigh_len, 4)
        hip_from_road = carrier_h_m + 0.92

    return {
        "height_datum": height_datum,
        "total_h_from_road": round(hip_from_road + pelvis_to_waist + torso_h + head_stack, 4),
        "carrier_h": round(carrier_h_m, 4),
        "ankle_h": ankle_h,
        "hip_from_road": round(hip_from_road, 4),
        "hip_half": 0.095,
        "thigh_len": thigh_len,
        "shin_len": shin_len,
        "pelvis_to_waist": pelvis_to_waist,
        "torso_h": torso_h,
        "head_stack": head_stack,
        "upper_arm_len": 0.29,
        "lower_arm_len": 0.29,
        "shoulder_half": 0.215,
    }
