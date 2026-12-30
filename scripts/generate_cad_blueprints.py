#!/usr/bin/env python3
"""
Generate 4 publication-grade technical CAD engineering blueprint drawings (cad_dwg01..04)
directly from build123d STL meshes + cad_properties.json, and print compact numerical
digests + installed Persian fonts for Phase 1-5 Persian LaTeX report authoring.
"""

import json
import math
import os
import shutil
import subprocess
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
FIGS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": "#1b365d",
    "axes.linewidth": 0.9,
})


def save_bp(fig, name: str):
    dst = FIGS / name
    tmp = FIGS / f".tmp_{name}"
    fig.savefig(tmp, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    os.replace(tmp, dst)


def add_title_block(fig, dwg_no: str, title: str, scale: str, subtitle: str):
    rect = patches.Rectangle((0.012, 0.012), 0.976, 0.976, transform=fig.transFigure,
                             fill=False, edgecolor="#1b365d", linewidth=1.6)
    fig.patches.append(rect)
    tb = patches.Rectangle((0.635, 0.012), 0.353, 0.088, transform=fig.transFigure,
                           facecolor="#f4f7fb", edgecolor="#1b365d", linewidth=1.2)
    fig.patches.append(tb)
    fig.text(0.645, 0.076, f"DWG NO: {dwg_no}   |   SCALE: {scale}   |   UNITS: mm", fontsize=7.6, fontweight="bold", color="#1b365d")
    fig.text(0.645, 0.052, title, fontsize=8.4, fontweight="bold", color="#111111")
    fig.text(0.645, 0.026, f"{subtitle}  |  BS ISO 19206-2:2018  |  M. R. Fekri", fontsize=7.1, color="#333333")


def load_positioned_parts(cad_dir: Path, lean_deg: float = 5.0):
    props = json.loads((cad_dir / "cad_properties.json").read_text())
    dims = props["dimensions"]
    pdir = cad_dir / "parts"
    h_hip = dims["hip_from_road"]
    p2w = dims["pelvis_to_waist"]
    th = dims["torso_h"]
    sh_y = dims["shoulder_half"]
    hh_y = dims["hip_half"]
    lt, ls = dims["thigh_len"], dims["shin_len"]
    la1, la2 = dims["upper_arm_len"], dims["lower_arm_len"]
    lean = math.radians(lean_deg)
    c_l, s_l = math.cos(lean), math.sin(lean)

    def rot_y(pts, angle_rad):
        ca, sa = math.cos(angle_rad), math.sin(angle_rad)
        out = pts.copy()
        out[..., 0] = ca * pts[..., 0] + sa * pts[..., 2]
        out[..., 2] = -sa * pts[..., 0] + ca * pts[..., 2]
        return out

    torso_base = np.array([0.0, 0.0, h_hip + p2w])
    world_map = {
        "carrier": (np.array([0.0, 0.0, 0.0]), 0.0),
        "pelvis": (np.array([0.0, 0.0, h_hip]), 0.0),
        "torso": (torso_base, lean),
        "head": (torso_base + np.array([th * s_l, 0.0, th * c_l]), lean * 0.4),
        "hair": (torso_base + np.array([th * s_l, 0.0, th * c_l]), lean * 0.4),
        "thigh_l": (np.array([0.0, hh_y, h_hip]), 0.0),
        "thigh_r": (np.array([0.0, -hh_y, h_hip]), 0.0),
        "shin_l": (np.array([0.0, hh_y, h_hip - lt]), 0.0),
        "shin_r": (np.array([0.0, -hh_y, h_hip - lt]), 0.0),
        "foot_l": (np.array([0.0, hh_y, h_hip - lt - ls]), 0.0),
        "foot_r": (np.array([0.0, -hh_y, h_hip - lt - ls]), 0.0),
        "arm_upper_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l]), 0.0),
        "arm_upper_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l]), 0.0),
        "arm_lower_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1]), 0.0),
        "arm_lower_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l - la1]), 0.0),
        "hand_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1 - la2 * 0.88]), 0.0),
        "hand_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l - la1 - la2 * 0.88]), 0.0),
    }

    loaded = {}
    for pname, (off, ang) in world_map.items():
        sf = pdir / f"{pname}.stl"
        if not sf.exists():
            continue
        m = trimesh.load(str(sf), force="mesh")
        if len(m.faces) == 0:
            continue
        tris = m.triangles.copy()
        norms = m.face_normals.copy()
        if abs(ang) > 1e-6:
            tris = rot_y(tris, ang)
            norms = rot_y(norms, ang)
        tris = tris + off
        loaded[pname] = (tris, norms)
    return loaded, props


def render_ortho_mesh(ax, loaded: dict, view: str, colors: dict, alpha: float = 0.92, scale_mm: float = 1000.0, explode: dict | None = None):
    polys, fcols, depths = [], [], []
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    for pname, (tris, norms) in loaded.items():
        t = tris.copy()
        if explode and pname in explode:
            t = t + np.array(explode[pname])
        if view == "side":  # X-Z looking from -Y
            keep = norms[:, 1] <= 0.15
            t2 = t[keep][:, :, [0, 2]] * scale_mm
            d = -t[keep][:, :, 1].mean(axis=1)
        elif view == "front":  # Y-Z looking from +X
            keep = norms[:, 0] >= -0.15
            t2 = t[keep][:, :, [1, 2]] * scale_mm
            d = t[keep][:, :, 0].mean(axis=1)
        elif view == "top":  # X-Y looking from +Z
            keep = norms[:, 2] >= -0.15
            t2 = t[keep][:, :, [0, 1]] * scale_mm
            d = t[keep][:, :, 2].mean(axis=1)
        else:  # isometric 3D
            az, el = math.radians(-42), math.radians(20)
            u_vec = np.array([-math.sin(az), math.cos(az), 0.0])
            v_vec = np.array([-math.sin(el) * math.cos(az), -math.sin(el) * math.sin(az), math.cos(el)])
            w_vec = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
            keep = (norms @ w_vec) >= -0.10
            tk = t[keep]
            t2 = np.stack([tk @ u_vec, tk @ v_vec], axis=-1) * scale_mm
            d = (tk @ w_vec).mean(axis=1)

        nk = norms[keep]
        if len(t2) == 0:
            continue
        base_rgb = np.array(matplotlib.colors.to_rgb(colors.get(pname, "#b8c9dc")))
        shade = 0.62 + 0.38 * np.clip(nk @ light, 0.0, 1.0)
        rgb = np.clip(base_rgb[None, :] * shade[:, None], 0.0, 1.0)
        rgba = np.column_stack([rgb, np.full(len(rgb), alpha)])
        polys.extend(t2)
        fcols.extend(rgba)
        depths.extend(d)

    order = np.argsort(depths)
    pc = PolyCollection([polys[i] for i in order], facecolors=[fcols[i] for i in order],
                        edgecolors=(0.12, 0.22, 0.36, 0.22), linewidths=0.28)
    ax.add_collection(pc)
    ax.autoscale_view()
    ax.set_aspect("equal", adjustable="box")


def dim_line(ax, p1, p2, label, offset=(0, 0), fontsize=7.8, color="#b22222"):
    x1, y1 = p1[0] + offset[0], p1[1] + offset[1]
    x2, y2 = p2[0] + offset[0], p2[1] + offset[1]
    ax.plot([p1[0], x1], [p1[1], y1], color=color, lw=0.65, ls=":")
    ax.plot([p2[0], x2], [p2[1], y2], color=color, lw=0.65, ls=":")
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.95, shrinkA=0, shrinkB=0))
    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    rot = 90 if abs(x2 - x1) < abs(y2 - y1) else 0
    ax.text(mx, my, label, fontsize=fontsize, color=color, fontweight="bold",
            ha="center", va="center", rotation=rot,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.2, alpha=0.92))


