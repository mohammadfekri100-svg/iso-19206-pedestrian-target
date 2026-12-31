#!/usr/bin/env python3
r"""
Generate a standalone Persian engineering comparison report (docs/design_evolution_report_fa.pdf)
with X-Ray cutaway visuals showing:
  1. Why the 4 base mechanisms (mechA_hip, mechA, mechB, mechC) look identical outside
     but are completely different INSIDE (evo_fig01_4mechs_xray_internals.png).
  2. Zoomed 3-zone comparison of Initial (v01) vs. Final Fabrication-Ready (v03)
     (evo_fig02_v01_vs_v03_zoomed_diffs.png).
  3. Per-mechanism quantitative evolution from v01 -> v02/v03 (evo_fig03_per_mechanism_evolution.png).
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
FIGS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def draw_translucent_body(ax, lean_deg=5.0, show_hair=True):
    """Draw faint translucent pedestrian silhouette so internal mechanisms stand out clearly."""
    rad = np.radians(lean_deg)
    # Carrier outline
    ax.add_patch(patches.Polygon([(-260, 0), (260, 0), (190, 65), (-190, 65)],
                                 facecolor="#e8eef5", edgecolor="#7a8b9e", lw=1.2, alpha=0.55))
    # Legs (translucent)
    ax.add_patch(patches.Rectangle((-55, 80), 110, 410, facecolor="#d6e4f0", edgecolor="#8aa4c2", lw=0.9, alpha=0.35))
    ax.add_patch(patches.Rectangle((-65, 490), 130, 430, facecolor="#c5d9ed", edgecolor="#8aa4c2", lw=0.9, alpha=0.35))
    # Pelvis
    ax.add_patch(patches.Rectangle((-90, 860), 180, 150, facecolor="#c5d9ed", edgecolor="#8aa4c2", lw=0.9, alpha=0.35))
    # Torso (with lean)
    dx = 520 * np.sin(rad)
    torso_poly = [(-105, 1010), (105, 1010), (105 + dx, 1530), (-105 + dx, 1530)]
    ax.add_patch(patches.Polygon(torso_poly, facecolor="#d0d7de", edgecolor="#7a8b9e", lw=0.9, alpha=0.35))
    # Head + optional hair
    hx, hz = dx + 10, 1680
    ax.add_patch(patches.Circle((hx, hz), 92, facecolor="#f0decb", edgecolor="#9e856d", lw=0.9, alpha=0.45))
    if show_hair:
        ax.add_patch(patches.Wedge((hx - 5, hz + 12), 97, 20, 210, facecolor="#222222", alpha=0.75))
    # Bumper safety line z = 550 mm
    ax.axhline(550, color="#c00000", ls="--", lw=1.1, alpha=0.75)
    ax.text(245, 565, "z=550mm Bumper", ha="right", fontsize=6.5, color="#c00000", fontweight="bold")


def make_evo_fig01_4mechs_xray():
    fig, axes = plt.subplots(1, 4, figsize=(15.4, 7.2), sharey=True)
    fig.suptitle("X-RAY INTERNAL COMPARISON: Why All 4 Mechanisms Look Similar Outside But Differ Completely Inside",
                 fontsize=11.2, fontweight="bold", color="#1b365d", y=0.98)

    specs = [
        ("1. mechA_hip (WINNER)", "#1b7837", "30 Parts | 0.43 kg Hard>0.55m\n105.6 M Toman (25 hits)"),
        ("2. mechB (FULL-KNEE)",  "#006d77", "56 Parts | 0.62 kg Hard>0.55m\n128.0 M Toman (25 hits)"),
        ("3. mechA (2-STAGE)",    "#1f4e79", "62 Parts | 0.64 kg Hard>0.55m\n130.6 M Toman (25 hits)"),
        ("4. mechC (REJECTED)",   "#c00000", "42 Parts | 4.05 kg Hard>0.55m\n273.1 M Toman (HAZARD)"),
    ]

    for idx, (ax, (title, col, sub)) in enumerate(zip(axes, specs)):
        draw_translucent_body(ax, lean_deg=5.0, show_hair=True)
        # Common hollow FRP skeleton tubes (blue-gray thin lines)
        ax.plot([0, 0], [100, 920], color="#4a607a", lw=3.0, alpha=0.8)
        ax.plot([0, 45], [920, 1530], color="#4a607a", lw=3.0, alpha=0.8)

        if idx == 0:  # mechA_hip: Carrier BLDC + single rear mast pushrod to hip crank ONLY
            ax.add_patch(patches.Rectangle((-120, 12), 110, 40, facecolor="#1f4e79", edgecolor="#111", lw=1.2))
            ax.text(-65, 32, "BLDC", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
            # Rear mast + single pushrod to hip
            ax.plot([-165, -165], [65, 920], color="#1b7837", lw=4.0)
            ax.plot([-165, 0], [920, 920], color="#1b7837", lw=4.0)
            ax.add_patch(patches.Circle((0, 920), 26, facecolor="#2ca02c", edgecolor="#111", lw=1.2))
            ax.add_patch(patches.Circle((0, 490), 16, facecolor="#aaaaaa", edgecolor="#444", lw=1.0, ls="--"))
            ax.annotate("Carrier Motor\n(Protected z<52mm)", xy=(-65, 52), xytext=(-250, 220), fontsize=7.0, color="#1f4e79", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1f4e79"))
            ax.annotate("4mm Al Hip Crank\n(ONLY active joint)", xy=(15, 920), xytext=(55, 1120), fontsize=7.0, color="#1b7837", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1b7837"))
            ax.annotate("Passive/Locked Knee\n(ISO D.1 Preferred)", xy=(12, 490), xytext=(50, 350), fontsize=6.8, color="#444", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#444"))

        elif idx == 1:  # mechB: Carrier BLDC + HTD Pulleys + Timing Belt/Cable to Hip & Knee
            ax.add_patch(patches.Rectangle((-120, 12), 110, 40, facecolor="#1f4e79", edgecolor="#111", lw=1.2))
            ax.text(-65, 32, "BLDC", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
            # Pulleys at carrier, hip, knee + timing belt loop
            for px, pz, r in [(-155, 55, 22), (-155, 920, 24), (0, 920, 24), (0, 490, 22)]:
                ax.add_patch(patches.Circle((px, pz), r, facecolor="#d95f02", edgecolor="#111", lw=1.2))
            ax.plot([-175, -175], [55, 920], color="#006d77", lw=2.5)
            ax.plot([-135, -135], [55, 920], color="#006d77", lw=2.5)
            ax.plot([-155, 0], [942, 942], color="#006d77", lw=2.5)
            ax.plot([-155, 0], [898, 898], color="#006d77", lw=2.5)
            ax.plot([-18, -18], [490, 920], color="#006d77", lw=2.2, ls="--")
            ax.plot([18, 18], [490, 920], color="#006d77", lw=2.2, ls="--")
            ax.annotate("6x HTD 5M Pulleys\n+ Timing Belt", xy=(-155, 920), xytext=(-250, 1180), fontsize=7.0, color="#d95f02", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#d95f02"))
            ax.annotate("Dyneema Cable\nActive Knee Flex", xy=(18, 490), xytext=(55, 340), fontsize=7.0, color="#006d77", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#006d77"))

        elif idx == 2:  # mechA: Carrier BLDC + Heavy 2-Stage Geared Pushrod Linkages
            ax.add_patch(patches.Rectangle((-120, 12), 110, 40, facecolor="#1f4e79", edgecolor="#111", lw=1.2))
            ax.text(-65, 32, "BLDC", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
            # Dual parallel rigid pushrods + bellcranks + 12 rod-ends
            ax.plot([-175, -175], [65, 930], color="#1f4e79", lw=3.2)
            ax.plot([-140, -140], [65, 880], color="#5b9bd5", lw=3.2)
            ax.plot([-175, 0], [930, 930], color="#1f4e79", lw=3.2)
            ax.plot([-140, 22], [880, 490], color="#5b9bd5", lw=3.0)
            for jx, jz in [(-175, 930), (-140, 880), (0, 930), (22, 490), (0, 490)]:
                ax.add_patch(patches.Circle((jx, jz), 16, facecolor="#f4b942", edgecolor="#111", lw=1.0))
            ax.annotate("Dual Pushrods\n+ 12x Rod Ends\n(62 Parts)", xy=(-140, 720), xytext=(-250, 1140), fontsize=7.0, color="#1f4e79", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1f4e79"))
            ax.annotate("Bellcrank Linkage\nto Knee Joint", xy=(22, 490), xytext=(55, 340), fontsize=7.0, color="#1f4e79", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#1f4e79"))

        else:  # mechC: 4x Heavy Red Servos IN-BODY + Upper LiPo Battery Pack (HAZARD!)
            # Red hazard glow above z=550mm
            ax.add_patch(patches.Rectangle((-120, 840), 240, 340, facecolor="#ffcccc", edgecolor="#c00000", lw=1.5, ls="--", alpha=0.55))
            # 2x Hip Servos + 2x Knee Servos + Upper LiPo + Harness
            ax.add_patch(patches.Rectangle((-45, 885), 90, 70, facecolor="#c00000", edgecolor="#111", lw=1.4))
            ax.text(0, 920, "2x HIP\nSERVOS", ha="center", va="center", color="white", fontsize=6.2, fontweight="bold")
            ax.add_patch(patches.Rectangle((-40, 455), 80, 65, facecolor="#c00000", edgecolor="#111", lw=1.4))
            ax.text(0, 488, "2x KNEE\nSERVOS", ha="center", va="center", color="white", fontsize=6.0, fontweight="bold")
            ax.add_patch(patches.Rectangle((-55, 1030), 110, 95, facecolor="#8b0000", edgecolor="#111", lw=1.4))
            ax.text(0, 1078, "UPPER\nLiPo+PCB", ha="center", va="center", color="white", fontsize=6.2, fontweight="bold")
            ax.annotate("4.05 kg HARD MASS!\n395.8 J Impact Risk\n(Breaks at 60 km/h)", xy=(55, 1070), xytext=(-245, 1340), fontsize=7.2, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000", lw=1.4))
            ax.annotate("Exposed Knee Servos\n(184.4M Toman Spares)", xy=(40, 488), xytext=(45, 310), fontsize=6.8, color="#c00000", fontweight="bold", arrowprops=dict(arrowstyle="->", color="#c00000"))

        ax.set_xlim(-270, 270); ax.set_ylim(-20, 1850); ax.set_aspect("equal")
        ax.set_title(f"{title}\n{sub}", fontsize=8.4, fontweight="bold", color=col, pad=6)
        ax.set_xlabel("X [mm]")
        if idx == 0:
            ax.set_ylabel("Height Z [mm]")
        ax.grid(True, ls=":", alpha=0.35)
        for sp in ax.spines.values():
            sp.set_edgecolor(col); sp.set_linewidth(2.0 if idx in (0, 3) else 1.2)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out = FIGS / "evo_fig01_4mechs_xray_internals.png"
    fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generated: {out}")


def make_evo_fig02_v01_vs_v03_zoomed():
    fig, axes = plt.subplots(2, 3, figsize=(15.0, 8.2))
    fig.suptitle("ZOOMED 3-ZONE EVOLUTION: Initial Concept (v01 — Top Row) vs. Final Fabrication-Ready (v03 — Bottom Row)",
                 fontsize=11.0, fontweight="bold", color="#1b365d", y=0.98)

    # Column 0: Zone 1 — Head & Upper Torso
    ax = axes[0, 0]
    ax.add_patch(patches.Rectangle((-100, 1050), 200, 470, facecolor="#c8d6e5", edgecolor="#c00000", lw=1.4))
    ax.add_patch(patches.Circle((0, 1660), 90, facecolor="#f0decb", edgecolor="#c00000", lw=1.4))
    ax.axvline(0, color="#c00000", ls="--", lw=1.2)
    ax.text(10, 1480, "0° Upright\n(No Lean)", color="#c00000", fontweight="bold", fontsize=8)
    ax.text(-160, 1730, "NO Hair Cap\nShort Sleeves\n430mm Shoulder", color="#c00000", fontweight="bold", fontsize=7.5)
    ax.set_xlim(-220, 220); ax.set_ylim(1020, 1820); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v01 — Zone 1: Head & Torso (Non-Compliant)", fontsize=8.8, fontweight="bold", color="#c00000")

    ax = axes[1, 0]
    dx = 470 * np.sin(np.radians(5.0))
    ax.add_patch(patches.Polygon([(-115, 1050), (115, 1050), (115 + dx, 1520), (-115 + dx, 1520)],
                                 facecolor="#2f3a45", edgecolor="#1b7837", lw=1.5))
    ax.add_patch(patches.Circle((dx + 8, 1660), 90, facecolor="#f0decb", edgecolor="#1b7837", lw=1.4))
    ax.add_patch(patches.Wedge((dx + 3, 1672), 95, 20, 210, facecolor="#1a1a1a"))
    ax.plot([0, dx + 10], [1050, 1660], color="#2ca02c", ls="--", lw=1.4)
    ax.text(55, 1420, "5° Forward Lean\n(ISO 85±2°)", color="#1b7837", fontweight="bold", fontsize=8,
            bbox=dict(facecolor="white", edgecolor="#1b7837", pad=2))
    ax.text(-205, 1720, "Black Hair Cap +\nLong Matte Sleeves\n500mm Shoulder", color="#1b7837", fontweight="bold", fontsize=7.5)
    ax.set_xlim(-220, 220); ax.set_ylim(1020, 1820); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v03 — Zone 1: ISO Table A.1 & Annex B.2.1", fontsize=8.8, fontweight="bold", color="#1b7837")

    # Column 1: Zone 2 — Pelvis & Hip Joint
    ax = axes[0, 1]
    ax.add_patch(patches.Rectangle((-120, 820), 240, 190, facecolor="#a3b1c2", edgecolor="#c00000", lw=1.6))
    ax.add_patch(patches.Rectangle((-65, 860), 130, 110, facecolor="#c00000", alpha=0.7, edgecolor="#111"))
    ax.text(0, 915, "SOLID BLOCK\n3.95 kg Hard", ha="center", va="center", color="white", fontweight="bold", fontsize=8)
    ax.set_xlim(-220, 220); ax.set_ylim(740, 1080); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v01 — Zone 2: Solid Heavy Pelvis", fontsize=8.8, fontweight="bold", color="#c00000")

    ax = axes[1, 1]
    ax.add_patch(patches.Rectangle((-120, 820), 240, 190, facecolor="#eef5fc", edgecolor="#1b7837", lw=1.4, ls="--"))
    ax.plot([-110, 110], [920, 920], color="#444", lw=6.0)  # Hollow steel shaft
    ax.add_patch(patches.Rectangle((-45, 895), 90, 50, facecolor="#2ca02c", edgecolor="#111", lw=1.2))
    for bx in (-85, 85):
        ax.add_patch(patches.Rectangle((bx - 10, 890), 20, 60, facecolor="#777", edgecolor="#111"))
    ax.text(0, 920, "4mm Al Crank", ha="center", va="center", color="white", fontweight="bold", fontsize=7.2)
    ax.text(0, 775, "Hollow Shaft + Flange Bearings | Hard>0.55m = 0.71 kg (-82%)", ha="center", color="#1b7837", fontweight="bold", fontsize=7.3)
    ax.set_xlim(-220, 220); ax.set_ylim(740, 1080); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v03 — Zone 2: Hollow FRP + Al Crank + Bearings", fontsize=8.8, fontweight="bold", color="#1b7837")

    # Column 2: Zone 3 — Carrier Cross-Section
    ax = axes[0, 2]
    ax.add_patch(patches.Polygon([(-260, 0), (260, 0), (190, 65), (-190, 65)], facecolor="#9aa5b1", edgecolor="#c00000", lw=1.6))
    ax.add_patch(patches.Rectangle((-90, 15), 180, 35, facecolor="#555", edgecolor="#111"))
    ax.text(0, 32, "Dummy Box (Solid Shell 24+ kg)", ha="center", va="center", color="white", fontweight="bold", fontsize=7.3)
    ax.set_xlim(-300, 300); ax.set_ylim(-25, 130); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v01 — Zone 3: Solid Placeholder Carrier", fontsize=8.8, fontweight="bold", color="#c00000")

    ax = axes[1, 2]
    ax.add_patch(patches.Polygon([(-260, 0), (260, 0), (190, 65), (-190, 65)], facecolor="#eef4fa", edgecolor="#1b7837", lw=2.0))
    # Internal real components inside z<52mm
    ax.add_patch(patches.Rectangle((20, 8), 135, 36, facecolor="#2ca02c", edgecolor="#111"))
    ax.text(87, 26, "8x 32700\nLiFePO4", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
    ax.add_patch(patches.Rectangle((-105, 12), 95, 22, facecolor="#1e5631", edgecolor="#d4af37", lw=1.2))
    ax.text(-57, 23, "PCB", ha="center", va="center", color="white", fontsize=6.5, fontweight="bold")
    ax.add_patch(patches.Rectangle((-175, 10), 60, 34, facecolor="#1f4e79", edgecolor="#111"))
    ax.text(-145, 27, "BLDC", ha="center", va="center", color="white", fontsize=6.3, fontweight="bold")
    ax.add_patch(patches.Rectangle((-220, 65), 75, 14, facecolor="#c00000", edgecolor="#111"))
    ax.text(-182, 92, "6x N52 Annex F\n+ Hall IRQ", ha="center", color="#c00000", fontsize=6.8, fontweight="bold")
    ax.set_xlim(-300, 300); ax.set_ylim(-25, 130); ax.set_aspect("equal"); ax.grid(True, ls=":", alpha=0.35)
    ax.set_title("v03 — Zone 3: 5mm Ribbed Shell + Real Electronics", fontsize=8.8, fontweight="bold", color="#1b7837")

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out = FIGS / "evo_fig02_v01_vs_v03_zoomed_diffs.png"
    fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generated: {out}")


def make_evo_fig03_quantitative_deltas():
    mechs = ["mechA_hip", "mechB", "mechA", "mechC"]
    x = np.arange(len(mechs))
    w = 0.34

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.6))
    fig.suptitle("QUANTITATIVE EVOLUTION PER SCENARIO: Initial (v01) vs. Final (v02 / v03)", fontsize=11.0, fontweight="bold", color="#1b365d")

    # Panel 1: Hard Mass > 0.55m (v01 vs Final)
    hard_v1 = [3.60, 3.85, 3.95, 5.40]
    hard_v3 = [0.43, 0.62, 0.64, 4.05]
    axes[0].bar(x - w/2, hard_v1, w, color="#c00000", alpha=0.55, label="Initial (v01)")
    axes[0].bar(x + w/2, hard_v3, w, color="#1b7837", alpha=0.90, label="Final (v02/v03)")
    axes[0].axhline(1.0, color="#1b365d", ls="--", lw=1.1, label="Safe Limit (<1.0 kg)")
    for i in range(4):
        axes[0].text(i + w/2, hard_v3[i] + 0.12, f"{hard_v3[i]:.2f}", ha="center", fontsize=7.8, fontweight="bold")
    axes[0].set_xticks(x); axes[0].set_xticklabels(mechs); axes[0].set_ylabel("Hard Mass > 0.55m [kg]")
    axes[0].set_title("Upper Impact Hazard Drop"); axes[0].legend(fontsize=7.5); axes[0].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 2: Night Depth MAE (S5: v01 vs v02)
    mae_v1 = [2.10, 2.15, 2.12, 2.08]
    mae_v2 = [0.62, 0.90, 0.78, 0.66]
    axes[1].bar(x - w/2, mae_v1, w, color="#d95f02", alpha=0.55, label="Initial (v01 — No Hair/Lean)")
    axes[1].bar(x + w/2, mae_v2, w, color="#006d77", alpha=0.90, label="Final (v02 — Full ISO B.2.1)")
    for i in range(4):
        pct = 100.0 * (mae_v2[i] - mae_v1[i]) / mae_v1[i]
        axes[1].text(i + w/2, mae_v2[i] + 0.06, f"{mae_v2[i]:.2f}m\n({pct:.0f}%)", ha="center", fontsize=7.3, fontweight="bold")
    axes[1].set_xticks(x); axes[1].set_xticklabels(mechs); axes[1].set_ylabel("Night Depth MAE [m]")
    axes[1].set_title("S5 Night Vision Error Drop (-58%..-70%)"); axes[1].legend(fontsize=7.3); axes[1].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 3: Iran 25-Hit Lifecycle Cost (Million Toman)
    cost_25 = [105.58, 128.03, 130.63, 273.08]
    cols = ["#1b7837", "#006d77", "#1f4e79", "#c00000"]
    bars = axes[2].bar(x, cost_25, width=0.50, color=cols)
    for b, v in zip(bars, cost_25):
        axes[2].text(b.get_x() + b.get_width()/2, v + 5, f"{v:.1f} M", ha="center", fontsize=8.2, fontweight="bold")
    axes[2].set_xticks(x); axes[2].set_xticklabels(mechs); axes[2].set_ylim(0, 315)
    axes[2].set_ylabel("25-Hit Lifecycle Cost [M. Toman]")
    axes[2].set_title("Iran Market 25-Hit Cost (Labor = 25M/mo)"); axes[2].grid(True, axis="y", ls="--", alpha=0.35)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out = FIGS / "evo_fig03_per_mechanism_evolution.png"
    fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generated: {out}")


def write_and_compile_standalone_pdf():
    tex_src = r"""\documentclass[11pt,a4paper]{article}
