"""
Normative specifications aligned with BS ISO 19206-2:2018:
- Clause 5.3/5.4/5.5: 60 km/h impact safety, hand-tool repairability, -5..+40 C
- Clause 5.6.1 & Annex A (Table A.1): Adult dimensions and 85 deg (5 deg forward lean) posture
- Annex B.2.1: Long-sleeved black t-shirt, blue jeans, black hair, non-reflective skin
- Annex D (Clause D.1/D.2): Hip-only preferred articulation & knee/ankle velocity corridor check
"""

import math
import numpy as np

DATA_SOURCE_NOTE = "BS ISO 19206-2:2018 Normative Table A.1, Clause 5.3 (60 km/h), Annex B.2.1, Clause D.1/D.2"

ANNEX_A_ADULT = {
    "body_height_m": 1.800,
    "h_point_height_m": 0.923,
    "heel_to_heel_long_m": 0.315,
    "heel_to_heel_lat_m": 0.147,
    "shoulder_height_m": 1.500,
    "shoulder_width_m": 0.500,
    "head_height_m": 0.260,
    "head_width_m": 0.170,
    "torso_depth_m": 0.235,
    "torso_angle_deg": 85.0,
    "torso_lean_deg": 5.0,
    "upper_arm_right_deg": 60.0,
    "upper_arm_left_deg": 110.0,
}

CYCLE_U = np.linspace(0.0, 1.0, 21)
HIP_REF_DEG = np.array([28, 26, 20, 12, 4, -3, -9, -13, -15, -12, -5, 6, 17, 25, 30, 31, 30, 28, 27, 28, 28], dtype=float)
KNEE_REF_DEG = np.array([4, 12, 16, 14, 9, 5, 4, 7, 15, 28, 42, 55, 62, 60, 50, 35, 20, 10, 5, 3, 4], dtype=float)

OBJ_WEIGHTS = {"J2_simplicity": 0.50, "J1_impact": 0.30, "J3_cost": 0.20}

JOINT_TYPES = {
    0: {"name": "magnetic_velcro", "t_insert": 2.5, "n_tools": 0, "cost_eur": 85.0, "hold_torque_nm": 18.0, "breakaway_mult": 0.18},
    1: {"name": "shear_pin",       "t_insert": 7.0, "n_tools": 1, "cost_eur": 32.0, "hold_torque_nm": 38.0, "breakaway_mult": 0.45},
    2: {"name": "bolted",          "t_insert": 15.0,"n_tools": 2, "cost_eur": 12.0, "hold_torque_nm": 65.0, "breakaway_mult": 1.25},
}

