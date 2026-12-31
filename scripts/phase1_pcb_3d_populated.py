#!/usr/bin/env python3
"""
Phase 1:
1. Build accurate 3D STEP models for all PT-CTRL-REV1 PCB components using build123d.
2. Attach (model ...) entries to electrical/kicad/pt_carrier_ctrl.kicad_pcb.
3. Re-render Top, Bottom, and 3D Isometric views via KiCad 10 (kicad-cli) into fig28_kicad_pcb_renders.png.
4. Locate fekri.jpg, دوبل.png, and installed Thuluth (ثلث) fonts on macOS for Phase 3.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

from build123d import Box, Compound, Cylinder, Pos, export_step

ROOT = Path(__file__).resolve().parent.parent
KC_DIR = ROOT / "electrical" / "kicad"
MOD_DIR = KC_DIR / "3dmodels"
FIGS = ROOT / "docs" / "figures"
PCB = KC_DIR / "pt_carrier_ctrl.kicad_pcb"
MOD_DIR.mkdir(parents=True, exist_ok=True)


def build_3d_component_steps():
    """Generate realistic 3D STEP bodies (in mm, Z=0 at PCB top surface) for every footprint."""
    models = {
        "J1": Compound(children=[
            Pos(0, 0, 4.0) * Box(15.5, 8.1, 8.0),
            Pos(-3.6, 0, 8.5) * Cylinder(1.8, 3.0),
            Pos(3.6, 0, 8.5) * Cylinder(1.8, 3.0),
        ]),
        "J2": Compound(children=[
            Pos(0, 0, 4.0) * Box(15.5, 8.1, 8.0),
            Pos(-3.6, 0, 8.5) * Cylinder(1.8, 3.0),
            Pos(3.6, 0, 8.5) * Cylinder(1.8, 3.0),
        ]),
        "F1": Compound(children=[
            Pos(0, 0, 5.5) * Box(19.0, 6.2, 11.0),
            Pos(0, 0, 12.0) * Box(19.0, 5.0, 4.0),
        ]),
        "K1": Compound(children=[
            Pos(0, 0, 9.5) * Box(20.5, 16.0, 19.0),
        ]),
        "U2": Compound(children=[
            Pos(0, 0, 1.0) * Box(34.0, 12.0, 2.0),
            Pos(-9.0, 0, 5.5) * Cylinder(4.0, 7.0),
            Pos(2.0, 0, 5.0) * Box(7.5, 7.5, 6.0),
            Pos(11.0, 0, 5.0) * Cylinder(3.5, 6.5),
        ]),
        "U1": Compound(children=[
            Pos(0, 0, 2.5) * Box(24.0, 26.0, 1.6),
            Pos(0, -4.0, 5.0) * Box(18.0, 16.0, 3.2),   # ESP32-S3 RF Shield Can
            Pos(0, 11.0, 4.5) * Box(9.0, 4.5, 3.2),     # USB-C port
        ]),
        "U3": Compound(children=[
            Pos(0, 0, 3.0) * Box(12.0, 14.0, 2.0),
            Pos(0, 0, 5.5) * Box(9.0, 10.0, 3.0),       # LoRa shield
        ]),
        "U4": Compound(children=[
            Pos(0, 0, 2.5) * Box(12.0, 14.0, 1.6),
            Pos(0, 0, 3.8) * Box(4.0, 4.0, 1.0),        # MPU6050 QFN
        ]),
        "J3": Compound(children=[Pos(0, 0, 3.5) * Box(12.5, 5.8, 7.0)]),
        "J4": Compound(children=[Pos(0, 0, 3.5) * Box(12.5, 5.8, 7.0)]),
        "J5": Compound(children=[Pos(0, 0, 3.5) * Box(10.0, 5.8, 7.0)]),
    }
    for ref, shape in models.items():
        out = MOD_DIR / f"{ref}.step"
        export_step(shape, str(out))
    print(f"Built {len(models)} realistic 3D STEP component models in {MOD_DIR}")


def attach_models_to_pcb():
    txt = PCB.read_text(encoding="utf-8")
    # Remove any previous (model ...) blocks to keep idempotent
    txt = re.sub(r'\n\s*\(model\s+"[^"]+"[\s\S]*?\)\s*(?=\n\s*\))', "", txt)

    for ref in ("J1", "J2", "F1", "K1", "U2", "U1", "U3", "U4", "J3", "J4", "J5"):
        step_path = (MOD_DIR / f"{ref}.step").resolve()
        model_block = (
            f'\n    (model "{step_path}"\n'
            f'      (offset (xyz 0 0 0))\n'
            f'      (scale (xyz 1 1 1))\n'
            f'      (rotate (xyz 0 0 0))\n'
            f'    )'
        )
        pattern = rf'(\(footprint "PT_Lib:{ref}"[\s\S]*?)(\n  \))'
        new_txt, n = re.subn(pattern, lambda m: m.group(1) + model_block + m.group(2), txt, count=1)
        if n == 1:
            txt = new_txt
        else:
            print(f"WARNING: Could not attach 3D model for {ref}")

    PCB.write_text(txt, encoding="utf-8")
    print(f"Updated {PCB.name} with 3D STEP model links for all 11 components.")


def render_populated_pcb():
    kcli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    top_png = KC_DIR / "pt_carrier_ctrl_top.png"
    bot_png = KC_DIR / "pt_carrier_ctrl_bottom.png"
    iso_png = KC_DIR / "pt_carrier_ctrl_3d.png"

    for side, rot, out in [
        ("top", None, top_png),
        ("bottom", None, bot_png),
        ("top", "-42,0,28", iso_png),
    ]:
        cmd = [
            kcli, "pcb", "render",
            "--side", side,
            "--width", "1600", "--height", "1150",
            "--background", "opaque",
            "--quality", "high",
            "--output", str(out),
        ]
        if rot:
            cmd.extend(["--rotate", rot])
        cmd.append(str(PCB))
        subprocess.run(cmd, check=True)

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0))
    panels = [
        (top_png, "Top View — Populated 3D Components (F.Cu + Silkscreen)"),
        (bot_png, "Bottom View — B.Cu Routing + Full GND Copper Pour"),
        (iso_png, "3D Isometric Render — PT-CTRL-REV1 (100 x 70 mm, 2oz Cu)"),
    ]
    for ax, (p, ttl) in zip(axes, panels):
        ax.imshow(mpimg.imread(str(p)))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.2)

    fig.suptitle("KiCad 10 Populated 3D PCB Renders — PT-CTRL-REV1 (With All 3D Components)", fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig28_kicad_pcb_renders.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"SUCCESS: Populated 3D PCB figure saved -> {out_fig}")


def check_logos_and_thuluth():
    print("\n=== Checking Logos (fekri.jpg & دوبل.png) ===")
    search_dirs = [ROOT, Path.home() / "Desktop", Path.home() / "Downloads"]
    for target in ("fekri.jpg", "دوبل.png"):
        found = []
        for d in search_dirs:
            if d.exists():
                found.extend(d.glob(f"**/{target}"))
        if found:
            src = found[0]
            dst = ROOT / "docs" / "assets" / ("logo_fekri.jpg" if "fekri" in target else "logo_uni_double.png")
            shutil.copy2(src, dst)
            print(f"  FOUND & COPIED: {src} -> {dst}")
        else:
            print(f"  NOT FOUND YET: {target} (please place it in docs/assets/ or Desktop)")

    print("\n=== Checking Thuluth / Calligraphic Persian Fonts on macOS ===")
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", ":lang=fa", "family"], capture_output=True, text=True).stdout
        fams = sorted({line.split(",")[0].strip() for line in out.splitlines() if line.strip()})
        hits = [f for f in fams if any(k in f.lower() for k in ("thul", "sols", "diwani", "nastaliq", "shekasteh", "kufi", "moalla", "amiri"))]
        print("  Matching calligraphic/Thuluth fonts:", hits)


if __name__ == "__main__":
    build_3d_component_steps()
    attach_models_to_pcb()
    render_populated_pcb()
    check_logos_and_thuluth()