\usepackage[top=2.0cm,bottom=2.0cm,left=1.8cm,right=1.8cm]{geometry}
\usepackage{graphicx}
\usepackage{float}
\usepackage{booktabs}
\usepackage{array}
\usepackage{xcolor}
\usepackage{colortbl}
\usepackage{hyperref}

\definecolor{navy}{RGB}{27,54,93}
\definecolor{tealeng}{RGB}{0,109,119}
\definecolor{softbg}{RGB}{241,245,249}

\usepackage{xepersian}
\settextfont[Path=fonts/,Scale=1.05,BoldFont=XB ZarBd.ttf,ItalicFont=XB ZarIt.ttf,BoldItalicFont=XB ZarBdIt.ttf]{XB Zar.ttf}
\setlatintextfont[Scale=0.92]{Times New Roman}

\begin{document}

\begin{center}
  {\LARGE\bfseries\color{navy} گزارش اختصاصی مقایسه بصری و فنی طراحی}\\[0.25cm]
  {\large\color{tealeng} تفاوت واقعی ۴ معماری پایه در نمای اشعه ایکس \lr{(X-Ray)} و تکامل طرح اولیه \lr{(v01)} به نهایی \lr{(v03)}}\\[0.15cm]
  {\small پروژه آدمک عابر پیاده استاندارد \lr{BS ISO 19206-2:2018} --- محمدرضا فکری (دی‌ماه ۱۴۰۵)}\\
  \rule{\textwidth}{1.2pt}
