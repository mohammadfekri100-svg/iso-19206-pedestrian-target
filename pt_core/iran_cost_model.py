#!/usr/bin/env python3
"""
Iranian Market Cost & 25-Hit Repair Lifecycle Model (1405 / 2026, Toman).
- Labor rate: 25,000,000 Toman/month / 176 h = 142,045 Toman/h (2,367 Toman/min).
- Component prices grounded in Iranian stores (Torob, Partineh, Noronto, PersianFoam, Digikala).
"""

from __future__ import annotations

LABOR_MONTHLY_TOMAN = 25_000_000
LABOR_HOURS_PER_MONTH = 176.0
LABOR_HOURLY_TOMAN = LABOR_MONTHLY_TOMAN / LABOR_HOURS_PER_MONTH      # ~142,045 Toman/h
LABOR_PER_MIN_TOMAN = LABOR_HOURLY_TOMAN / 60.0                       # ~2,367 Toman/min

# Verified Iranian market unit prices [Toman] (1405 / 2026)
IRAN_PRICES_TOMAN = {
    # Electrical & Carrier Powertrain (protected inside z < 52 mm cavity)
    "lifepo4_32700_cell": 1_200_000,        # Torob / Noronto (3.2V 6000mAh Orion)
    "bms_8s_40a": 1_850_000,                # 8S LiFePO4 BMS
    "bldc_24v_motor": 4_764_000,            # Torob / Esam (24V high-torque BLDC)
    "bldc_foc_driver": 4_500_000,           # 24V FOC/ESC motor driver
    "esp32_s3_n16r8": 2_485_000,            # Torob / Rhino Electronic Shop
    "custom_pcb_and_passives": 3_200_000,   # 2-layer PCB fabrication + bucks + relays + connectors
    "encoders_imu_rf_estop": 3_800_000,     # Quadrature encoders + IMU + LoRa/RF + E-Stop + Hall
    # Mechanical Carrier & Dummy Base
    "frp_carrier_shell_mold": 12_500_000,   # 5mm fiberglass-epoxy hollow shell + ribs + finish
    "carrier_wheels_bearings": 2_400_000,   # 4x PU wheels + 608ZZ bearings + shafts
    "rear_frp_mast_mount": 1_800_000,       # Hollow FRP mast + quick-release base
    "epp_foam_body_cnc": 5_200_000,         # PE/EPP dense foam blocks + CNC hot-wire shaping
    "frp_skeleton_tubes": 3_600_000,        # 6x hollow fiberglass skeleton tubes
    "magnetic_breakaway_set": 4_200_000,    # 6x N52 neodymium + velcro + dowel pins
    "shear_pin_joint_set": 1_900_000,       # 6x shear-pin brackets (required for mechC)
    "iso_clothing_set": 2_800_000,          # Annex B.2.1 matte black long-sleeve, jeans, hair, shoes
    # Mechanism-specific Actuation / Transmission
    "hip_crank_linkage_al": 4_500_000,      # mechA_hip: 4mm Al6061 crank + rod ends + flange bearings
    "twostage_linkage_al": 11_800_000,      # mechA: 2-stage geared pushrods + 12x rod ends + brackets
    "htd5m_pulley_al": 1_178_000,           # Torob / Partineh (per 18T 5M aluminum pulley)
    "htd_belt_dyneema_tension": 4_600_000,  # HTD belts + Dyneema cables + tensioners + shaft coupling
    "servo_35kg_digital": 5_200_000,        # High-torque 35-60kg robotic servo (per joint)
    "upper_lipo_pcb_harness": 5_800_000,    # Upper-body servo power/controller + harness
}


