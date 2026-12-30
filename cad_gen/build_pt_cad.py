#!/usr/bin/env python3
"""
Parametric CAD generator using build123d (OpenCASCADE) for ISO 19206-2 Pedestrian Target
mounted on a low-profile over-runnable Target Carrier (Clause 7 sled).
Exports solid STEP assembly, separated articulated STL meshes, exact mass/CoM JSON,
and a 3-view orthographic preview PNG.
"""

import argparse
import json
import math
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

RHO_TUBE = 1550.0   # fiberglass / reinforced PVC skeleton [kg/m^3]
RHO_ALU = 2700.0    # brackets / linkages [kg/m^3]
RHO_ELEC = 2200.0   # effective motor/battery block [kg/m^3]
RHO_SKIN = 950.0    # soft head/shoe elastomer [kg/m^3]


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
    elapsed = time.monotonic() - t0
    sys.stdout.write(f"\r[CAD] [{bar}] {pct:5.1f}% ({done}/{total}) | {label:<24} | {elapsed:4.1f}s")
    sys.stdout.flush()


def build_parts_dict(params: dict):
    """Build local-joint articulated solids tagged with (shape, density, category, is_hard)."""
    mech = params.get("mechanism", "mechA")
    rho_f = float(params.get("foam_rho_kg_m3", 32.0))
    t_f = float(params.get("foam_t_mm", 45.0)) / 1000.0
    d_s = float(params.get("tube_d_mm", 24.0)) / 1000.0
    carrier_h = float(params.get("carrier_h_mm", 65.0)) / 1000.0
    datum = params.get("height_datum", "road")
    stages = int(params.get("linkage_stages", 2 if mech == "mechA" else 1))

    dims = build_dimensions(carrier_h, datum)
    r_s = d_s / 2.0
    wall = 0.0022
    foam_scale = 0.85 + 0.15 * (t_f / 0.045)

    parts = {}  # name -> {"items": [(solid, density, is_hard)], "world_offset": (x,y,z)}

    # 1. Low-profile over-runnable Target Carrier (Clause 7 sled)
    # Local +X = walking direction; sloped drive-over ramps along +/-Y
    with BuildPart() as sled_bp:
        with BuildSketch(Plane.YZ):
            Polygon((-0.26, 0.0), (0.26, 0.0), (0.19, carrier_h), (-0.19, carrier_h), align=None)
        extrude(amount=0.38, both=True)
    sled_shell = sled_bp.part
    carrier_items = [(sled_shell, 650.0, False)]
    # Low internal drive motor + battery housed inside sled (z < 0.06 m -> zero windshield risk)
    drv_box = Pos(0.0, 0.0, carrier_h * 0.45) * Box(0.30, 0.18, carrier_h * 0.72)
    carrier_items.append((drv_box, RHO_ELEC, True))
    # 4 low-profile guide wheels
    for wx in (-0.26, 0.26):
        for wy in (-0.15, 0.15):
            wheel = Pos(wx, wy, 0.022) * Rot(90, 0, 0) * Cylinder(0.022, 0.028)
            carrier_items.append((wheel, 1200.0, True))
    # Narrow matte rear mast linking carrier to pelvis without blocking lateral silhouette
    mast_h = max(0.30, dims["hip_from_road"] - carrier_h)
    mast = Pos(-0.18, 0.0, carrier_h + mast_h / 2.0) * Cylinder(0.013, mast_h)
    arm_br = Pos(-0.09, 0.0, dims["hip_from_road"] - 0.03) * Rot(0, 90, 0) * Cylinder(0.011, 0.18)
    carrier_items.extend([(mast, RHO_TUBE, True), (arm_br, RHO_ALU, True)])
    parts["carrier"] = {"items": carrier_items, "world_offset": (0.0, 0.0, 0.0)}

    # 2. Pelvis (origin at hip line)
    pelv_items = [
        (Pos(0, 0, 0.02) * Box(0.18 * foam_scale, 0.30 * foam_scale, 0.16), rho_f, False),
        (Rot(90, 0, 0) * Cylinder(r_s, 0.22), RHO_TUBE, True),
    ]
    if mech == "mechA":
        # Crank/rocker plate + 2nd geared stage bracket if needed
        pelv_items.append((Pos(-0.04, 0.0, 0.01) * Box(0.09, 0.14, 0.08 if stages >= 2 else 0.045), RHO_ALU, True))
    elif mech == "mechB":
        # Hip pulley housing
        for s in (-1, 1):
            pelv_items.append((Pos(0, s * dims["hip_half"], 0) * Rot(90, 0, 0) * Cylinder(0.036, 0.026), RHO_ALU, True))
    elif mech == "mechC":
        # Dual hip servo blocks inside pelvis (rigid mass at z ~ 0.92 m!)
        for s in (-1, 1):
            pelv_items.append((Pos(0, s * 0.085, 0.0) * Box(0.095, 0.068, 0.085), RHO_ELEC, True))
    parts["pelvis"] = {"items": pelv_items, "world_offset": (0.0, 0.0, dims["hip_from_road"])}

    # 3. Torso (origin at waist)
    th = dims["torso_h"]
    torso_items = [
        (Pos(0, 0, th * 0.50) * Box(0.20 * foam_scale, 0.36 * foam_scale, th * 0.96), rho_f, False),
        (_tube_solid(r_s, wall, th, th * 0.50), RHO_TUBE, True),
    ]
    if mech == "mechC":
        # Upper control/battery pack penalty
        torso_items.append((Pos(-0.02, 0, th * 0.26) * Box(0.11, 0.14, 0.09), RHO_ELEC, True))
    parts["torso"] = {"items": torso_items, "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"])}

    # 4. Head (origin at base of neck)
    head_items = [
        (Pos(0, 0, 0.045) * Cylinder(0.048, 0.09), rho_f, False),
        (Pos(0.01, 0, 0.165) * Sphere(0.098), rho_f * 1.4, False),
    ]
    parts["head"] = {"items": head_items, "world_offset": (0.0, 0.0, dims["hip_from_road"] + dims["pelvis_to_waist"] + th)}

    # 5. Legs (local origin at joint pivot, extending -Z)
    lt = dims["thigh_len"]
    ls = dims["shin_len"]
    ah = dims["ankle_h"]
    for side, s in (("l", 1), ("r", -1)):
        hy = s * dims["hip_half"]
        th_items = [
            (Pos(0, 0, -lt * 0.5) * Cylinder(0.064 * foam_scale, lt * 0.94), rho_f, False),
            (_tube_solid(r_s, wall, lt, -lt * 0.5), RHO_TUBE, True),
            (Sphere(0.056 * foam_scale), rho_f, False),
        ]
        if mech == "mechA":
            # Pushrod linkage parallel to thigh
            th_items.append((Pos(-0.055, s * 0.02, -lt * 0.5) * Cylinder(0.008, lt * 0.95), RHO_ALU, True))
            if stages >= 2:
                th_items.append((Pos(-0.045, s * 0.03, -lt * 0.25) * Box(0.03, 0.02, 0.07), RHO_ALU, True))
        parts[f"thigh_{side}"] = {"items": th_items, "world_offset": (0.0, hy, dims["hip_from_road"])}

        sh_items = [
            # Knee filler sphere eliminates bent-knee gap
            (Sphere(0.055 * foam_scale), rho_f, False),
            (Pos(0, 0, -ls * 0.5) * Cylinder(0.049 * foam_scale, ls * 0.96), rho_f, False),
            (_tube_solid(max(0.008, r_s * 0.9), wall, ls, -ls * 0.5), RHO_TUBE, True),
        ]
        if mech == "mechB":
            sh_items.append((Pos(0, s * 0.032, 0) * Rot(90, 0, 0) * Cylinder(0.026, 0.022), RHO_ALU, True))
        elif mech == "mechC":
            sh_items.append((Pos(0, s * 0.02, 0) * Box(0.072, 0.058, 0.068), RHO_ELEC, True))
        parts[f"shin_{side}"] = {"items": sh_items, "world_offset": (0.0, hy, dims["hip_from_road"] - lt)}

        ft_items = [
            (Sphere(0.038), RHO_SKIN, False),
            (Pos(0.055, 0, -ah * 0.52) * Box(0.24, 0.092, ah * 0.92), RHO_SKIN, False),
        ]
        parts[f"foot_{side}"] = {"items": ft_items, "world_offset": (0.0, hy, dims["hip_from_road"] - lt - ls)}

    # 6. Arms split at sleeve line (eliminates shirt/skin triangle speckle in Blender!)
    la1 = dims["upper_arm_len"]
    la2 = dims["lower_arm_len"]
    for side, s in (("l", 1), ("r", -1)):
        sy = s * dims["shoulder_half"]
        sz = dims["hip_from_road"] + dims["pelvis_to_waist"] + th * 0.88
        parts[f"arm_upper_{side}"] = {
            "items": [
                (Sphere(0.050 * foam_scale), rho_f, False),
                (Pos(0, 0, -la1 * 0.5) * Cylinder(0.043 * foam_scale, la1 * 0.96), rho_f, False),
            ],
            "world_offset": (0.0, sy, sz),
        }
        parts[f"arm_lower_{side}"] = {
            "items": [
                (Sphere(0.036), rho_f, False),
                (Pos(0, 0, -la2 * 0.45) * Cylinder(0.032, la2 * 0.85), rho_f, False),
                (Pos(0, 0, -la2 * 0.96) * Box(0.055, 0.032, 0.09), RHO_SKIN, False),
            ],
            "world_offset": (0.0, sy, sz - la1),
        }

    return parts, dims