def make_dwg01(loaded, props):
    cad_colors = {
        "carrier": "#7a869a", "pelvis": "#4f81bd", "torso": "#5b6d82",
        "head": "#d9b99b", "hair": "#333333",
        "thigh_l": "#4f81bd", "thigh_r": "#4f81bd", "shin_l": "#6baed6", "shin_r": "#6baed6",
        "foot_l": "#666666", "foot_r": "#666666",
        "arm_upper_l": "#5b6d82", "arm_upper_r": "#5b6d82",
        "arm_lower_l": "#5b6d82", "arm_lower_r": "#5b6d82",
        "hand_l": "#d9b99b", "hand_r": "#d9b99b",
    }
    fig = plt.figure(figsize=(14.0, 8.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.15, 1.15, 0.95], left=0.04, right=0.97, top=0.93, bottom=0.13, wspace=0.20)

    # Side View (X-Z)
    ax1 = fig.add_subplot(gs[0, 0])
    render_ortho_mesh(ax1, loaded, "side", cad_colors)
    ax1.axhline(0, color="#1b365d", lw=1.3)
    ax1.axhline(550, color="#cc0000", lw=0.9, ls="--")
    ax1.text(-420, 575, "Bumper Hazard Datum z = 550 mm", fontsize=7.2, color="#cc0000")
    ax1.axvline(0, color="#1b365d", lw=0.6, ls="-.")
    # 5 deg torso lean indicator
    ax1.plot([0, 75], [1023, 1880], color="#008080", lw=1.0, ls="--")
    ax1.annotate("Torso Lean: 5°\n(85°±2° per Table A.1)", xy=(45, 1450), xytext=(180, 1470),
                 fontsize=7.4, color="#006666", fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#006666", lw=0.9))
    dim_line(ax1, (140, 0), (140, 1800), "1800 ± 20", offset=(250, 0))
    dim_line(ax1, (110, 0), (110, 923), "H-Pt 923 ± 20", offset=(140, 0))
    dim_line(ax1, (-380, 0), (-380, 65), "Sled 65", offset=(-95, 0))
    dim_line(ax1, (-117, 1320), (118, 1320), "Torso 235±10", offset=(0, 320))
    ax1.set_xlim(-560, 510); ax1.set_ylim(-90, 1950)
    ax1.set_title("SIDE ELEVATION (X-Z) — ISO Clause 5.6.1 & Table A.1", fontsize=9.0, fontweight="bold", color="#1b365d")
    ax1.set_xlabel("Longitudinal X [mm]"); ax1.set_ylabel("Road-Referenced Height Z [mm]"); ax1.grid(True, ls=":", alpha=0.4)

    # Front View (Y-Z)
    ax2 = fig.add_subplot(gs[0, 1])
    render_ortho_mesh(ax2, loaded, "front", cad_colors)
    ax2.axhline(0, color="#1b365d", lw=1.3)
    ax2.axvline(0, color="#1b365d", lw=0.6, ls="-.")
    dim_line(ax2, (-250, 1500), (250, 1500), "Shoulder Width 500 ± 20", offset=(0, 345))
    dim_line(ax2, (250, 0), (250, 1500), "Shoulder H 1500 ± 20", offset=(150, 0))
    dim_line(ax2, (-85, 1690), (85, 1690), "Head W 170±10", offset=(0, 105))
    dim_line(ax2, (-91, 923), (91, 923), "Hip 182", offset=(0, -145))
    dim_line(ax2, (-260, 0), (260, 0), "Carrier W 520", offset=(0, -68))
    ax2.set_xlim(-470, 510); ax2.set_ylim(-120, 1950)
    ax2.set_title("FRONT ELEVATION (Y-Z) — Symmetric Articulation Plane", fontsize=9.0, fontweight="bold", color="#1b365d")
    ax2.set_xlabel("Lateral Y [mm]"); ax2.set_ylabel("Height Z [mm]"); ax2.grid(True, ls=":", alpha=0.4)

    # Top View (X-Y) + Summary Spec Box
    ax3 = fig.add_subplot(gs[0, 2])
    render_ortho_mesh(ax3, loaded, "top", cad_colors)
    dim_line(ax3, (-380, -260), (380, -260), "Carrier Length 760", offset=(0, -120))
    dim_line(ax3, (380, -260), (380, 260), "Carrier W 520", offset=(105, 0))
    ax3.set_xlim(-520, 580); ax3.set_ylim(-480, 460)
    ax3.set_title("TOP PLAN VIEW (X-Y)", fontsize=9.0, fontweight="bold", color="#1b365d")
    ax3.set_xlabel("X [mm]"); ax3.set_ylabel("Y [mm]"); ax3.grid(True, ls=":", alpha=0.4)

    mp = props["mass_properties"]
    spec_txt = (
        f"NORMATIVE SPEC SUMMARY (mechA_hip v02)\n"
        f"• Height Datum: Road surface (z = 0)\n"
        f"• Total Solid CAD Mass: {mp['total_mass_kg']} kg\n"
        f"• Pedestrian Dummy Mass: {mp['dummy_only_mass_kg']} kg\n"
        f"• Hard Mass (z > 550 mm): {mp['hard_mass_above_bumper_kg']} kg\n"
        f"• System CoM [m]: {mp['center_of_mass_m']}\n"
        f"• Clothing: Annex B.2.1 (Long-sleeve black,\n"
        f"  blue jeans, black hair cap, matte skin)\n"
        f"• Breakaway: Annex F Magnetic Locking"
    )
    fig.text(0.035, 0.022, spec_txt, fontsize=7.2, family="monospace",
             bbox=dict(facecolor="#f8fafd", edgecolor="#1b365d", boxstyle="round,pad=0.4"))

    add_title_block(fig, "ISO-PT-001", "GENERAL ARRANGEMENT: ADULT PT + LOW-PROFILE CARRIER", "1:15", "3-View Orthographic Blueprint")
    save_bp(fig, "cad_dwg01_iso_general_arrangement.png")


def make_dwg02_carrier_section():
    fig = plt.figure(figsize=(13.8, 7.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], left=0.05, right=0.96, top=0.91, bottom=0.15, wspace=0.22)

    # Panel 1: Detailed Cross-Section A-A of Over-Runnable Hollow Carrier + Magnetic Breakaway Mast
    ax1 = fig.add_subplot(gs[0, 0])
    # Outer trapezoidal shell (5 mm composite wall)
    outer_x = [-260, 260, 190, -190, -260]
    outer_z = [0, 0, 65, 65, 0]
    inner_x = [-242, 242, 182, -182, -242]
    inner_z = [6, 6, 59, 59, 6]
    ax1.fill(outer_x, outer_z, facecolor="#9ab0c7", edgecolor="#1b365d", lw=1.6, hatch="///", label="5 mm Hollow FRP/ABS Shell")
    ax1.fill(inner_x, inner_z, facecolor="white", edgecolor="#1b365d", lw=1.1)
    # Drive motor + LiFePO4 battery pack inside cavity
    ax1.add_patch(patches.Rectangle((-120, 8), 115, 42, facecolor="#2c7fb8", edgecolor="#111", lw=1.1, label="BLDC Drive Motor + Gearbox"))
    ax1.add_patch(patches.Rectangle((10, 8), 115, 40, facecolor="#2ca02c", edgecolor="#111", lw=1.1, label="LiFePO4 Battery + ESC"))
    # Guide wheels
    for wx in (-150, 150):
        ax1.add_patch(patches.Circle((wx, 22), 22, facecolor="#444", edgecolor="#111", lw=1.1))
        ax1.add_patch(patches.Circle((wx, 22), 6, facecolor="#ddd", edgecolor="#111", lw=0.8))
    # Rear mast + Annex F Magnetic Quick-Release Coupling
    ax1.add_patch(patches.Rectangle((-20, 65), 40, 14, facecolor="#d95f02", edgecolor="#111", lw=1.1, label="Annex F Magnetic Locking Base"))
    ax1.add_patch(patches.Rectangle((-12, 79), 24, 160, facecolor="#8da0cb", edgecolor="#1b365d", lw=1.1, label="Hollow FRP Rear Mast (OD=24, t=2mm)"))
    ax1.add_patch(patches.Rectangle((-8, 79), 16, 160, facecolor="white", edgecolor="#1b365d", lw=0.6, ls="--"))
    # Stabilizing cables (Annex F)
    ax1.plot([-12, -165], [220, 65], color="#333", lw=1.2, ls="--", label="Annex F Stabilizing Cables")
    ax1.plot([12, 165], [220, 65], color="#333", lw=1.2, ls="--")
    # Tire over-run illustration
    ax1.annotate("18° Over-Run Ramp\n(Vehicle Tire Safe)", xy=(-225, 33), xytext=(-320, 130),
                 fontsize=7.8, fontweight="bold", color="#1b365d",
                 arrowprops=dict(arrowstyle="->", color="#1b365d", lw=1.0))
    ax1.annotate("Magnetic Breakaway\n(18 N·m hold; releases @ impact)", xy=(20, 72), xytext=(120, 145),
                 fontsize=7.8, fontweight="bold", color="#b22222",
                 arrowprops=dict(arrowstyle="->", color="#b22222", lw=1.0))
    ax1.axhline(0, color="black", lw=1.5)
    dim_line(ax1, (-260, 0), (260, 0), "Carrier Width 520 mm", offset=(0, -34))
    dim_line(ax1, (260, 0), (190, 65), "H = 65 mm", offset=(62, 0))
    dim_line(ax1, (-120, 50), (125, 50), "Protected Drive Bay (z < 52 mm)", offset=(0, 160), color="#006666")
    ax1.set_xlim(-350, 385); ax1.set_ylim(-60, 265); ax1.set_aspect("equal")
    ax1.set_title("SECTION A-A: OVER-RUNNABLE CARRIER & ANNEX F INTERFACE", fontsize=9.2, fontweight="bold", color="#1b365d")
    ax1.set_xlabel("Lateral Y [mm]"); ax1.set_ylabel("Height Z [mm]")
    ax1.legend(loc="upper left", fontsize=7.0, framealpha=0.95); ax1.grid(True, ls=":", alpha=0.4)

    # Panel 2: Top Plan Layout of Carrier + Transmission Coupling
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.add_patch(patches.Rectangle((-380, -260), 760, 520, facecolor="#eef3f8", edgecolor="#1b365d", lw=1.6))
    ax2.add_patch(patches.Rectangle((-350, -190), 700, 380, facecolor="white", edgecolor="#1b365d", lw=1.0, ls="--"))
    # Drive bay & 4 wheels
    ax2.add_patch(patches.Rectangle((-120, -70), 240, 140, facecolor="#cce5ff", edgecolor="#1b365d", lw=1.2))
    ax2.text(0, 0, "Carrier Drive Motor\n+ LiFePO4 + Crank/Pulley\n(Zero Upper Mass)", ha="center", va="center", fontsize=7.8, fontweight="bold", color="#1b365d")
    for wx in (-260, 260):
        for wy in (-150, 150):
            ax2.add_patch(patches.Rectangle((wx - 22, wy - 12), 44, 24, facecolor="#444", edgecolor="#111"))
    # Rear mast & foot clearance channels
    ax2.add_patch(patches.Circle((-190, 0), 22, facecolor="#d95f02", edgecolor="#111", lw=1.1))
    ax2.text(-190, -45, "Mast Socket", ha="center", fontsize=7.3, color="#b22222", fontweight="bold")
    for fy, flbl in [(91, "Left Foot Swing Path"), (-91, "Right Foot Swing Path")]:
        ax2.add_patch(patches.Rectangle((-140, fy - 48), 280, 96, facecolor="#e5f5e0", edgecolor="#2ca02c", lw=1.0, ls="-.", alpha=0.55))
        ax2.text(200, fy, flbl, va="center", fontsize=7.2, color="#1b7837", fontweight="bold")
    dim_line(ax2, (-380, -260), (380, -260), "760 mm", offset=(0, -52))
    dim_line(ax2, (380, -260), (380, 260), "520 mm", offset=(55, 0))
    ax2.set_xlim(-460, 500); ax2.set_ylim(-360, 330); ax2.set_aspect("equal")
    ax2.set_title("TOP PLAN: INTERNAL DRIVE BAY & FOOT CLEARANCE CHANNELS", fontsize=9.2, fontweight="bold", color="#1b365d")
    ax2.set_xlabel("Longitudinal X [mm]"); ax2.set_ylabel("Lateral Y [mm]"); ax2.grid(True, ls=":", alpha=0.4)

    add_title_block(fig, "ISO-PT-002", "LOW-PROFILE OVER-RUNNABLE CARRIER & ANNEX F INTERFACE", "1:8", "Cross-Section & Top Layout")
    save_bp(fig, "cad_dwg02_carrier_interface_section.png")


def make_dwg03_mechanisms_comparison():
    fig = plt.figure(figsize=(14.4, 7.8))
    gs = fig.add_gridspec(1, 4, left=0.04, right=0.97, top=0.89, bottom=0.14, wspace=0.16)
    configs = [
        ("mechA_hip", "A0: Hip-Only Linkage\n(ISO D.1 Preferred)", "30 parts | J2=225.5s\nHard>0.55m = 0.43 kg", "#2ca02c"),
        ("mechA",     "A: 2-Stage Linkage\n(Carrier Motor)",     "62 parts | J2=456.5s\nHard>0.55m = 0.64 kg", "#1f4e79"),
        ("mechB",     "B: Belt/Cable Pulley\n(Carrier Motor)",   "56 parts | J2=429.0s\nHard>0.55m = 0.62 kg", "#008080"),
        ("mechC",     "C: Direct Joint Servos\n(In-Body Act.)",  "42 parts | J2=525.0s\nHard>0.55m = 4.05 kg!", "#c00000"),
    ]
    for idx, (m, ttl, sub, col) in enumerate(configs):
        ax = fig.add_subplot(gs[0, idx])
        loaded, _ = load_positioned_parts(LOCAL / f"S1_{m}_v02_720p" / "cad")
        # Highlight rigid internal architecture with semi-transparent foam body
        c_soft = {k: "#cfdce8" for k in loaded}
        c_soft["carrier"] = "#778899"
        render_ortho_mesh(ax, loaded, "side", c_soft, alpha=0.55)
        # Overlay internal drivetrain schematic on exact anatomical coordinates
        ax.axhline(550, color="#cc0000", lw=1.1, ls="--")
        ax.text(-350, 575, "z = 550 mm (Bumper)", fontsize=6.7, color="#cc0000")
        # Carrier motor (green safe zone) for A0, A, B
        if m != "mechC":
            ax.add_patch(patches.Rectangle((-90, 12), 180, 42, facecolor="#2ca02c", edgecolor="black", lw=1.0, zorder=8))
            ax.text(0, -55, "Motor in Carrier (SAFE)", ha="center", fontsize=7.0, color="#1b7837", fontweight="bold")
            # Rear transmission path up to pelvis
            ax.plot([-190, -190, 0], [54, 923, 923], color=col, lw=2.4, zorder=9)
            ax.scatter([0], [923], s=55, color=col, edgecolor="black", zorder=10)
            if m == "mechA_hip":
                ax.plot([0, 0], [923, 450], color=col, lw=2.2, zorder=9)
                ax.text(30, 880, "Single Hip Crank\n(Fixed 8° Knee)", fontsize=7.0, color=col, fontweight="bold")
            elif m == "mechA":
                ax.plot([-55, -55, 0], [923, 520, 520], color=col, lw=2.0, ls="-", zorder=9)
                ax.scatter([0], [520], s=42, color=col, edgecolor="black", zorder=10)
                ax.text(30, 720, "2-Stage Pushrod\n(Hip + Knee)", fontsize=7.0, color=col, fontweight="bold")
            elif m == "mechB":
                ax.plot([-25, -25], [923, 520], color=col, lw=1.8, ls="--", zorder=9)
                ax.plot([25, 25], [923, 520], color=col, lw=1.8, ls="--", zorder=9)
                ax.scatter([0, 0], [923, 520], s=60, color="gold", edgecolor="black", zorder=10)
                ax.text(40, 720, "HTD Belt/Pulleys\n(Hip + Knee)", fontsize=7.0, color=col, fontweight="bold")
        else:
            # Heavy servos & torso battery ABOVE z=550mm (RED HAZARD)
            ax.add_patch(patches.Rectangle((-45, 885), 90, 75, facecolor="#c00000", edgecolor="black", lw=1.1, zorder=10))
            ax.add_patch(patches.Rectangle((-35, 490), 70, 62, facecolor="#c00000", edgecolor="black", lw=1.1, zorder=10))
            ax.add_patch(patches.Rectangle((-55, 1100), 110, 85, facecolor="#d95f02", edgecolor="black", lw=1.1, zorder=10))
            ax.text(0, 1270, "Battery + PCB\n(HAZARD)", ha="center", fontsize=7.0, color="#b22222", fontweight="bold")
            ax.text(0, 780, "4x Joint Servos\n(4.05 kg > 0.55m!)", ha="center", fontsize=7.0, color="#b22222", fontweight="bold")

        ax.set_xlim(-380, 360); ax.set_ylim(-100, 1880)
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color=col)
        ax.set_xlabel(sub, fontsize=7.6, fontweight="bold", color="#222")
        if idx == 0:
            ax.set_ylabel("Height Z [mm]")
        ax.grid(True, ls=":", alpha=0.35)

    add_title_block(fig, "ISO-PT-003", "INTERNAL ACTUATION & RIGID HAZARD MASS COMPARISON", "1:18", "4 Candidate Architectures @ 60 km/h")
    save_bp(fig, "cad_dwg03_mechanisms_internal_blueprint.png")