def compute_iran_lifecycle(mech_id: str, n_hits: int = 25) -> dict:
    """
    Compute itemized initial build cost (Mechanical + Electrical) and n_hits (60 km/h)
    repair lifecycle cost (Spare Parts + Iranian Technician Labor) in Toman.
    """
    p = IRAN_PRICES_TOMAN

    # Common Electrical Package (Carrier Power, Control, Safety)
    elec_items = [
        ("پک باتری 8S LiFePO4 32700 (۸ سلول)", "Electrical", 8, p["lifepo4_32700_cell"], 0.005),
        ("برد محافظ BMS 8S 40A", "Electrical", 1, p["bms_8s_40a"], 0.005),
        ("موتور براشلس ۲۴ ولت پرگشتاور (داخل ارابه)", "Electrical", 1, p["bldc_24v_motor"], 0.005),
        ("درایور موتور BLDC / FOC", "Electrical", 1, p["bldc_foc_driver"], 0.010),
        ("میکروکنترلر ESP32-S3-N16R8", "Electrical", 1, p["esp32_s3_n16r8"], 0.005),
        ("برد PCB اختصاصی ۲ لایه + رگولاتور و رله", "Electrical", 1, p["custom_pcb_and_passives"], 0.008),
        ("انکودر + IMU + رادیو + کلید E-Stop و سنسور Hall", "Electrical", 1, p["encoders_imu_rf_estop"], 0.015),
    ]

    # Common Mechanical Package
    is_c = (mech_id == "mechC")
    mech_base = [
        ("پوسته توخالی کامپوزیت FRP ارابه (ضخامت ۵ میلی‌متر)", "Mechanical", 1, p["frp_carrier_shell_mold"], 0.010),
        ("چرخ‌های PU و بلبرینگ 608ZZ ارابه", "Mechanical", 1, p["carrier_wheels_bearings"], 0.015),
        ("دکل پشتی فایبرگلاس و پایه اتصال", "Mechanical", 1, p["rear_frp_mast_mount"], 0.040),
        ("فوم بدنه EPP/PE و برش CNC", "Mechanical", 1, p["epp_foam_body_cnc"], 0.080),
        ("اسکلت لوله‌ای فایبرگلاس توخالی", "Mechanical", 1, p["frp_skeleton_tubes"], 0.050 if not is_c else 0.100),
        ("مجموعه اتصالات جداشونده (مغناطیسی / پین برشی)", "Mechanical", 1,
         p["shear_pin_joint_set"] if is_c else p["magnetic_breakaway_set"], 0.040 if not is_c else 0.250),
        ("پوشش استاندارد پیوست B (تی‌شرت، جین، مو، کفش)", "Mechanical", 1, p["iso_clothing_set"], 0.060),
    ]

    # Mechanism-specific Actuation/Transmission + Realistic Field Repair Time [min/hit]
    if mech_id == "mechA_hip":
        spec_items = [
            ("لنگ و میله رابط آلومینیومی فقط ران (ISO D.1)", "Transmission", 1, p["hip_crank_linkage_al"], 0.030),
        ]
        repair_min_per_hit = 6.0   # ~4 min magnetic reassembly + 2 min check
    elif mech_id == "mechA":
        spec_items = [
            ("مکانیزم لینک دومرحله‌ای آلومینیوم + سرسیبک‌ها", "Transmission", 1, p["twostage_linkage_al"], 0.070),
        ]
        repair_min_per_hit = 14.0
    elif mech_id == "mechB":
        spec_items = [
            ("پولی‌های تایمینگ آلومینیومی HTD 5M (۶ عدد)", "Transmission", 6, p["htd5m_pulley_al"], 0.045),
            ("تسمه‌های HTD، کابل داینیما و سفت‌کن", "Transmission", 1, p["htd_belt_dyneema_tension"], 0.090),
        ]
        repair_min_per_hit = 12.0
    else:  # mechC
        spec_items = [
            ("سرووموتور رباتیک پرگشتاور مفاصل ران و زانو (۴ عدد)", "Actuators_Upper", 4, p["servo_35kg_digital"], 0.220),
            ("برد توزیع، باتری بالاتنه و دسته‌سیم مفاصل", "Actuators_Upper", 1, p["upper_lipo_pcb_harness"], 0.160),
        ]
        repair_min_per_hit = 28.0  # shear pin replacement + servo/harness check

    all_items = elec_items + mech_base + spec_items
    rows = []
    init_elec = init_mech = spare_per_hit = 0.0

    for idx, (name, cat, qty, unit_t, p_fail) in enumerate(all_items, 1):
        tot = qty * unit_t
        exp_spare_hit = tot * p_fail
        spare_per_hit += exp_spare_hit
        if cat in ("Electrical", "Actuators_Upper"):
            init_elec += tot
        else:
            init_mech += tot
        rows.append({
            "id": idx,
            "mechanism": mech_id,
            "item": name,
            "category": cat,
            "qty": qty,
            "unit_toman": unit_t,
            "total_toman": tot,
            "p_fail_per_60kmh_hit": p_fail,
            "expected_spare_per_hit_toman": round(exp_spare_hit),
        })

    init_total = init_elec + init_mech
    labor_per_hit = repair_min_per_hit * LABOR_PER_MIN_TOMAN
    spare_total = spare_per_hit * n_hits
    labor_total = labor_per_hit * n_hits
    lifecycle_total = init_total + spare_total + labor_total

    return {
        "mechanism": mech_id,
        "n_hits": n_hits,
        "init_mech_mtoman": round(init_mech / 1e6, 2),
        "init_elec_mtoman": round(init_elec / 1e6, 2),
        "init_total_mtoman": round(init_total / 1e6, 2),
        "spare_per_hit_mtoman": round(spare_per_hit / 1e6, 3),
        "labor_per_hit_mtoman": round(labor_per_hit / 1e6, 4),
        "repair_spare_25hits_mtoman": round(spare_total / 1e6, 2),
        "repair_labor_25hits_mtoman": round(labor_total / 1e6, 2),
        "labor_share_of_repair_pct": round(100.0 * labor_total / max(spare_total + labor_total, 1.0), 2),
        "lifecycle_25hits_mtoman": round(lifecycle_total / 1e6, 2),
        "items": rows,
    }