def compute_mass_properties(parts: dict, z_bumper: float = 0.55) -> dict:
    total_mass = 0.0
    hard_above_bumper = 0.0
    com_num = np.zeros(3)
    per_part = {}

    for pname, info in parts.items():
        ox, oy, oz = info["world_offset"]
        p_mass = 0.0
        p_vol = 0.0
        p_hard = 0.0
        for solid, rho, is_hard in info["items"]:
            vol = float(solid.volume)
            m = vol * rho
            cx, cy, cz = _vec_xyz(solid.center())
            wx, wy, wz = ox + cx, oy + cy, oz + cz
            p_vol += vol
            p_mass += m
            com_num += m * np.array([wx, wy, wz])
            if is_hard and wz > z_bumper:
                p_hard += m
        total_mass += p_mass
        hard_above_bumper += p_hard
        per_part[pname] = {
            "volume_m3": round(p_vol, 6),
            "mass_kg": round(p_mass, 4),
            "hard_above_bumper_kg": round(p_hard, 4),
        }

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
        "head": "#d2a282", "thigh_l": "#1d3d78", "thigh_r": "#1d3d78",
        "shin_l": "#1d3d78", "shin_r": "#1d3d78", "foot_l": "#222222", "foot_r": "#222222",
        "arm_upper_l": "#1a1a1a", "arm_upper_r": "#1a1a1a",
        "arm_lower_l": "#d2a282", "arm_lower_r": "#d2a282",
    }

    fig = plt.figure(figsize=(11, 4.8))
    views = [("Side View (X-Z)", (0, 2), "X [m]", "Z [m]"),
             ("Front View (Y-Z)", (1, 2), "Y [m]", "Z [m]"),
             ("Top View (X-Y)", (0, 1), "X [m]", "Y [m]")]

    pts_by_part = {}
    for pname, info in parts.items():
        stl_file = stl_dir / f"{pname}.stl"
        if not stl_file.exists():
            continue
        mesh = trimesh.load(str(stl_file), force="mesh")
        if len(mesh.vertices) == 0:
            continue
        ox, oy, oz = info["world_offset"]
        verts = mesh.vertices + np.array([ox, oy, oz])
        step = max(1, len(verts) // 450)
        pts_by_part[pname] = verts[::step]

    for i, (vname, (ax_i, ax_j), xl, yl) in enumerate(views, 1):
        ax = fig.add_subplot(1, 3, i)
        for pname, verts in pts_by_part.items():
            ax.scatter(verts[:, ax_i], verts[:, ax_j], s=1.8, color=color_map.get(pname, "#666"), alpha=0.72)
        ax.set_title(vname, fontsize=10)
        ax.set_xlabel(xl); ax.set_ylabel(yl)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, ls="--", alpha=0.35)

    fig.suptitle(title, fontsize=11)
    plt.tight_layout()
    tmp = out_png.with_name(f".tmp_{out_png.name}")
    plt.savefig(tmp, dpi=150)
    plt.close()
    os.replace(tmp, out_png)


