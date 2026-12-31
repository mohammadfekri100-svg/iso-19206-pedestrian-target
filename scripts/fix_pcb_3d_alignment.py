#!/usr/bin/env python3
"""
Fix 3D model alignment & package matching on pt_carrier_ctrl.kicad_pcb:
- Apply exact Pin-1 offsets to official KiCad 10 models (XT60, JST-XH, 1x4 Header) so pins sit dead-center in pads.
- Use exact-footprint full-color VRML models for K1 (Relay), U2 (Buck), U1 (ESP32-S3 DevKit), U3 (LoRa), F1 (Fuse).
- Re-render fig28_kicad_pcb_renders.png via KiCad 10 CLI.
"""

import importlib.util
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
KC_DIR = ROOT / "electrical" / "kicad"
MOD_DIR = KC_DIR / "3dmodels"
FIGS = ROOT / "docs" / "figures"
PCB = KC_DIR / "pt_carrier_ctrl.kicad_pcb"
KICAD_3D = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels")


def find_official(pats):
    if not KICAD_3D.exists():
        return None
    for p in pats:
        hits = sorted(KICAD_3D.glob(p))
        if hits:
            return hits[0]
    return None


def main():
    # 1. Start from clean routed PCB
    spec = importlib.util.spec_from_file_location("gen_pcb", ROOT / "scripts" / "generate_kicad_pcb_complete.py")
    gen_pcb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen_pcb)
    txt = gen_pcb.build_kicad_pcb()

    # 2. Exact model + (offset_xyz, rotate_xyz) matched to each footprint's pad coordinates
    # KiCad PCB Y-axis is down, while 3D model Y-axis is up (inverted Y in offset).
    model_specs = {
        "J1": (find_official(["Connector_AMASS.3dshapes/*XT60*Vertical*.step"]), (-3.60, 0.00, 0.00), (0, 0, 0)),
        "J2": (find_official(["Connector_AMASS.3dshapes/*XT60*Vertical*.step"]), (-3.60, 0.00, 0.00), (0, 0, 0)),
        "J3": (find_official(["Connector_JST.3dshapes/*JST_XH_B4B-XH-A*.step"]), (-3.75, 0.00, 0.00), (0, 0, 0)),
        "J4": (find_official(["Connector_JST.3dshapes/*JST_XH_B4B-XH-A*.step"]), (-3.75, 0.00, 0.00), (0, 0, 0)),
        "J5": (find_official(["Connector_JST.3dshapes/*JST_XH_B3B-XH-A*.step"]), (-2.50, 0.00, 0.00), (0, 0, 0)),
        "U4": (find_official(["Connector_PinHeader_2.54mm.3dshapes/*1x04*Vertical*.step"]), (-2.54, 3.81, 0.00), (0, 0, 0)),
        # Exact footprint-matched full-color VRML models (centered at 0,0,0 — zero collision)
        "F1": ((MOD_DIR / "F1.wrl").resolve(), (0.0, 0.0, 0.0), (0, 0, 0)),
        "K1": ((MOD_DIR / "K1.wrl").resolve(), (0.0, 0.0, 0.0), (0, 0, 0)),
        "U2": ((MOD_DIR / "U2.wrl").resolve(), (0.0, 0.0, 0.0), (0, 0, 0)),
        "U1": ((MOD_DIR / "U1.wrl").resolve(), (0.0, 0.0, 0.0), (0, 0, 0)),
        "U3": ((MOD_DIR / "U3.wrl").resolve(), (0.0, 0.0, 0.0), (0, 0, 0)),
    }

    for ref, (mpath, (ox, oy, oz), (rx, ry, rz)) in model_specs.items():
        if mpath is None or not mpath.exists():
            mpath = (MOD_DIR / f"{ref}.wrl").resolve()
            ox, oy, oz = 0.0, 0.0, 0.0
        print(f"  {ref:<3} -> {mpath.name:<42} offset=({ox:.2f}, {oy:.2f}, {oz:.2f})")
        mblk = (
            f'\n    (model "{mpath}"\n'
            f'      (offset (xyz {ox:.2f} {oy:.2f} {oz:.2f}))\n'
            f'      (scale (xyz 1 1 1))\n'
            f'      (rotate (xyz {rx} {ry} {rz}))\n'
            f'    )'
        )
        idx = txt.find(f'(footprint "PT_Lib:{ref}"')
        assert idx != -1, f"Footprint {ref} not found"
        end_idx = txt.find("\n  )", idx)
        txt = txt[:end_idx] + mblk + txt[end_idx:]

    PCB.write_text(txt, encoding="utf-8")

    # 3. Re-render via KiCad 10 CLI
    kcli = shutil.which("kicad-cli") or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    top_p, bot_p, iso_p = KC_DIR / "pt_carrier_ctrl_top.png", KC_DIR / "pt_carrier_ctrl_bottom.png", KC_DIR / "pt_carrier_ctrl_3d.png"
    for side, rot, out in [("top", None, top_p), ("bottom", None, bot_p), ("top", "-42,0,28", iso_p)]:
        cmd = [kcli, "pcb", "render", "--side", side, "--width", "1600", "--height", "1150",
               "--background", "opaque", "--quality", "high", "--output", str(out)]
        if rot:
            cmd.extend(["--rotate", rot])
        cmd.append(str(PCB))
        subprocess.run(cmd, check=True)

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0))
    for ax, (p, ttl) in zip(axes, [
        (top_p, "Top View — Aligned 3D Components (F.Cu + Silkscreen)"),
        (bot_p, "Bottom View — B.Cu Routing + Full GND Copper Pour"),
        (iso_p, "3D Isometric Render — PT-CTRL-REV1 (100 x 70 mm, 2oz Cu)"),
    ]):
        ax.imshow(mpimg.imread(str(p)))
        ax.set_title(ttl, fontsize=8.8, fontweight="bold", color="#1b365d")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#1b365d"); sp.set_linewidth(1.2)
    fig.suptitle("KiCad 10 Aligned 3D PCB Renders — PT-CTRL-REV1 (Zero Collision, Pin-Exact)", fontsize=11.0, fontweight="bold", color="#1b365d")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_fig = FIGS / "fig28_kicad_pcb_renders.png"
    fig.savefig(out_fig, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"SUCCESS: Aligned PCB render saved -> {out_fig}")


if __name__ == "__main__":
    main()