MECH_INFO = {
    "mechA_hip": {"label": "Mech A0: Hip-Only Linkage (ISO D.1 Pref.)", "motor_on_carrier": True,  "color": "#2ca02c", "marker": "D"},
    "mechA":     {"label": "Mech A: 2-Stage Hip+Knee Linkage",          "motor_on_carrier": True,  "color": "#1f4e79", "marker": "s"},
    "mechB":     {"label": "Mech B: Belt/Cable (Carrier Motor)",        "motor_on_carrier": True,  "color": "#008080", "marker": "o"},
    "mechC":     {"label": "Mech C: Direct Joint Servos",               "motor_on_carrier": False, "color": "#c00000", "marker": "^"},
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
    u_mod = u % 1.0
    return float(np.interp(u_mod, CYCLE_U, HIP_REF_DEG)), float(np.interp(u_mod, CYCLE_U, KNEE_REF_DEG))


def mechanism_angles_deg(u: float, mech_id: str, linkage_stages: int = 2, static_legs: bool = False) -> tuple[float, float]:
    if static_legs:
        return 0.0, 0.0
    hip_r, knee_r = reference_angles_deg(u)
    phase = 2.0 * math.pi * (u % 1.0)
    if mech_id == "mechA_hip":
        hip = 6.5 + 26.0 * math.cos(phase + 0.15)
        knee = 8.0
        return float(hip), float(knee)
    if mech_id == "mechA":
        if linkage_stages <= 1:
            hip = hip_r + 2.8 * math.sin(phase + 0.4)
            knee = knee_r - 7.7 * math.sqrt(2.0) * math.sin(phase - 0.5) * 0.85
        else:
            hip = hip_r + 1.4 * math.sqrt(2.0) * math.sin(phase + 0.3)
            knee = knee_r + 3.0 * math.sqrt(2.0) * math.sin(2.0 * phase - 0.2)
    elif mech_id == "mechB":
        hip = hip_r + 1.0 * math.sin(phase)
        knee = knee_r - 1.5 * math.sin(phase - 0.3)
    else:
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


def compute_annex_d_velocity_rmse(mech_id: str, v_ped_kmh: float = 5.0, linkage_stages: int = 2) -> dict:
    v0 = v_ped_kmh / 3.6
    stride_m = 1.30 if v_ped_kmh <= 6.0 else 1.65
    period_s = stride_m / v0
    lt, ls = 0.430, 0.418
    n = 200
    us = np.linspace(0.0, 1.0, n, endpoint=False)
    dt = period_s / n

    def traj_vel(is_ref: bool):
        xk, xa = np.zeros(n), np.zeros(n)
        for i, u in enumerate(us):
            h, k = reference_angles_deg(u) if is_ref else mechanism_angles_deg(u, mech_id, linkage_stages=linkage_stages)
            hr, kr = math.radians(h), math.radians(k)
            xk[i] = lt * math.sin(hr)
            xa[i] = xk[i] + ls * math.sin(hr - kr)
        vk = v0 + np.gradient(xk, dt, edge_order=2)
        va = v0 + np.gradient(xa, dt, edge_order=2)
        return vk, va

    vk_ref, va_ref = traj_vel(True)
    vk_m, va_m = traj_vel(False)
    vk_rmse = float(np.sqrt(np.mean((vk_m - vk_ref) ** 2)))
    va_rmse = float(np.sqrt(np.mean((va_m - va_ref) ** 2)))
    return {
        "v_ped_kmh": v_ped_kmh,
        "knee_vel_rmse_ms": round(vk_rmse, 3),
        "ankle_vel_rmse_ms": round(va_rmse, 3),
        "ankle_peak_ms": round(float(va_m.max()), 3),
        "corridor_pass": bool(vk_rmse <= 0.70 and va_rmse <= 1.60),
    }


def build_dimensions(carrier_h_m: float = 0.065, height_datum: str = "road") -> dict:
    total_h = ANNEX_A_ADULT["body_height_m"]
    h_point_std = ANNEX_A_ADULT["h_point_height_m"]
    shoulder_std = ANNEX_A_ADULT["shoulder_height_m"]
    head_h = ANNEX_A_ADULT["head_height_m"]
    head_w = ANNEX_A_ADULT["head_width_m"]
    shoulder_w = ANNEX_A_ADULT["shoulder_width_m"]
    torso_d = ANNEX_A_ADULT["torso_depth_m"]
    ankle_h = 0.075
    pelvis_to_waist = 0.100
    torso_h = round(shoulder_std - h_point_std - pelvis_to_waist + 0.040, 4)
    head_stack = round(total_h - (h_point_std + pelvis_to_waist + torso_h), 4)

    if height_datum == "road":
        hip_from_road = h_point_std
        leg_len = max(0.70, hip_from_road - carrier_h_m - ankle_h)
    else:
        leg_len = h_point_std - ankle_h
        hip_from_road = carrier_h_m + h_point_std

    thigh_len = round(leg_len * 0.508, 4)
    shin_len = round(leg_len - thigh_len, 4)

    return {
        "height_datum": height_datum,
        "total_h_from_road": round(hip_from_road + pelvis_to_waist + torso_h + head_stack, 4),
        "carrier_h": round(carrier_h_m, 4),
        "ankle_h": ankle_h,
        "hip_from_road": round(hip_from_road, 4),
        "hip_half": round(ANNEX_A_ADULT["heel_to_heel_lat_m"] * 0.62, 4),
        "thigh_len": thigh_len,
        "shin_len": shin_len,
        "pelvis_to_waist": pelvis_to_waist,
        "torso_h": torso_h,
        "torso_depth": torso_d,
        "torso_lean_deg": ANNEX_A_ADULT["torso_lean_deg"],
        "head_height": head_h,
        "head_width": head_w,
        "head_stack": head_stack,
        "upper_arm_len": 0.30,
        "lower_arm_len": 0.28,
        "shoulder_half": round(shoulder_w / 2.0, 4),
    }
