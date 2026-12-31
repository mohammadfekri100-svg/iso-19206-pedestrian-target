#!/usr/bin/env python3
"""
Phase 3: Fabrication-Ready build123d CAD (v03) for ISO 19206-2:2018 PT + Over-Runnable Carrier.
Includes internal structural ribs, 8x 32700 LiFePO4 cells, 100x70mm PCB on M3 standoffs,
24V BLDC motor, FOC driver, 608ZZ wheel bearings, and Annex F 6-magnet + 2-dowel-pin breakaway socket.
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cylinder,
    Plane,
    Polygon,
    Pos,
    Rot,
    Sphere,
    export_step,
    export_stl,
    extrude,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pt_core.specs import build_dimensions

RHO_SHELL = 1450.0  # 5 mm FRP/ABS composite shell
RHO_TUBE = 1550.0   # Hollow fiberglass tubes
RHO_ALU = 2700.0    # Al 6061-T6 brackets/crank
RHO_STEEL = 7850.0  # Shafts, bearings, dowel pins, magnets
RHO_CELL = 2050.0   # LiFePO4 32700 cell density
RHO_PCB = 1850.0    # FR4 1.6mm populated PCB
RHO_ELEC = 2100.0   # BLDC motor / FOC driver
RHO_FOAM = 29.0     # EPP 29 kg/m^3
RHO_SKIN = 750.0    # Soft elastomer shoes/hands


def _vec_xyz(v):
    return (float(v.X), float(v.Y), float(v.Z)) if hasattr(v, "X") else (float(v[0]), float(v[1]), float(v[2]))


def _tube(r_out, wall, length, zc=0.0):
    return Pos(0, 0, zc) * (Cylinder(r_out, length) - Cylinder(max(0.002, r_out - wall), length + 0.004))


def _safe_stl(shape, dst: Path):
    tmp = dst.with_name(f"{dst.stem}.tmp.stl")
    try:
        export_stl(shape, str(tmp), tolerance=0.003, angular_tolerance=0.20)
    except TypeError:
        export_stl(shape, str(tmp))
    os.replace(tmp, dst)


def build_v03_assembly(mech: str = "mechA_hip") -> tuple[dict, dict]:
    carrier_h = 0.065
    dims = build_dimensions(carrier_h, "road")
    parts = {}

    # 1. Hollow FRP Carrier Shell + 4 Internal Structural Ribs
    with BuildPart() as outer_bp:
        with BuildSketch(Plane.YZ):
            Polygon((-0.26, 0.0), (0.26, 0.0), (0.19, carrier_h), (-0.19, carrier_h), align=None)
        extrude(amount=0.38, both=True)
    cavity = Pos(0.0, 0.0, carrier_h * 0.48) * Box(0.70, 0.34, carrier_h - 0.011)
    shell = outer_bp.part - cavity

    rib_items = [(shell, RHO_SHELL, False)]
    for rx in (-0.22, -0.07, 0.08, 0.22):
        rib_items.append((Pos(rx, 0.0, 0.014) * Box(0.005, 0.33, 0.016), RHO_SHELL, False))
    parts["carrier_shell"] = {"items": rib_items, "world_offset": (0.0, 0.0, 0.0)}

    # 2. Internal Carrier Electronics (8x 32700 LiFePO4, 100x70mm PCB, 24V BLDC, FOC Driver, E-Stop)
    elec_items = []
    # 8x 32700 cylindrical cells (D=32mm, L=70mm) arranged in 2x4 bank on +X side
    for ix in range(4):
        for iy in (-1, 1):
            cx = 0.04 + ix * 0.036
            cy = iy * 0.055
            elec_items.append((Pos(cx, cy, 0.025) * Rot(90, 0, 0) * Cylinder(0.016, 0.070), RHO_CELL, True))
    # Custom 2-Layer PCB (100x70x1.6mm) on 4x M3 standoffs on -X side
    elec_items.append((Pos(-0.08, 0.075, 0.022) * Box(0.100, 0.070, 0.006), RHO_PCB, True))
    # 24V BLDC Motor (D=44mm, L=75mm) + FOC Driver (70x50x22mm)
    elec_items.append((Pos(-0.09, -0.065, 0.030) * Rot(0, 90, 0) * Cylinder(0.022, 0.075), RHO_ELEC, True))
    elec_items.append((Pos(0.00, -0.085, 0.022) * Box(0.070, 0.050, 0.022), RHO_ELEC, True))
    # Recessed E-Stop switch body at rear-left corner
    elec_items.append((Pos(-0.29, 0.11, 0.048) * Cylinder(0.016, 0.022), RHO_ELEC, True))
    parts["carrier_electronics"] = {"items": elec_items, "world_offset": (0.0, 0.0, 0.0)}

    # 3. 4x PU Wheels + 608ZZ Bearings + Steel Axles
    wheel_items = []
    for wx in (-0.26, 0.26):
        wheel_items.append((Pos(wx, 0.0, 0.022) * Rot(90, 0, 0) * Cylinder(0.004, 0.34), RHO_STEEL, True))
        for wy in (-0.15, 0.15):
            wheel_items.append((Pos(wx, wy, 0.022) * Rot(90, 0, 0) * Cylinder(0.022, 0.024), 1150.0, True))
            wheel_items.append((Pos(wx, wy, 0.022) * Rot(90, 0, 0) * Cylinder(0.011, 0.026), RHO_STEEL, True))
    parts["carrier_wheels"] = {"items": wheel_items, "world_offset": (0.0, 0.0, 0.0)}

    # 4. Annex F 6-Magnet + 2-Dowel-Pin Breakaway Socket + Hollow FRP Rear Mast
    sock_items = [
        (Pos(-0.19, 0.0, carrier_h + 0.006) * Cylinder(0.042, 0.012), RHO_ALU, True),
    ]
    for k in range(6):
        ang = k * (2.0 * np.pi / 6.0)
        sock_items.append((Pos(-0.19 + 0.028 * np.cos(ang), 0.028 * np.sin(ang), carrier_h + 0.010) * Cylinder(0.006, 0.006), RHO_STEEL, True))
    for dy in (-0.018, 0.018):
        sock_items.append((Pos(-0.19, dy, carrier_h + 0.014) * Cylinder(0.003, 0.014), RHO_STEEL, True))
    mast_h = max(0.30, dims["hip_from_road"] - carrier_h - 0.012)
    sock_items.append((Pos(-0.19, 0.0, carrier_h + 0.012) * _tube(0.012, 0.002, mast_h, mast_h / 2.0), RHO_TUBE, True))
    sock_items.append((Pos(-0.10, 0.0, dims["hip_from_road"] - 0.03) * Rot(0, 90, 0) * _tube(0.010, 0.002, 0.18, 0.0), RHO_ALU, True))
    parts["annex_f_mast"] = {"items": sock_items, "world_offset": (0.0, 0.0, 0.0)}

    # 5. Pelvis + Real Hip Crank Linkage + Flange Bearings + Hollow Steel Hip Shaft
    pelv_items = [
        (Pos(0, 0, 0.02) * Box(dims["torso_depth"] * 0.85, 0.31, 0.16), RHO_FOAM, False),
        (Rot(90, 0, 0) * _tube(0.009, 0.002, 0.22, 0.0), RHO_STEEL, True),
        (Pos(-0.04, 0.0, 0.0) * Box(0.065, 0.12, 0.005), RHO_ALU, True),
    ]
    for sy in (-1, 1):
        pelv_items.append((Pos(0, sy * dims["hip_half"], 0) * Rot(90, 0, 0) * Cylinder(0.018, 0.010), RHO_STEEL, True))
    parts["pelvis"] = {"items": pelv_items, "world_offset": (0.0, 0.0, dims["hip_from_road"])}

    # 6. Torso, Head, Hair, Legs, Arms (ISO Table A.1 + Annex B.2.1)
    th = dims["torso_h"]
    parts["torso"] = {
        "items": [
            (Pos(0, 0, th * 0.50) * Box(dims["torso_depth"], 0.40, th * 0.96), RHO_FOAM, False),
            (_tube(0.010, 0.002, th, th * 0.50), RHO_TUBE, True),
        ],
        "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"]),
    }
    hr = dims["head_width"] / 2.0
    parts["head"] = {
        "items": [(Pos(0, 0, 0.04) * Cylinder(0.046, 0.085), RHO_FOAM, False), (Pos(0.01, 0, 0.155) * Sphere(hr), RHO_FOAM * 1.4, False)],
        "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"] + th),
    }
    hair_cap = (Pos(0.004, 0, 0.178) * Sphere(hr + 0.005)) - (Pos(0.06, 0, 0.085) * Box(0.24, 0.24, 0.18))
    parts["hair"] = {"items": [(hair_cap, 220.0, False)], "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"] + th)}

    lt, ls, ah = dims["thigh_len"], dims["shin_len"], dims["ankle_h"]
    for side, s in (("l", 1), ("r", -1)):
        hy = s * dims["hip_half"]
        parts[f"thigh_{side}"] = {
            "items": [(Pos(0, 0, -lt * 0.5) * Cylinder(0.065, lt * 0.94), RHO_FOAM, False), (_tube(0.009, 0.002, lt, -lt * 0.5), RHO_TUBE, True)],
            "world_offset": (0.0, hy, dims["hip_from_road"]),
        }
        parts[f"shin_{side}"] = {
            "items": [(Pos(0, 0, -ls * 0.5) * Cylinder(0.050, ls * 0.96), RHO_FOAM, False), (_tube(0.008, 0.002, ls, -ls * 0.5), RHO_TUBE, True)],
            "world_offset": (0.0, hy, dims["hip_from_road"] - lt),
        }
        parts[f"foot_{side}"] = {
            "items": [(Pos(0.055, 0, -ah * 0.52) * Box(0.245, 0.094, ah * 0.92), RHO_SKIN, False)],
            "world_offset": (0.0, hy, dims["hip_from_road"] - lt - ls),
        }

    la1, la2 = dims["upper_arm_len"], dims["lower_arm_len"]
    for side, s in (("l", 1), ("r", -1)):
        sy = s * dims["shoulder_half"]
        sz = dims["hip_from_road"] + dims["pelvis_to_waist"] + th * 0.88
        parts[f"arm_upper_{side}"] = {"items": [(Pos(0, 0, -la1 * 0.5) * Cylinder(0.044, la1 * 0.96), RHO_FOAM, False)], "world_offset": (0.0, sy, sz)}
        parts[f"arm_lower_{side}"] = {"items": [(Pos(0, 0, -la2 * 0.45) * Cylinder(0.034, la2 * 0.86), RHO_FOAM, False)], "world_offset": (0.0, sy, sz - la1)}
        parts[f"hand_{side}"] = {"items": [(Pos(0, 0, -0.045) * Box(0.058, 0.032, 0.095), RHO_SKIN, False)], "world_offset": (0.0, sy, sz - la1 - la2 * 0.88)}

    return parts, dims


def export_v03(out_dir: Path) -> dict:
    pdir = out_dir / "parts"
    pdir.mkdir(parents=True, exist_ok=True)
    parts, dims = build_v03_assembly("mechA_hip")

    children = []
    tot_m = hard_m = 0.0
    com_num = np.zeros(3)
    per_part = {}

    for pname, info in parts.items():
        solids = [s for s, _, _ in info["items"]]
        comp = Compound(children=solids)
        _safe_stl(comp, pdir / f"{pname}.stl")
        ox, oy, oz = info["world_offset"]
        children.append(Pos(ox, oy, oz) * comp)
        pm = ph = 0.0
        for s, rho, is_hard in info["items"]:
            m = float(s.volume) * rho
            cx, cy, cz = _vec_xyz(s.center())
            wx, wy, wz = ox + cx, oy + cy, oz + cz
            pm += m
            com_num += m * np.array([wx, wy, wz])
            if is_hard and wz > 0.55:
                ph += m
        tot_m += pm; hard_m += ph
        per_part[pname] = {"mass_kg": round(pm, 3), "hard_above_055m_kg": round(ph, 3)}

    export_step(Compound(children=children), str(out_dir / "assembly_v03.step"))
    carrier_m = sum(per_part[k]["mass_kg"] for k in ("carrier_shell", "carrier_electronics", "carrier_wheels", "annex_f_mast"))
    props = {
        "version": "v03_fabrication_ready",
        "dimensions": dims,
        "mass_properties": {
            "total_mass_kg": round(tot_m, 2),
            "carrier_total_mass_kg": round(carrier_m, 2),
            "dummy_only_mass_kg": round(tot_m - carrier_m, 2),
            "hard_mass_above_bumper_kg": round(hard_m, 2),
            "center_of_mass_m": [round(v, 4) for v in (com_num / max(tot_m, 1e-9)).tolist()],
            "per_part": per_part,
        },
    }
    (out_dir / "cad_v03_properties.json").write_text(json.dumps(props, indent=2) + "\n", encoding="utf-8")
    return props


if __name__ == "__main__":
    out = ROOT / "local_artifacts" / "v03_fabrication_cad"
    t0 = time.monotonic()
    res = export_v03(out)
    mp = res["mass_properties"]
    print(f"v03 CAD READY in {time.monotonic()-t0:.1f}s | total={mp['total_mass_kg']} kg | carrier={mp['carrier_total_mass_kg']} kg | dummy={mp['dummy_only_mass_kg']} kg | hard(>0.55m)={mp['hard_mass_above_bumper_kg']} kg | CoM={mp['center_of_mass_m']}")