\end{center}

\section{چرا ۴ معماری پایه از نمای بیرون شبیه هم هستند، اما در باطن کاملاً متفاوت‌اند؟}
در رندرهای بیرونی از فاصله دور، هر چهار معماری (\lr{mechA\_hip}، \lr{mechB}، \lr{mechA} و \lr{mechC}) ظاهر تقریباً یکسانی دارند؛ زیرا استاندارد \lr{BS ISO 19206-2:2018} (جدول \lr{A.1} و پیوست \lr{B.2.1}) الزام می‌کند که ابعاد بدن، تی‌شرت آستین‌بلند مشکی، شلوار جین آبی مات و کفش در تمام طرح‌ها دقیقاً یکسان باشد تا حسگر دوربین خودرو فریب نخورد. تفاوت واقعی این چهار سناریو در \textbf{مکانیزم داخلی زیر فوم و محل قرارگیری موتور و باتری} است که در شکل~\ref{fig:xray} با نمای اشعه ایکس (\lr{X-Ray Cutaway}) شفاف‌سازی شده است.

\begin{figure}[H]
\centering
\includegraphics[width=0.99\textwidth]{figures/evo_fig01_4mechs_xray_internals.png}
\caption{نمای اشعه ایکس (\lr{X-Ray}) مقایسه داخلی هر ۴ معماری پایه: پوسته بیرونی نیمه‌شفاف شده تا تفاوت محل موتور، سیستم انتقال قدرت و خط ایمنی ارتفاع سپر ($z=550\,\mathrm{mm}$) کاملاً آشکار شود.}
\label{fig:xray}
\end{figure}

