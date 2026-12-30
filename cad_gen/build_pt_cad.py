#!/usr/bin/env python3
"""Parametric build123d CAD generator aligned with BS ISO 19206-2:2018 (Hollow Carrier & Sheet-Metal Brackets)."""

import argparse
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

from pt_core.specs import build_dimensions

ROOT = Path(__file__).resolve().parent.parent

RHO_SHELL = 1450.0
RHO_TUBE = 1550.0
RHO_ALU = 2700.0
RHO_ELEC = 1950.0
RHO_SKIN = 750.0


def _vec_xyz(v) -> tuple[float, float, float]:
    if hasattr(v, "X"):
        return float(v.X), float(v.Y), float(v.Z)
    return float(v[0]), float(v[1]), float(v[2])


def _safe_export_stl(shape, dst: Path):
    tmp = dst.with_name(f"{dst.stem}.tmp.stl")
    try:
        export_stl(shape, str(tmp), tolerance=0.004, angular_tolerance=0.25)
    except TypeError:
        export_stl(shape, str(tmp))
    os.replace(tmp, dst)


def _safe_export_step(shape, dst: Path):
    tmp = dst.with_name(f"{dst.stem}.tmp.step")
    export_step(shape, str(tmp))
    os.replace(tmp, dst)


def _tube_solid(radius: float, wall: float, length: float, z_center: float):
    outer = Cylinder(radius, length)
    inner_r = max(0.002, radius - wall)
    inner = Cylinder(inner_r, length + 0.004)
    return Pos(0, 0, z_center) * (outer - inner)