def generate_cad(params: dict, out_dir: Path, preview: bool = True) -> dict:
    parts_dir = out_dir / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()

    parts, dims = build_parts_dict(params)
    total_steps = len(parts) + 2 + (1 if preview else 0)
    done = 0

    _draw_progress(done, total_steps, "Building solids...", t0)
    assembly_children = []
    for pname, info in parts.items():
        solids = [s for s, _, _ in info["items"]]
        comp = Compound(children=solids)
        _safe_export_stl(comp, parts_dir / f"{pname}.stl")
        ox, oy, oz = info["world_offset"]
        assembly_children.append(Pos(ox, oy, oz) * comp)
        done += 1
        _draw_progress(done, total_steps, f"STL {pname}", t0)

    assembly = Compound(children=assembly_children)
    _safe_export_step(assembly, out_dir / "assembly.step")
    done += 1
    _draw_progress(done, total_steps, "STEP assembly", t0)

    props = compute_mass_properties(parts)
    payload = {"params": params, "dimensions": dims, "mass_properties": props}
    prop_path = out_dir / "cad_properties.json"
    tmp_json = out_dir / ".tmp_cad_properties.json"
    tmp_json.write_text(json.dumps(payload, indent=2) + "\n")
    os.replace(tmp_json, prop_path)
    done += 1
    _draw_progress(done, total_steps, "Mass & CoM JSON", t0)

    if preview:
        mech = params.get("mechanism", "mechA")
        save_cad_preview(
            parts_dir, parts, out_dir / "cad_preview.png",
            f"CAD Preview: {mech} | Mass={props['total_mass_kg']}kg | Hard(>0.55m)={props['hard_mass_above_bumper_kg']}kg"
        )
        done += 1
        _draw_progress(done, total_steps, "Preview PNG", t0)

    sys.stdout.write("\n")
    return payload


def main():
    p = argparse.ArgumentParser(description="Build parametric build123d CAD for ISO 19206-2 PT + Carrier")
    p.add_argument("--params", required=True, help="JSON file with design parameters")
    p.add_argument("--out-dir", required=True, help="Output directory (e.g. local_artifacts/RUN_ID/cad)")
    p.add_argument("--no-preview", action="store_true")
    args = p.parse_args()
    params = json.loads(Path(args.params).read_text())
    payload = generate_cad(params, Path(args.out_dir), preview=not args.no_preview)
    mp = payload["mass_properties"]
    print(f"CAD OK | total={mp['total_mass_kg']} kg | dummy={mp['dummy_only_mass_kg']} kg | hard(>0.55m)={mp['hard_mass_above_bumper_kg']} kg | CoM={mp['center_of_mass_m']}")


if __name__ == "__main__":
    main()
