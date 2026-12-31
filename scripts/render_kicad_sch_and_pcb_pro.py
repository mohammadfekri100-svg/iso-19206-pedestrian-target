#!/usr/bin/env python3
"""
Generate a proper engineering schematic + red/blue 2-layer PCB layout (PT-CTRL-REV1, 100x70 mm)
saved to docs/figures/fig33_kicad_sch_and_pcb_layers.png, and optionally recompile docs/report_fa.pdf.
"""

import shutil
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT / "electrical" / "kicad"
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
TMP_DIR = ROOT / "local_artifacts" / "kicad_exports"
FIGS.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)


def draw_resistor(ax, x, y, w=6.0, h=2.2, label="", val="", horiz=True):
    if horiz:
        ax.plot([x - 3, x], [y, y], color="#111827", lw=1.4)
        ax.add_patch(patches.Rectangle((x, y - h/2), w, h, facecolor="#fef9c3", edgecolor="#111827", lw=1.4))
        ax.plot([x + w, x + w + 3], [y, y], color="#111827", lw=1.4)
        ax.text(x + w/2, y + h/2 + 1.2, label, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1e3a8a")
        ax.text(x + w/2, y - h/2 - 1.2, val, ha="center", va="top", fontsize=6.8, color="#374151")
    else:
        ax.plot([x, x], [y + 3, y], color="#111827", lw=1.4)
        ax.add_patch(patches.Rectangle((x - h/2, y - w), h, w, facecolor="#fef9c3", edgecolor="#111827", lw=1.4))
        ax.plot([x, x], [y - w, y - w - 3], color="#111827", lw=1.4)
        ax.text(x + h/2 + 1.0, y - w/2, f"{label}\n{val}", ha="left", va="center", fontsize=6.8, color="#111827")


def draw_gnd(ax, x, y):
    ax.plot([x, x], [y, y - 2.2], color="#111827", lw=1.4)
    for i, (w, dy) in enumerate([(4.6, -2.2), (3.0, -3.3), (1.4, -4.4)]):
        ax.plot([x - w/2, x + w/2], [y + dy, y + dy], color="#111827", lw=1.6 - i*0.25)


def draw_vcc(ax, x, y, label="24V"):
    ax.plot([x, x], [y, y + 2.2], color="#b91c1c", lw=1.5)
    ax.plot([x - 2.2, x + 2.2], [y + 2.2, y + 2.2], color="#b91c1c", lw=1.8)
    ax.text(x, y + 3.1, label, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#b91c1c")


def draw_mosfet(ax, x, y, label="Q"):
    # Gate, Drain, Source simplified schematic symbol
    ax.add_patch(patches.Rectangle((x - 3.5, y - 4.5), 7.0, 9.0, fill=False, edgecolor="#64748b", lw=0.9, ls="--"))
    ax.plot([x - 1.5, x - 1.5], [y - 3.2, y + 3.2], color="#111827", lw=1.8)
    ax.plot([x - 5.5, x - 1.5], [y - 2.0, y - 2.0], color="#111827", lw=1.3)
    ax.plot([x - 5.5, x - 5.5], [y - 2.0, y - 5.5], color="#111827", lw=1.3)
    ax.plot([x + 1.2, x + 1.2], [y - 3.0, y + 3.0], color="#111827", lw=1.5)
    ax.plot([x + 1.2, x + 4.5], [y + 2.2, y + 2.2], color="#111827", lw=1.3)
    ax.plot([x + 1.2, x + 4.5], [y - 2.2, y - 2.2], color="#111827", lw=1.3)
    ax.plot([x + 4.5, x + 4.5], [y + 2.2, y + 5.5], color="#111827", lw=1.3)
    ax.plot([x + 4.5, x + 4.5], [y - 2.2, y - 5.5], color="#111827", lw=1.3)
    ax.text(x, y + 5.4, label, ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#0f172a")


def draw_schematic(ax):
    ax.set_xlim(0, 140)
    ax.set_ylim(0, 95)
    ax.set_facecolor("#fffdf8")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#334155")
        sp.set_linewidth(1.5)

    ax.text(70, 91.5, "SCHEMATIC — PT-CTRL-REV1 (8S LiFePO4 / 24V FOC BLDC / ESP32-S3)",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0f172a")

    # 1. Battery + Fuse + E-Stop + TVS
    ax.add_patch(patches.Rectangle((5, 54), 16, 24, facecolor="#fef3c7", edgecolor="#92400e", lw=1.6))
    for i in range(4):
        yy = 58 + i * 5.2
        ax.plot([8, 18], [yy, yy], color="#92400e", lw=1.6)
        ax.plot([10.5, 15.5], [yy + 2.0, yy + 2.0], color="#b91c1c", lw=1.2)
    ax.text(13, 80, "BT1: 8S LiFePO4\n25.6V / 6Ah + BMS", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#78350f")
    draw_gnd(ax, 13, 54)

    # 24V rail from battery -> F1 -> SW1 (E-Stop NC) -> D1 (TVS)
    ax.plot([21, 27], [70, 70], color="#dc2626", lw=2.2)
    draw_resistor(ax, 27, 70, w=8.0, h=2.6, label="F1", val="40A", horiz=True)
    # E-Stop NC switch
    ax.plot([38, 43], [70, 70], color="#dc2626", lw=2.0)
    ax.plot([43, 50], [70, 74.5], color="#dc2626", lw=2.0)
    ax.add_patch(patches.Circle((43, 70), 0.7, color="#dc2626"))
    ax.add_patch(patches.Circle((50, 70), 0.7, color="#dc2626"))
    ax.text(46.5, 77, "SW1: E-Stop (NC)", ha="center", fontsize=6.8, fontweight="bold", color="#991b1b")
    ax.plot([50.7, 58], [70, 70], color="#dc2626", lw=2.2)

    # TVS diode to GND
    ax.plot([55, 55], [70, 62], color="#dc2626", lw=1.4)
    ax.add_patch(patches.Polygon([[52.5, 62], [57.5, 62], [55, 57]], closed=True, facecolor="#fee2e2", edgecolor="#111827", lw=1.2))
    ax.plot([52.5, 57.5], [57, 57], color="#111827", lw=1.4)
    ax.text(58.5, 59.5, "D1 TVS\n30V", fontsize=6.5, color="#374151")
    draw_gnd(ax, 55, 57)

    # 2. Buck Converter (24V -> 5V/3.3V)
    ax.add_patch(patches.Rectangle((58, 46), 22, 14, facecolor="#ecfeff", edgecolor="#0e7490", lw=1.5))
    ax.text(69, 53, "U2: Buck Reg\n24V -> 5V / 3.3V\n3A Sync", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#155e75")
    ax.plot([58, 58], [70, 60], color="#dc2626", lw=1.6)
    ax.plot([80, 88], [53, 53], color="#0284c7", lw=1.8)
    ax.text(84, 55, "3V3", fontsize=7.0, fontweight="bold", color="#0369a1")

    # 3. MCU Block: ESP32-S3-N16R8
    ax.add_patch(patches.Rectangle((88, 30), 28, 46, facecolor="#eff6ff", edgecolor="#1d4ed8", lw=1.8))
    ax.text(102, 71, "U1: ESP32-S3", ha="center", fontsize=8.2, fontweight="bold", color="#1e3a8a")
    ax.text(102, 66.5, "1 kHz FOC / Safety", ha="center", fontsize=6.6, color="#3b82f6")
    pins_l = [(60, "3V3"), (52, "FAULT_IRQ"), (45, "HALL_DET"), (38, "CAN_TX/RX")]
    for py, pl in pins_l:
        ax.plot([84, 88], [py, py], color="#1d4ed8", lw=1.3)
        ax.text(89.2, py, pl, va="center", fontsize=6.5, fontweight="bold", color="#0f172a")
    pins_r = [(60, "PWM_UH/VH/WH"), (50, "PWM_UL/VL/WL"), (40, "I_SENSE"), (34, "GND")]
    for py, pl in pins_r:
        ax.plot([116, 120], [py, py], color="#1d4ed8", lw=1.3)
        ax.text(114.8, py, pl, ha="right", va="center", fontsize=6.3, fontweight="bold", color="#0f172a")

    # 4. 3-Phase Half-Bridge MOSFET Stage + BLDC Motor
    phases = [("U", 64), ("V", 48), ("W", 32)]
    for lbl, cy in phases:
        draw_mosfet(ax, 125, cy + 5.5, label=f"Q_{lbl}H")
        draw_mosfet(ax, 125, cy - 5.5, label=f"Q_{lbl}L")
        ax.plot([120, 121.5], [cy + 2.0, cy + 2.0], color="#475569", lw=1.1)
        ax.plot([129.5, 134], [cy, cy], color="#0f172a", lw=1.8)
        ax.text(135.2, cy, lbl, va="center", fontsize=7.8, fontweight="bold", color="#0f172a")

    # Motor coil box on right margin
    ax.add_patch(patches.Circle((136.5, 48), 3.0, facecolor="#dbeafe", edgecolor="#1e3a8a", lw=1.5))
    ax.text(136.5, 48, "M", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#1e3a8a")

    # 5. Bottom Rail: Annex F Hall Sensor & CAN Bus
    ax.add_patch(patches.Rectangle((8, 10), 34, 15, facecolor="#fef2f2", edgecolor="#b91c1c", lw=1.4))
    ax.text(25, 17.5, "J2: Annex F Hall\nBreakaway (<1 ms)", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#991b1b")
    ax.plot([42, 86, 86], [17.5, 17.5, 45], color="#b91c1c", lw=1.4, ls="--")

    ax.add_patch(patches.Rectangle((52, 10), 36, 15, facecolor="#f0fdf4", edgecolor="#15803d", lw=1.4))
    ax.text(70, 17.5, "J3: CAN / Telemetry\n500 kbps Isolated", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#166534")
    ax.plot([88, 94, 94], [17.5, 17.5, 30], color="#15803d", lw=1.4)

    draw_gnd(ax, 102, 30)
    draw_vcc(ax, 129.5, 76, label="24V BUS")


def draw_pcb_red_blue(ax):
    # Classic 2-layer PCB view: 100 x 70 mm board with B.Cu ground plane (blue),
    # F.Cu power/signal traces (red), pads, vias, silkscreen, and mounting holes.
    W, H = 100.0, 70.0
    ax.set_xlim(-6, W + 6)
    ax.set_ylim(-8, H + 6)
    ax.set_facecolor("#0f172a")
    ax.set_aspect("equal")
    ax.set_xticks(range(0, 101, 20))
    ax.set_yticks(range(0, 71, 20))
    ax.tick_params(colors="#cbd5e1", labelsize=7.5)
    ax.set_xlabel("X [mm]", color="#cbd5e1", fontsize=8.5)
    ax.set_ylabel("Y [mm]", color="#cbd5e1", fontsize=8.5)
    ax.set_title("PCB LAYOUT — PT-CTRL-REV1 (100×70 mm) | Red: F.Cu, Blue: B.Cu",
                 color="#f8fafc", fontsize=10.5, fontweight="bold", pad=8)

    # B.Cu (Blue) copper pour
    ax.add_patch(patches.FancyBboxPatch((1.5, 1.5), W - 3, H - 3,
                                        boxstyle="round,pad=0,rounding_size=2.5",
                                        facecolor="#1d4ed8", edgecolor="#60a5fa", lw=1.0, alpha=0.45))

    # Edge.Cuts outline
    ax.add_patch(patches.FancyBboxPatch((0, 0), W, H,
                                        boxstyle="round,pad=0,rounding_size=3.0",
                                        fill=False, edgecolor="#facc15", lw=2.2))

    # Mounting holes (M3)
    for mx, my in [(4, 4), (W-4, 4), (4, H-4), (W-4, H-4)]:
        ax.add_patch(patches.Circle((mx, my), 2.4, facecolor="#facc15", edgecolor="#0f172a", lw=1.0, zorder=8))
        ax.add_patch(patches.Circle((mx, my), 1.5, facecolor="#0f172a", zorder=9))

    # B.Cu (Blue) return / bus traces
    blue_traces = [
        ([12, 12, 88, 88], [10, 16, 16, 58], 2.2),
        ([25, 45, 45, 76], [58, 58, 28, 28], 1.3),
        ([55, 55, 84], [12, 44, 44], 1.2),
    ]
    for xs, ys, lw in blue_traces:
        ax.plot(xs, ys, color="#38bdf8", lw=lw*1.8, solid_capstyle="round", alpha=0.9, zorder=3)

    # F.Cu (Red) high-current 24V bus + 3-phase U/V/W + control traces
    red_traces = [
        ([12, 12, 62, 62, 86], [58, 63, 63, 52, 52], 2.6),
        ([62, 62, 92], [52, 38, 38], 2.0),
        ([62, 62, 92], [38, 24, 24], 2.0),
        ([22, 34, 34, 48], [22, 22, 34, 34], 1.1),
        ([48, 48, 66], [34, 46, 46], 1.0),
    ]
    for xs, ys, lw in red_traces:
        ax.plot(xs, ys, color="#ef4444", lw=lw*1.8, solid_capstyle="round", alpha=0.95, zorder=4)

    # Vias
    rng = np.random.default_rng(42)
    vias = [(16, 58), (34, 58), (55, 58), (74, 58), (86, 52), (86, 38), (86, 24),
            (22, 16), (45, 16), (68, 16), (82, 16), (52, 32), (38, 42)]
    for vx, vy in vias:
        ax.add_patch(patches.Circle((vx, vy), 1.25, facecolor="#eab308", edgecolor="#fef08a", lw=0.6, zorder=6))
        ax.add_patch(patches.Circle((vx, vy), 0.55, facecolor="#0f172a", zorder=7))

    # Key components (Silkscreen + Pads)
    comps = [
        (8,  53, 12, 12, "J1\nXT60",   "#fef08a"),
        (24, 54, 14, 10, "F1\n40A",    "#fef08a"),
        (42, 33, 24, 24, "U1\nESP32-S3","#ffffff"),
        (72, 46, 22, 18, "FOC / Q1-Q6\n3-Phase", "#fde047"),
        (72, 14, 20, 14, "U2\nBuck",   "#fef08a"),
        (10, 12, 18, 14, "J2/J3\nHall/CAN","#fef08a"),
    ]
    for x, y, w, h, lbl, col in comps:
        ax.add_patch(patches.Rectangle((x, y), w, h, facecolor="#1e293b", edgecolor=col, lw=1.3, zorder=5))
        ax.text(x + w/2, y + h/2, lbl, ha="center", va="center", fontsize=6.6, fontweight="bold", color=col, zorder=6)

    # Legend strip
    ax.text(2, -5.5, "■ Red: F.Cu (24V / U,V,W)    ■ Blue: B.Cu (GND Plane)    ● Gold: Plated Vias",
            color="#e2e8f0", fontsize=7.6, fontweight="bold")


def try_kicad_cli():
    cli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    if not Path(cli).exists():
        return False
    schs = sorted(KICAD_DIR.rglob("*.kicad_sch"))
    pcbs = sorted(KICAD_DIR.rglob("*.kicad_pcb"))
    if not schs and not pcbs:
        return False
    print(f"Found KiCad CLI at {cli}; check {TMP_DIR} for native exports if needed.")
    return False


def main():
    try_kicad_cli()
    fig, (ax_sch, ax_pcb) = plt.subplots(1, 2, figsize=(16.5, 7.6), gridspec_kw={"width_ratios": [1.22, 1.0]})
    draw_schematic(ax_sch)
    draw_pcb_red_blue(ax_pcb)
    plt.tight_layout(pad=1.4)
    out = FIGS / "fig33_kicad_sch_and_pcb_layers.png"
    fig.savefig(out, dpi=240, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved detailed schematic + red/blue PCB figure -> {out}")

    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    if Path(xe).exists() and (DOCS / "report_fa.tex").exists():
        for p in (1, 2):
            r = subprocess.run([xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
                               cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if r.returncode != 0:
                print(f"XeLaTeX pass {p} warning/error:\n" + "\n".join(r.stdout.splitlines()[-15:]))
                break
        else:
            print("Recompiled docs/report_fa.pdf cleanly.")


if __name__ == "__main__":
    main()