def _draw_progress(done: int, total: int, label: str, t0: float):
    pct = 100.0 * done / max(1, total)
    filled = int(26 * done // max(1, total))
    bar = "#" * filled + "-" * (26 - filled)
    sys.stdout.write(f"\r[CAD] [{bar}] {pct:5.1f}% ({done}/{total}) | {label:<24} | {time.monotonic() - t0:4.1f}s")
    sys.stdout.flush()


def build_parts_dict(params: dict):
    mech = params.get("mechanism", "mechA_hip")
    rho_f = float(params.get("foam_rho_kg_m3", 32.0))
    t_f = float(params.get("foam_t_mm", 45.0)) / 1000.0
    d_s = float(params.get("tube_d_mm", 22.0)) / 1000.0
    carrier_h = float(params.get("carrier_h_mm", 65.0)) / 1000.0
    datum = params.get("height_datum", "road")
    stages = int(params.get("linkage_stages", 2 if mech == "mechA" else 1))

    dims = build_dimensions(carrier_h, datum)
    r_s = d_s / 2.0
    wall = 0.0020
    foam_scale = 0.88 + 0.12 * (t_f / 0.045)

    parts = {}

    with BuildPart() as sled_outer_bp:
        with BuildSketch(Plane.YZ):
            Polygon((-0.26, 0.0), (0.26, 0.0), (0.19, carrier_h), (-0.19, carrier_h), align=None)
        extrude(amount=0.38, both=True)
    inner_cavity = Pos(0.0, 0.0, carrier_h * 0.44) * Box(0.70, 0.34, max(0.015, carrier_h - 0.012))
    sled_shell = sled_outer_bp.part - inner_cavity

    carrier_items = [(sled_shell, RHO_SHELL, False)]
    drv_box = Pos(0.0, 0.0, carrier_h * 0.42) * Box(0.24, 0.14, carrier_h * 0.55)
    carrier_items.append((drv_box, RHO_ELEC, True))
    for wx in (-0.26, 0.26):
        for wy in (-0.15, 0.15):
            wheel = Pos(wx, wy, 0.022) * Rot(90, 0, 0) * Cylinder(0.022, 0.024)
            carrier_items.append((wheel, 1150.0, True))
    mast_h = max(0.30, dims["hip_from_road"] - carrier_h)
    mast = Pos(-0.19, 0.0, carrier_h) * _tube_solid(0.012, 0.002, mast_h, mast_h / 2.0)
    arm_br = Pos(-0.10, 0.0, dims["hip_from_road"] - 0.03) * Rot(0, 90, 0) * _tube_solid(0.010, 0.002, 0.18, 0.0)
    carrier_items.extend([(mast, RHO_TUBE, True), (arm_br, RHO_ALU, True)])
    parts["carrier"] = {"items": carrier_items, "world_offset": (0.0, 0.0, 0.0)}

    pelv_items = [
        (Pos(0, 0, 0.02) * Box(dims["torso_depth"] * 0.85, 0.31 * foam_scale, 0.16), rho_f, False),
        (Rot(90, 0, 0) * _tube_solid(r_s, wall, 0.21, 0.0), RHO_TUBE, True),
    ]
    if mech == "mechA_hip":
        pelv_items.append((Pos(-0.04, 0.0, 0.0) * Box(0.06, 0.12, 0.005), RHO_ALU, True))
    elif mech == "mechA":
        for sy in (-0.055, 0.055):
            pelv_items.append((Pos(-0.04, sy, 0.01) * Box(0.085, 0.005, 0.075 if stages >= 2 else 0.045), RHO_ALU, True))
    elif mech == "mechB":
        for s in (-1, 1):
            pelv_items.append((Pos(0, s * dims["hip_half"], 0) * Rot(90, 0, 0) * Cylinder(0.032, 0.014), RHO_ALU * 0.6, True))
    elif mech == "mechC":
        for s in (-1, 1):
            pelv_items.append((Pos(0, s * 0.082, 0.0) * Box(0.088, 0.060, 0.078), RHO_ELEC, True))
    parts["pelvis"] = {"items": pelv_items, "world_offset": (0.0, 0.0, dims["hip_from_road"])}

    th = dims["torso_h"]
    torso_items = [
        (Pos(0, 0, th * 0.50) * Box(dims["torso_depth"], 0.40 * foam_scale, th * 0.96), rho_f, False),
        (_tube_solid(r_s, wall, th, th * 0.50), RHO_TUBE, True),
    ]
    if mech == "mechC":
        torso_items.append((Pos(-0.02, 0, th * 0.25) * Box(0.10, 0.13, 0.08), RHO_ELEC, True))
    parts["torso"] = {"items": torso_items, "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"])}

    hr_rad = dims["head_width"] / 2.0
    parts["head"] = {
        "items": [
            (Pos(0, 0, 0.040) * Cylinder(0.046, 0.085), rho_f, False),
            (Pos(0.01, 0, 0.155) * Sphere(hr_rad), rho_f * 1.4, False),
        ],
        "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"] + th),
    }
    hair_cap = (Pos(0.004, 0, 0.178) * Sphere(hr_rad + 0.005)) - (Pos(0.06, 0, 0.085) * Box(0.24, 0.24, 0.18))
    parts["hair"] = {"items": [(hair_cap, 220.0, False)], "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"] + th)}

    lt, ls, ah = dims["thigh_len"], dims["shin_len"], dims["ankle_h"]
    for side, s in (("l", 1), ("r", -1)):
        hy = s * dims["hip_half"]
        th_items = [
            (Pos(0, 0, -lt * 0.5) * Cylinder(0.065 * foam_scale, lt * 0.94), rho_f, False),
            (_tube_solid(r_s, wall, lt, -lt * 0.5), RHO_TUBE, True),
            (Sphere(0.058 * foam_scale), rho_f, False),
        ]
        if mech == "mechA":
            th_items.append((Pos(-0.055, s * 0.018, -lt * 0.5) * _tube_solid(0.006, 0.0015, lt * 0.95, 0.0), RHO_ALU, True))
        parts[f"thigh_{side}"] = {"items": th_items, "world_offset": (0.0, hy, dims["hip_from_road"])}

        sh_items = [
            (Sphere(0.056 * foam_scale), rho_f, False),
            (Pos(0, 0, -ls * 0.5) * Cylinder(0.050 * foam_scale, ls * 0.96), rho_f, False),
            (_tube_solid(max(0.007, r_s * 0.9), wall, ls, -ls * 0.5), RHO_TUBE, True),
        ]
        if mech == "mechB":
            sh_items.append((Pos(0, s * 0.030, 0) * Rot(90, 0, 0) * Cylinder(0.024, 0.014), RHO_ALU * 0.6, True))
        elif mech == "mechC":
            sh_items.append((Pos(0, s * 0.018, 0) * Box(0.068, 0.054, 0.064), RHO_ELEC, True))
        parts[f"shin_{side}"] = {"items": sh_items, "world_offset": (0.0, hy, dims["hip_from_road"] - lt)}

        parts[f"foot_{side}"] = {
            "items": [
                (Sphere(0.038), RHO_SKIN, False),
                (Pos(0.055, 0, -ah * 0.52) * Box(0.245, 0.094, ah * 0.92), RHO_SKIN, False),
            ],
            "world_offset": (0.0, hy, dims["hip_from_road"] - lt - ls),
        }

    la1, la2 = dims["upper_arm_len"], dims["lower_arm_len"]
    for side, s in (("l", 1), ("r", -1)):
        sy = s * dims["shoulder_half"]
        sz = dims["hip_from_road"] + dims["pelvis_to_waist"] + th * 0.88
        parts[f"arm_upper_{side}"] = {
            "items": [
                (Sphere(0.052 * foam_scale), rho_f, False),
                (Pos(0, 0, -la1 * 0.5) * Cylinder(0.044 * foam_scale, la1 * 0.96), rho_f, False),
            ],
            "world_offset": (0.0, sy, sz),
        }
        parts[f"arm_lower_{side}"] = {
            "items": [
                (Sphere(0.038), rho_f, False),
                (Pos(0, 0, -la2 * 0.45) * Cylinder(0.034, la2 * 0.86), rho_f, False),
            ],
            "world_offset": (0.0, sy, sz - la1),
        }
        parts[f"hand_{side}"] = {
            "items": [(Pos(0, 0, -0.045) * Box(0.058, 0.032, 0.095), RHO_SKIN, False)],
            "world_offset": (0.0, sy, sz - la1 - la2 * 0.88),
        }

    return parts, dims