def make_dwg04_exploded_bom(loaded, props):
    fig = plt.figure(figsize=(14.0, 8.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.28, 0.92], left=0.03, right=0.97, top=0.92, bottom=0.13, wspace=0.06)

    ax1 = fig.add_subplot(gs[0, 0])
    explode = {
        "carrier": (0.0, 0.0, -0.32), "pelvis": (0.0, 0.0, 0.02), "torso": (0.0, 0.0, 0.24),
        "head": (0.0, 0.0, 0.48), "hair": (0.0, 0.0, 0.62),
        "thigh_l": (0.0, 0.16, -0.05), "thigh_r": (0.0, -0.16, -0.05),
        "shin_l": (0.0, 0.18, -0.16), "shin_r": (0.0, -0.18, -0.16),
        "foot_l": (0.08, 0.18, -0.25), "foot_r": (0.08, -0.18, -0.25),
        "arm_upper_l": (0.0, 0.26, 0.24), "arm_upper_r": (0.0, -0.26, 0.24),
        "arm_lower_l": (0.0, 0.34, 0.16), "arm_lower_r": (0.0, -0.34, 0.16),
        "hand_l": (0.0, 0.40, 0.06), "hand_r": (0.0, -0.40, 0.06),
    }
    colors = {
        "carrier": "#7a869a", "pelvis": "#4f81bd", "torso": "#5b6d82", "head": "#d9b99b", "hair": "#222222",
        "thigh_l": "#4f81bd", "thigh_r": "#4f81bd", "shin_l": "#6baed6", "shin_r": "#6baed6",
        "foot_l": "#666666", "foot_r": "#666666", "arm_upper_l": "#5b6d82", "arm_upper_r": "#5b6d82",
        "arm_lower_l": "#5b6d82", "arm_lower_r": "#5b6d82", "hand_l": "#d9b99b", "hand_r": "#d9b99b",
    }
    render_ortho_mesh(ax1, loaded, "iso", colors, alpha=0.92, explode=explode)

    # Project 3D anchor points to isometric 2D to draw numbered BOM balloons
    az, el = math.radians(-42), math.radians(20)
    u_vec = np.array([-math.sin(az), math.cos(az), 0.0])
    v_vec = np.array([-math.sin(el) * math.cos(az), -math.sin(el) * math.sin(az), math.cos(el)])

    def iso_pt(xyz):
        p = np.array(xyz)
        return float(p @ u_vec) * 1000.0, float(p @ v_vec) * 1000.0

    callouts = [
        ("1", (0.0, 0.0, 2.38),   (-420, 2240)),
        ("2", (0.0, 0.0, 2.15),   (450, 2040)),
        ("3", (0.0, 0.0, 1.56),   (-480, 1650)),
        ("4", (0.0, 0.56, 1.52),  (580, 1520)),
        ("5", (0.0, 0.0, 0.96),   (-460, 1080)),
        ("6", (0.0, 0.25, 0.65),  (520, 740)),
        ("7", (0.0, -0.27, 0.16), (-500, 320)),
        ("8", (0.08, 0.27, -0.18),(520, -10)),
        ("9", (0.0, 0.0, -0.26),  (-480, -240)),
    ]
    for num, p3, txt_xy in callouts:
        px, py = iso_pt(p3)
        ax1.annotate(num, xy=(px, py), xytext=txt_xy,
                     fontsize=8.2, fontweight="bold", color="#1b365d", ha="center", va="center",
                     bbox=dict(boxstyle="circle,pad=0.28", facecolor="#fff4cc", edgecolor="#1b365d", lw=1.1),
                     arrowprops=dict(arrowstyle="->", color="#1b365d", lw=0.9))

    ax1.set_xlim(-640, 700); ax1.set_ylim(-440, 2400)
    ax1.set_title("ISOMETRIC EXPLODED ASSEMBLY (mechA_hip v02 — build123d)", fontsize=9.4, fontweight="bold", color="#1b365d")
    ax1.axis("off")

    # Right panel: Structured Engineering Parts Callout Table + Mass Properties
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.axis("off")
    per = props["mass_properties"]["per_part"]
    tbl_data = [
        ["1", "Black Hair Cap (Annex B.2.1)", "Matte Textile/PE", "1", f"{per.get('hair', {}).get('mass_kg', 0.12):.2f}"],
        ["2", "Head & Neck Module (260x170)", "EPP Foam + Skin", "1", f"{per['head']['mass_kg']:.2f}"],
        ["3", "Torso Shell + FRP Spine (5°)", "EPP 29 + FRP", "1", f"{per['torso']['mass_kg']:.2f}"],
        ["4", "Long-Sleeve Arms + Skin Hands", "EPP + Elastomer", "2", f"{per['arm_upper_l']['mass_kg']*2 + per['arm_lower_l']['mass_kg']*2 + per.get('hand_l', {}).get('mass_kg', 0.13)*2:.2f}"],
        ["5", "Pelvis Block + Hip Crank Plate", "EPP + 4mm Al6061", "1", f"{per['pelvis']['mass_kg']:.2f}"],
        ["6", "Articulated Thighs (Hip Pivot)", "EPP + FRP Tube", "2", f"{per['thigh_l']['mass_kg']*2:.2f}"],
        ["7", "Shins (Fixed 8° Knee, ISO D.1)", "EPP + FRP Tube", "2", f"{per['shin_l']['mass_kg']*2:.2f}"],
        ["8", "Matte Gray Sneakers (Low-Clip)", "Soft EVA/Rubber", "2", f"{per['foot_l']['mass_kg']*2:.2f}"],
        ["9", "Hollow Over-Runnable Carrier", "5mm FRP + BLDC", "1", f"{per['carrier']['mass_kg']:.2f}"],
    ]
    tbl = ax2.table(cellText=tbl_data, colLabels=["No", "Subsystem / Part", "Material", "Qty", "Mass[kg]"],
                    loc="upper center", cellLoc="center", colWidths=[0.07, 0.42, 0.24, 0.08, 0.14])
    tbl.auto_set_font_size(False); tbl.set_fontsize(7.6); tbl.scale(1.0, 1.55)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#1b365d")
        if r == 0:
            cell.set_facecolor("#1b365d"); cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f4f7fb")
    mp = props["mass_properties"]
    note = (
        f"MASS & STABILITY VERIFICATION (build123d Solid Kernel)\n"
        f"• Total Assembly Mass (incl. Carrier):  {mp['total_mass_kg']:.2f} kg\n"
        f"• Pedestrian Dummy Only:                {mp['dummy_only_mass_kg']:.2f} kg\n"
        f"• Rigid Hazard Mass above z = 0.55 m:   {mp['hard_mass_above_bumper_kg']:.2f} kg\n"
        f"• Center of Mass (X, Y, Z) [m]:         {mp['center_of_mass_m']}\n"
        f"• Breakaway Fasteners: 6x Neodymium Magnetic / Velcro (0 tools)"
    )
    ax2.text(0.02, 0.16, note, transform=ax2.transAxes, fontsize=7.6, family="monospace",
             bbox=dict(facecolor="#f8fafd", edgecolor="#1b365d", boxstyle="round,pad=0.5"))

    add_title_block(fig, "ISO-PT-004", "EXPLODED ASSEMBLY & SUBSYSTEM CALLOUTS (mechA_hip)", "1:15", "ISO 19206-2 BOM Mapping")
    save_bp(fig, "cad_dwg04_exploded_bom_balloons.png")


