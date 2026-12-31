#!/usr/bin/env python3
"""
Phase 4: Generate detailed CAD blueprints comparing Initial Design (v01) vs. Final Fabrication-Ready Design (v03):
  - cad_dwg05_v01_vs_v03_overall.png
  - cad_dwg06_v03_carrier_fabrication_detail.png
  - fig_v01_vs_v03_cad_diff.csv
"""

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
import pandas as pd
import trimesh

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local_artifacts"
FIGS = ROOT / "docs" / "figures"
AI_TABS = ROOT / "data" / "ai_export" / "tables"


def render_side(ax, cad_dir: Path, props: dict, lean_deg: float, colors: dict):
    dims = props["dimensions"]
    pdir = cad_dir / "parts"
    h_hip, p2w, th = dims["hip_from_road"], dims["pelvis_to_waist"], dims["torso_h"]
    sh_y, hh_y = dims["shoulder_half"], dims["hip_half"]
    lt, ls = dims["thigh_len"], dims["shin_len"]
    la1, la2 = dims["upper_arm_len"], dims["lower_arm_len"]
    lean = math.radians(lean_deg)
    c_l, s_l = math.cos(lean), math.sin(lean)

    def rot_y(pts, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        out = pts.copy()
        out[..., 0] = ca * pts[..., 0] + sa * pts[..., 2]
        out[..., 2] = -sa * pts[..., 0] + ca * pts[..., 2]
        return out

    torso_base = np.array([0.0, 0.0, h_hip + p2w])
    world_map = {
        "carrier": (np.array([0, 0, 0.0]), 0.0),
        "carrier_shell": (np.array([0, 0, 0.0]), 0.0),
        "carrier_electronics": (np.array([0, 0, 0.0]), 0.0),
        "carrier_wheels": (np.array([0, 0, 0.0]), 0.0),
        "annex_f_mast": (np.array([0, 0, 0.0]), 0.0),
        "pelvis": (np.array([0, 0, h_hip]), 0.0),
        "torso": (torso_base, lean),
        "head": (torso_base + np.array([th * s_l, 0, th * c_l]), lean * 0.4),
        "hair": (torso_base + np.array([th * s_l, 0, th * c_l]), lean * 0.4),
        "thigh_l": (np.array([0, hh_y, h_hip]), 0.0),
        "thigh_r": (np.array([0, -hh_y, h_hip]), 0.0),
        "shin_l": (np.array([0, hh_y, h_hip - lt]), 0.0),
        "shin_r": (np.array([0, -hh_y, h_hip - lt]), 0.0),
        "foot_l": (np.array([0, hh_y, h_hip - lt - ls]), 0.0),
        "foot_r": (np.array([0, -hh_y, h_hip - lt - ls]), 0.0),
        "arm_upper_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l]), 0.0),
        "arm_lower_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1]), 0.0),
        "hand_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1 - la2 * 0.88]), 0.0),
    }

    polys, fcols, depths = [], [], []
    light = np.array([0.45, -0.55, 0.70]); light /= np.linalg.norm(light)
    for pname, (off, ang) in world_map.items():
        sf = pdir / f"{pname}.stl"
        if not sf.exists(): continue
        m = trimesh.load(str(sf), force="mesh")
        if len(m.faces) == 0: continue
        tris, norms = m.triangles.copy(), m.face_normals.copy()
        if abs(ang) > 1e-6:
            tris, norms = rot_y(tris, ang), rot_y(norms, ang)
        tris = tris + off
        keep = norms[:, 1] <= 0.15
        t2 = tris[keep][:, :, [0, 2]] * 1000.0
        d = -tris[keep][:, :, 1].mean(axis=1)
        nk = norms[keep]
        base_rgb = np.array(matplotlib.colors.to_rgb(colors.get(pname, "#7fa3c4")))
        shade = 0.62 + 0.38 * np.clip(nk @ light, 0.0, 1.0)
        rgba = np.column_stack([np.clip(base_rgb[None, :] * shade[:, None], 0, 1), np.full(len(nk), 0.92)])
        polys.extend(t2); fcols.extend(rgba); depths.extend(d)

    order = np.argsort(depths)
    pc = PolyCollection([polys[i] for i in order], facecolors=[fcols[i] for i in order],
                        edgecolors=(0.12, 0.22, 0.36, 0.20), linewidths=0.25)
    ax.add_collection(pc)
    ax.set_aspect("equal", adjustable="box")


def main():
    v1_dir = LOCAL / "S1_mechA_v01_720p" / "cad"
    v3_dir = LOCAL / "v03_fabrication_cad"
    p1 = json.loads((v1_dir / "cad_properties.json").read_text())
    p3 = json.loads((v3_dir / "cad_v03_properties.json").read_text())

    # 1. Save numerical comparison CSV
    diff_rows = [
        ("Carrier Shell", "Solid block (24+ kg)", "Hollow 5mm FRP + 4 internal ribs", "Realistic mass & tire over-run"),
        ("Internal Electronics", "Single dummy box", "8x 32700 LiFePO4 + 100x70mm PCB + BLDC + FOC", "Fabrication-ready packaging"),
        ("Breakaway Interface", "Generic cylinder", "Annex F 6x N52 magnets + 2 dowel pins + Hall", "0-tool <1ms safety cutoff"),
        ("Torso Lean Angle", "0.0 deg (upright)", "5.0 deg forward (85 +/- 2 deg, Table A.1)", "ISO Clause 5.6.1 compliance"),
        ("Shoulder Width / Depth", "430 mm / 200 mm", "500 mm / 235 mm (Table A.1 exact)", "Exact human silhouette"),
        ("Visual Details", "Short sleeves, no hair", "Long sleeves, black hair cap, matte gray shoes", "Night depth MAE -58%..-70%"),
        ("Total CAD Mass [kg]", f"{p1['mass_properties']['total_mass_kg']:.2f}", f"{p3['mass_properties']['total_mass_kg']:.2f}", "Accurate solid kernel mass"),
        ("Hard Mass > 0.55m [kg]", f"{p1['mass_properties']['hard_mass_above_bumper_kg']:.2f}", f"{p3['mass_properties']['hard_mass_above_bumper_kg']:.2f}", "-85% upper impact hazard"),
        ("Impact Design Speed", "40 km/h (placeholder)", "60 km/h (BS ISO 19206-2 Clause 5.3)", "2.25x kinetic energy verified"),
    ]
    pd.DataFrame(diff_rows, columns=["Parameter", "Initial_v01", "Final_v03_Fabrication", "Engineering_Impact"]).to_csv(
        AI_TABS / "fig_v01_vs_v03_cad_diff.csv", index=False
    )

    # 2. cad_dwg05_v01_vs_v03_overall.png
    cols = {
        "carrier": "#8a94a0", "carrier_shell": "#6e7c8c", "carrier_electronics": "#d95f02",
        "carrier_wheels": "#333333", "annex_f_mast": "#2ca02c", "pelvis": "#4f81bd",
        "torso": "#4a5a6a", "head": "#d9b99b", "hair": "#222222",
        "thigh_l": "#4f81bd", "shin_l": "#6baed6", "foot_l": "#555555",
        "arm_upper_l": "#4a5a6a", "arm_lower_l": "#4a5a6a", "hand_l": "#d9b99b",
    }
    fig = plt.figure(figsize=(14.6, 8.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.15], left=0.04, right=0.97, top=0.91, bottom=0.10, wspace=0.16)

    ax1 = fig.add_subplot(gs[0, 0])
    render_side(ax1, v1_dir, p1, 0.0, cols)
    ax1.axhline(550, color="#c00000", ls="--", lw=1.0)
    ax1.annotate("0° Upright (No Lean)\nNo Hair Cap", xy=(0, 1650), xytext=(150, 1660), fontsize=7.5, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000"))
    ax1.annotate("Solid Pelvis Block\nHard>0.55m = 3.95 kg", xy=(0, 923), xytext=(150, 960), fontsize=7.5, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000"))
    ax1.annotate("Solid Carrier Block\n(No Real PCB/Cells)", xy=(-100, 35), xytext=(140, 220), fontsize=7.5, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000"))
    ax1.set_xlim(-480, 560); ax1.set_ylim(-60, 1920); ax1.grid(True, ls=":", alpha=0.4)
    ax1.set_title(f"INITIAL CONCEPT CAD (v01)\nTotal={p1['mass_properties']['total_mass_kg']:.1f}kg | Hard>0.55m={p1['mass_properties']['hard_mass_above_bumper_kg']:.2f}kg", fontsize=9.2, fontweight="bold", color="#c00000")
    ax1.set_xlabel("X [mm]"); ax1.set_ylabel("Height Z [mm]")

    ax2 = fig.add_subplot(gs[0, 1])
    render_side(ax2, v3_dir, p3, 5.0, cols)
    ax2.axhline(550, color="#1b7837", ls="--", lw=1.0)
    ax2.annotate("5° ISO Lean + Hair Cap\nExact Table A.1 Dims", xy=(55, 1650), xytext=(160, 1660), fontsize=7.5, color="#1b7837", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1b7837"))
    ax2.annotate("4mm Al Crank + Bearings\nHard>0.55m = 0.62 kg", xy=(0, 923), xytext=(150, 960), fontsize=7.5, color="#1b7837", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1b7837"))
    ax2.annotate("Hollow 5mm Ribbed Shell\n8x 32700 + PCB + 6x N52", xy=(-100, 45), xytext=(140, 220), fontsize=7.5, color="#1b7837", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1b7837"))
    ax2.set_xlim(-480, 560); ax2.set_ylim(-60, 1920); ax2.grid(True, ls=":", alpha=0.4)
    ax2.set_title(f"FINAL FABRICATION CAD (v03)\nTotal={p3['mass_properties']['total_mass_kg']:.1f}kg | Hard>0.55m={p3['mass_properties']['hard_mass_above_bumper_kg']:.2f}kg", fontsize=9.2, fontweight="bold", color="#1b7837")
    ax2.set_xlabel("X [mm]")

    ax3 = fig.add_subplot(gs[0, 2]); ax3.axis("off")
    tbl = ax3.table(cellText=[[r[0], r[1], r[2]] for r in diff_rows],
                    colLabels=["Design Feature", "Initial (v01)", "Final (v03)"],
                    loc="center", cellLoc="center", colWidths=[0.28, 0.34, 0.38])
    tbl.auto_set_font_size(False); tbl.set_fontsize(7.3); tbl.scale(1.0, 1.85)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#1b365d")
        if r == 0:
            cell.set_facecolor("#1b365d"); cell.set_text_props(color="white", fontweight="bold")
        elif c == 1:
            cell.set_facecolor("#fdf2f2")
        elif c == 2:
            cell.set_facecolor("#eefaf0")
    ax3.set_title("SUMMARY OF EVOLUTION: v01 -> v03", fontsize=9.4, fontweight="bold", color="#1b365d")

    fig.suptitle("DWG ISO-PT-005 — EVOLUTION FROM INITIAL CONCEPT (v01) TO FABRICATION-READY CAD (v03)", fontsize=11.0, fontweight="bold", color="#1b365d")
    out5 = FIGS / "cad_dwg05_v01_vs_v03_overall.png"
    fig.savefig(out5, dpi=210, bbox_inches="tight", facecolor="white"); plt.close(fig)
    print(f"Generated: {out5}")

    # 3. cad_dwg06_v03_carrier_fabrication_detail.png
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 6.2), gridspec_kw={"width_ratios": [1.35, 0.85]})
    ax1 = axes[0]
    ax1.add_patch(patches.Rectangle((-380, -260), 760, 520, facecolor="#eef3f8", edgecolor="#1b365d", lw=2.0))
    ax1.add_patch(patches.Rectangle((-350, -170), 700, 340, facecolor="white", edgecolor="#1b365d", lw=1.1, ls="--"))
    # 4 internal ribs
    for rx in (-220, -70, 80, 220):
        ax1.add_patch(patches.Rectangle((rx - 2.5, -165), 5, 330, facecolor="#cfd8e3", edgecolor="#7a869a", lw=0.6))
    # 8x 32700 LiFePO4 cells
    for ix in range(4):
        for iy in (-1, 1):
            cx, cy = 40 + ix * 36, iy * 55
            ax1.add_patch(patches.Rectangle((cx - 16, cy - 35), 32, 70, facecolor="#2ca02c", edgecolor="#111", lw=0.9))
    ax1.text(95, 115, "8x 32700 LiFePO4 Cells\n(25.6V 6Ah | 9.6M Toman)", ha="center", fontsize=7.6, fontweight="bold", color="#1b7837")
    # 100x70mm PCB
    ax1.add_patch(patches.Rectangle((-130, 40), 100, 70, facecolor="#1e5631", edgecolor="#d4af37", lw=1.5))
    ax1.text(-80, 75, "PCB\nPT-CTRL-REV1\n100x70mm", ha="center", va="center", fontsize=7.0, fontweight="bold", color="white")
    # BLDC Motor + FOC Driver
    ax1.add_patch(patches.Rectangle((-128, -87), 75, 44, facecolor="#1f4e79", edgecolor="#111", lw=1.1))
    ax1.text(-90, -65, "24V BLDC", ha="center", va="center", fontsize=7.2, fontweight="bold", color="white")
    ax1.add_patch(patches.Rectangle((-35, -110), 70, 50, facecolor="#d95f02", edgecolor="#111", lw=1.1))
    ax1.text(0, -85, "FOC Drv", ha="center", va="center", fontsize=7.2, fontweight="bold", color="white")
    # E-Stop + 4x 608ZZ wheels
    ax1.add_patch(patches.Circle((-290, 110), 18, facecolor="#c00000", edgecolor="#111", lw=1.2))
    ax1.text(-290, 145, "E-Stop", ha="center", fontsize=7.3, fontweight="bold", color="#c00000")
    for wx in (-260, 260):
        ax1.plot([wx, wx], [-170, 170], color="#444", lw=2.2)
        for wy in (-150, 150):
            ax1.add_patch(patches.Rectangle((wx - 22, wy - 12), 44, 24, facecolor="#333", edgecolor="#111"))
    # Annex F socket location
    ax1.add_patch(patches.Circle((-190, 0), 42, facecolor="#fff4cc", edgecolor="#b22222", lw=1.4))
    ax1.text(-190, 0, "Annex F\nSocket", ha="center", va="center", fontsize=6.8, fontweight="bold", color="#b22222")
    ax1.set_xlim(-420, 420); ax1.set_ylim(-290, 290); ax1.set_aspect("equal"); ax1.grid(True, ls=":", alpha=0.35)
    ax1.set_title("TOP INTERNAL LAYOUT: v03 CARRIER FABRICATION (760 x 520 x 65 mm)", fontsize=9.4, fontweight="bold", color="#1b365d")
    ax1.set_xlabel("X [mm]"); ax1.set_ylabel("Y [mm]")

    # Right: Enlarged Detail of Annex F 6-Magnet + 2-Dowel-Pin Breakaway Socket
    ax2 = axes[1]
    ax2.add_patch(patches.Circle((0, 0), 42, facecolor="#dbe6f2", edgecolor="#1b365d", lw=2.0))
    ax2.add_patch(patches.Circle((0, 0), 12, facecolor="white", edgecolor="#1b365d", lw=1.4))
    for k in range(6):
        ang = k * (2.0 * np.pi / 6.0)
        ax2.add_patch(patches.Circle((28 * np.cos(ang), 28 * np.sin(ang)), 6, facecolor="#c00000", edgecolor="#111", lw=1.0))
    for dy in (-18, 18):
        ax2.add_patch(patches.Circle((0, dy), 3.2, facecolor="#1b7837", edgecolor="#111", lw=1.0))
    ax2.add_patch(patches.Rectangle((-22, -4), 8, 8, facecolor="#d95f02", edgecolor="#111", lw=1.0))
    ax2.annotate("6x N52 Magnets\n(D=12mm, 18 N·m)", xy=(28, 0), xytext=(32, 34), fontsize=7.5, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000"))
    ax2.annotate("2x Steel Dowel Pins\n(Repeatability ±0.2°)", xy=(0, 18), xytext=(-48, 36), fontsize=7.5, color="#1b7837", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1b7837"))
    ax2.annotate("Hall Detach Sensor\n(<1ms Motor Cutoff)", xy=(-18, 0), xytext=(-52, -38), fontsize=7.5, color="#d95f02", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#d95f02"))
    ax2.set_xlim(-58, 62); ax2.set_ylim(-55, 55); ax2.set_aspect("equal"); ax2.grid(True, ls=":", alpha=0.35)
    ax2.set_title("DETAIL B: ANNEX F 6-MAGNET BREAKAWAY SOCKET (SCALE 2:1)", fontsize=9.2, fontweight="bold", color="#1b365d")
    ax2.set_xlabel("Local X [mm]"); ax2.set_ylabel("Local Y [mm]")

    fig.suptitle("DWG ISO-PT-006 — v03 CARRIER INTERNAL PACKAGING & ANNEX F MAGNETIC SOCKET DETAIL", fontsize=10.8, fontweight="bold", color="#1b365d")
    plt.tight_layout()
    out6 = FIGS / "cad_dwg06_v03_carrier_fabrication_detail.png"
    fig.savefig(out6, dpi=210, bbox_inches="tight", facecolor="white"); plt.close(fig)
    print(f"Generated: {out6}")


if __name__ == "__main__":
    main()