def compute_mass_properties(parts: dict, z_bumper: float = 0.55) -> dict:
    total_mass = hard_above_bumper = 0.0
    com_num = np.zeros(3)
    per_part = {}
    for pname, info in parts.items():
        ox, oy, oz = info["world_offset"]
        p_mass = p_vol = p_hard = 0.0
        for solid, rho, is_hard in info["items"]:
            vol = float(solid.volume)
            m = vol * rho
            cx, cy, cz = _vec_xyz(solid.center())
            wx, wy, wz = ox + cx, oy + cy, oz + cz
            p_vol += vol; p_mass += m
            com_num += m * np.array([wx, wy, wz])
            if is_hard and wz > z_bumper:
                p_hard += m
        total_mass += p_mass; hard_above_bumper += p_hard
        per_part[pname] = {"volume_m3": round(p_vol, 6), "mass_kg": round(p_mass, 4), "hard_above_bumper_kg": round(p_hard, 4)}
    com = (com_num / max(total_mass, 1e-9)).tolist()
    return {
        "total_mass_kg": round(total_mass, 3),
        "dummy_only_mass_kg": round(total_mass - per_part["carrier"]["mass_kg"], 3),
        "hard_mass_above_bumper_kg": round(hard_above_bumper, 3),
        "center_of_mass_m": [round(v, 4) for v in com],
        "per_part": per_part,
    }