def print_digest_for_ai():
    print("\n================ PERSIAN FONTS ON MACOS ================")
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", ":lang=fa", "family"], capture_output=True, text=True).stdout
        fams = sorted({line.split(",")[0].strip() for line in out.splitlines() if line.strip()})
        print("Detected Persian fonts:", fams[:25])
    else:
        print("fc-list not found; checking /Library/Fonts and ~/Library/Fonts")
        for d in (Path("/Library/Fonts"), Path.home() / "Library/Fonts", Path("/System/Library/Fonts/Supplemental")):
            if d.exists():
                hits = [p.name for p in d.iterdir() if any(k in p.name.lower() for k in ("vazir", "zar", "nazanin", "yas", "geeza", "arial", "tahoma", "badr", "lotus", "mitra", "sahel", "iran"))]
                if hits:
                    print(f"  {d}: {sorted(hits)[:15]}")

    print("\n================ NUMERICAL DIGEST FOR REPORT ANALYSIS ================")
    # 1. Convergence (fig03)
    c3 = pd.read_csv(AI_TABS / "fig03_nsga2_convergence.csv")
    print("\n[fig03 Convergence Gen 1 -> Gen 40]")
    for m, g in c3.groupby("mechanism"):
        g1, g40 = g[g["generation"] == 1].iloc[0], g[g["generation"] == 40].iloc[0]
        print(f"  {m}: score_min {g1['score_min']}->{g40['score_min']} | J1_min {g1['J1_min']}->{g40['J1_min']} | feas% {g1['feasible_pct']}->{g40['feasible_pct']}")

    # 2. Top Correlations (fig07)
    c7 = pd.read_csv(AI_TABS / "fig07_correlation_heatmap.csv").set_index("variable")
    print("\n[fig07 Top Pearson Correlations with weighted_score & J1_impact]")
    print("  weighted_score:", c7["weighted_score"].drop("weighted_score").sort_values(key=abs, ascending=False).head(6).to_dict())
    print("  J1_impact:     ", c7["J1_impact"].drop("J1_impact").sort_values(key=abs, ascending=False).head(6).to_dict())

    # 3. Tornado (fig13)
    c13 = pd.read_csv(AI_TABS / "fig13_tornado_sensitivity.csv").sort_values("swing", ascending=False)
    print("\n[fig13 Tornado Top Factors (MechB - MechA)]")
    print(c13.head(5).to_string(index=False))

    # 4. Impact & AEB physics at 40 and 60 km/h (fig14)
    c14 = pd.read_csv(AI_TABS / "fig14_impact_and_aeb_physics.csv")
    print("\n[fig14 Impact & AEB @ 40 & 60 km/h]")
    print(c14[c14["v_car_kmh"].isin([30.0, 40.0, 50.0, 60.0])].to_string(index=False))

    # 5. Tipping stability (fig16)
    c16 = pd.read_csv(AI_TABS / "fig16_tipping_stability.csv")
    print("\n[fig16 Tipping Stability SF Summary]")
    print(f"  min_SF={c16['tipping_SF'].min()} | SF@accel=3.0,wind=10.9={c16[(c16['carrier_accel_ms2'].between(2.8,3.2)) & (c16['crosswind_ms'].between(10,12))]['tipping_SF'].tolist()}")
    print("  Sample rows:")
    print(c16[c16["carrier_accel_ms2"].isin([0.5, 2.5, 4.5, 6.0]) & c16["crosswind_ms"].isin([0.0, 8.2, 13.6])].head(10).to_string(index=False))

    # 6. BOM totals
    print("\n[BOM Totals]")
    for m in ("mechA", "mechB", "mechC"):
        b = pd.read_csv(AI_TABS / f"bom_{m}.csv")
        print(f"  {m}: qty={int(b['qty'].sum())} | mass={b['total_mass_kg'].sum():.2f} kg | EUR={b['cost_eur'].sum():.0f} | MToman={b['cost_mtoman_est'].sum():.1f}")

    # 7. Resolution 640 vs 1280 (fig15)
    f15 = AI_TABS / "fig15_resolution_640_vs_1280.csv"
    if f15.exists():
        print("\n[fig15 640 vs 1280]")
        print(pd.read_csv(f15).to_string(index=False))


def main():
    loaded_hip, props_hip = load_positioned_parts(LOCAL / "S1_mechA_hip_v02_720p" / "cad", lean_deg=5.0)
    make_dwg01(loaded_hip, props_hip)
    print("Generated cad_dwg01_iso_general_arrangement.png")
    make_dwg02_carrier_section()
    print("Generated cad_dwg02_carrier_interface_section.png")
    make_dwg03_mechanisms_comparison()
    print("Generated cad_dwg03_mechanisms_internal_blueprint.png")
    make_dwg04_exploded_bom(loaded_hip, props_hip)
    print("Generated cad_dwg04_exploded_bom_balloons.png")
    print_digest_for_ai()


if __name__ == "__main__":
    main()