\begin{itemize}
  \item \textbf{\lr{mechA\_hip} (برگزیده اصلی):} موتور در ارابه (زیر \lr{52 mm}) قرار دارد و فقط یک میله رابط از دکل پشتی به لنگ آلومینیومی \lr{4 mm} مفصل ران وصل می‌شود (زانو غیرفعال مطابق توصیه بند \lr{D.1}). نتیجه: تنها \textbf{۳۰ قطعه}، جرم سخت بالای سپر \textbf{\lr{0.43 kg}} و هزینه ۲۵ برخورد \textbf{\lr{105.6} میلیون تومان}.
  \item \textbf{\lr{mechB} (برگزیده برای خمش کامل زانو):} موتور در ارابه است و حرکت از طریق ۶ پولی \lr{HTD 5M} و تسمه/کابل داینیما به هر دو مفصل ران و زانو منتقل می‌شود (\textbf{۵۶ قطعه}، جرم سخت \textbf{\lr{0.62 kg}}، هزینه \textbf{\lr{128.0} میلیون تومان}).
  \item \textbf{\lr{mechA} (لینک دومرحله‌ای --- گزینه ذخیره):} دو میله رابط موازی و ۱۲ سرسیبک فلزی حرکت ران و زانو را از ارابه تأمین می‌کنند (\textbf{۶۲ قطعه}، پیچیده‌تر از \lr{mechB}، هزینه \textbf{\lr{130.6} میلیون تومان}).
  \item \textbf{\lr{mechC} (ردشده --- خطرناک):} چهار سرووموتور سنگین مستقیماً داخل مفاصل ران و زانو و یک پک باتری در بالاتنه نصب شده است؛ یعنی \textbf{\lr{4.05 kg}} جرم سخت بالای خط قرمز سپر ($z>550\,\mathrm{mm}$) که در برخورد \lr{60 km/h} هم خطرناک است و هم هزینه ۲۵ برخورد را به \textbf{\lr{273.1} میلیون تومان} می‌رساند.