def save_cad_preview(stl_dir: Path, parts: dict, out_png: Path, title: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import trimesh

    color_map = {
        "carrier": "#444444", "pelvis": "#1d3d78", "torso": "#1a1a1a",
        "head": "#d2a282", "hair": "#111111",
        "thigh_l": "#1d3d78", "thigh_r": "#1d3d78", "shin_l": "#1d3d78", "shin_r": "#1d3d78",
        "foot_l": "#3a3a3a", "foot_r": "#3a3a3a",
        "arm_upper_l": "#1a1a1a", "arm_upper_r": "#1a1a1a",
        "arm_lower_l": "#1a1a1a", "arm_lower_r": "#1a1a1a",
        "hand_l": "#d2a282", "hand_r": "#d2a282",
    }
    fig = plt.figure(figsize=(11, 4.8))
    views = [("Side View (X-Z)", (0, 2), "X [m]", "Z [m]"),
             ("Front View (Y-Z)", (1, 2), "Y [m]", "Z [m]"),
             ("Top View (X-Y)", (0, 1), "X [m]", "Y [m]")]
    pts_by_part = {}
    for pname, info in parts.items():
        stl_file = stl_dir / f"{pname}.stl"
        if not stl_file.exists(): continue
        mesh = trimesh.load(str(stl_file), force="mesh")
        if len(mesh.vertices) == 0: continue
        ox, oy, oz = info["world_offset"]
        verts = mesh.vertices + np.array([ox, oy, oz])
        pts_by_part[pname] = verts[::max(1, len(verts) // 420)]
    for i, (vname, (ax_i, ax_j), xl, yl) in enumerate(views, 1):
        ax = fig.add_subplot(1, 3, i)
        for pname, verts in pts_by_part.items():
            ax.scatter(verts[:, ax_i], verts[:, ax_j], s=1.8, color=color_map.get(pname, "#666"), alpha=0.75)
        ax.set_title(vname, fontsize=10); ax.set_xlabel(xl); ax.set_ylabel(yl)
        ax.set_aspect("equal", adjustable="box"); ax.grid(True, ls="--", alpha=0.35)
    fig.suptitle(title, fontsize=10.5); plt.tight_layout()
    tmp = out_png.with_name(f".tmp_{out_png.name}")
    plt.savefig(tmp, dpi=150); plt.close(); os.replace(tmp, out_png)


def generate_cad(params: dict, out_dir: Path, preview: bool = True) -> dict:
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    parts, dims = build_parts_dict(params)
    total_steps = len(parts) + 2 + (1 if preview else 0)
    done = 0
    _draw_progress(done, total_steps, "Building ISO solids...", t0)
    assembly_children = []
    for pname, info in parts.items():
        comp = Compound(children=[s for s, _, _ in info["items"]])
        _safe_export_stl(comp, parts_dir / f"{pname}.stl")
        ox, oy, oz = info["world_offset"]
        assembly_children.append(Pos(ox, oy, oz) * comp)
        done += 1
        _draw_progress(done, total_steps, f"STL {pname}", t0)
    _safe_export_step(Compound(children=assembly_children), out_dir / "assembly.step")
    done += 1; _draw_progress(done, total_steps, "STEP assembly", t0)
    props = compute_mass_properties(parts)
    payload = {"params": params, "dimensions": dims, "mass_properties": props}
    tmp_json = out_dir / ".tmp_cad_properties.json"
    tmp_json.write_text(json.dumps(payload, indent=2) + "\n")
    os.replace(tmp_json, out_dir / "cad_properties.json")
    done += 1; _draw_progress(done, total_steps, "Mass & CoM JSON", t0)
    if preview:
        mech = params.get("mechanism", "mechA_hip")
        save_cad_preview(
            parts_dir, parts, out_dir / "cad_preview.png",
            f"ISO 19206-2 CAD: {mech} | Total={props['total_mass_kg']}kg | Dummy={props['dummy_only_mass_kg']}kg | Hard(>0.55m)={props['hard_mass_above_bumper_kg']}kg"
        )
        done += 1; _draw_progress(done, total_steps, "Preview PNG", t0)
    sys.stdout.write("\n")
    return payload


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--params", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--no-preview", action="store_true")
    args = p.parse_args()
    params = json.loads(Path(args.params).read_text())
    payload = generate_cad(params, Path(args.out_dir), preview=not args.no_preview)
    mp = payload["mass_properties"]
    print(f"CAD OK | total={mp['total_mass_kg']} kg | dummy={mp['dummy_only_mass_kg']} kg | hard(>0.55m)={mp['hard_mass_above_bumper_kg']} kg | CoM={mp['center_of_mass_m']}")


if __name__ == "__main__":
    main()