\end{itemize}

\section{تفاوت دقیق نسخه اولیه \lr{(v01)} در برابر نسخه نهایی آماده ساخت \lr{(v03)} در ۳ ناحیه زوم‌شده}
شکل~\ref{fig:zoom} به جای نمای دور، سه ناحیه کلیدی بدن و ارابه را در نسخه اولیه (\lr{v01}، ردیف بالا) در کنار نسخه نهایی آماده ساخت (\lr{v03}، ردیف پایین) بزرگ‌نمایی کرده است تا تک‌تک اصلاحات مهندسی به‌وضوح دیده شوند.

\begin{figure}[H]
\centering
\includegraphics[width=0.99\textwidth]{figures/evo_fig02_v01_vs_v03_zoomed_diffs.png}
\caption{مقایسه بزرگ‌نمایی‌شده ۳ ناحیه کلیدی بین طرح اولیه \lr{v01} (ردیف بالا --- قرمز) و طرح نهایی آماده ساخت \lr{v03} (ردیف پایین --- سبز): سر و تنه (چپ)، مفصل لگن و ران (وسط) و برش عرضی ارابه (راست).}
\label{fig:zoom}
\end{figure}

\section{خلاصه عددی تکامل هر ۴ سناریو از \lr{v01} تا نسخه نهایی}
شکل~\ref{fig:quant} اثر کمی این اصلاحات را برای هر چهار معماری نشان می‌دهد: کاهش چشمگیر جرم سخت بالای ارتفاع سپر (در سه معماری موتور-در-ارابه به زیر \lr{0.71 kg})، کاهش ۵۸ تا ۷۰ درصدی خطای تخمین عمق دوربین در شب (\lr{S5}) پس از اعمال انحنای ۵ درجه و کلاهک مو، و اختلاف فاحش هزینه چرخه عمر ۲۵ برخورد در بازار ایران.

\begin{figure}[H]
\centering
\includegraphics[width=0.99\textwidth]{figures/evo_fig03_per_mechanism_evolution.png}
\caption{مقایسه عددی تغییرات هر ۴ سناریو از نسخه اولیه \lr{v01} به نسخه نهایی: کاهش جرم سخت بالای سپر (چپ)، کاهش خطای عمق شب \lr{S5} (وسط) و هزینه کل ۲۵ برخورد در بازار ایران (راست).}
\label{fig:quant}
\end{figure}

\end{document}
"""
    tex_p = DOCS / "design_evolution_report_fa.tex"
    tex_p.write_text(tex_src, encoding="utf-8")

    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", tex_p.name],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED:\n" + "\n".join(res.stdout.splitlines()[-25:]))
            sys.exit(1)

    pdf_p = DOCS / "design_evolution_report_fa.pdf"
    print(f"SUCCESS: Standalone Evolution Report compiled -> {pdf_p} ({pdf_p.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    make_evo_fig01_4mechs_xray()
    make_evo_fig02_v01_vs_v03_zoomed()
    make_evo_fig03_quantitative_deltas()
    write_and_compile_standalone_pdf()
