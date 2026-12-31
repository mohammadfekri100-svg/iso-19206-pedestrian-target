#!/usr/bin/env python3
"""
Fetch real official KiCad 3D .step models (from local KiCad installation first,
falling back to official gitlab.com/kicad/libraries/kicad-packages3D),
attach them to electrical/kicad/pt_carrier_ctrl.kicad_pcb, and render 3D PCB.
"""

import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT / "electrical" / "kicad"
MODELS_DIR = KICAD_DIR / "3dmodels_official"
PCB_PATH = KICAD_DIR / "pt_carrier_ctrl.kicad_pcb"
OUT_PNG = ROOT / "docs" / "figures" / "fig35_kicad_pcb_3d_real.png"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

LOCAL_LIB_ROOTS = [
    Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"),
    Path("/Library/Application Support/kicad/3dmodels"),
    Path("/opt/homebrew/share/kicad/3dmodels"),
]

GITLAB_RAW = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master"

# Official KiCad packages3D paths (real .step models)
OFFICIAL_MODELS = {
    "J1": "Connector_AMASS.3dshapes/AMASS_XT60-M_1x02_P7.20mm_Vertical.step",
    "J2": "Connector_AMASS.3dshapes/AMASS_XT60-M_1x02_P7.20mm_Vertical.step",
    "F1": "Fuse.3dshapes/Fuseholder_Blade_Mini_Keystone_3568.step",
    "K1": "Relay_THT.3dshapes/Relay_SPDT_SANYOU_SRD_Series_Form_C.step",
    "U2": "Converter_DCDC.3dshapes/Converter_DCDC_TRACO_TMR-xxxx_THT.step",
    "U1": "RF_Module.3dshapes/ESP32-S3-WROOM-1.step",
    "J3": "Connector_JST.3dshapes/JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical.step",
    "J4": "Connector_JST.3dshapes/JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical.step",
    "J5": "Connector_JST.3dshapes/JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical.step",
    "U4": "Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x04_P2.54mm_Vertical.step",
}


def get_model(ref: str, rel_path: str) -> Path | None:
    dst = MODELS_DIR / f"{ref}_{Path(rel_path).name}"
    if dst.exists() and dst.stat().st_size > 1000:
        print(f"[CACHE ] {ref} -> {dst.name}")
        return dst

    # 1. Check official local KiCad 3dmodels installation
    for lib_root in LOCAL_LIB_ROOTS:
        cand = lib_root / rel_path
        if cand.exists():
            shutil.copy2(cand, dst)
            print(f"[LOCAL ] {ref} -> {cand}")
            return dst

    # 2. Download directly from official KiCad GitLab packages3D
    url = f"{GITLAB_RAW}/{rel_path}"
    try:
        print(f"[FETCH ] {ref} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(dst, "wb") as f:
            f.write(resp.read())
        if dst.stat().st_size > 1000:
            return dst
    except Exception as e:
        print(f"[WARN  ] Could not fetch {ref} ({rel_path}): {e}")
    return None


def main():
    if not PCB_PATH.exists():
        sys.exit(f"ERROR: {PCB_PATH} not found.")

    txt = PCB_PATH.read_text(encoding="utf-8")
    # Remove any previous (model ...) entries
    txt = re.sub(r'\n\s*\(model\s+"[^"]+"[^)]*\([^)]*\)[^)]*\([^)]*\)[^)]*\([^)]*\)[^)]*\)', '', txt)

    attached = 0
    for ref, rel_path in OFFICIAL_MODELS.items():
        mpath = get_model(ref, rel_path)
        if not mpath:
            continue
        pattern = rf'(\(footprint "PT:{ref}".*?)(\n  \))'
        model_line = (
            f'\n    (model "${{KIPRJMOD}}/3dmodels_official/{mpath.name}"'
            f' (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'
        )
        txt, count = re.subn(pattern, lambda m: m.group(1) + model_line + m.group(2), txt, count=1, flags=re.DOTALL)
        if count == 1:
            attached += 1

    PCB_PATH.write_text(txt, encoding="utf-8")
    print(f"Attached {attached}/{len(OFFICIAL_MODELS)} official .step models to {PCB_PATH.name}")

    cli = shutil.which("kicad-cli") or "/opt/homebrew/bin/kicad-cli"
    subprocess.run([
        cli, "pcb", "render",
        "--side", "top",
        "--perspective",
        "--rotate", "-45,0,25",
        "--zoom", "1.15",
        "--width", "1600",
        "--height", "1100",
        "--quality", "high",
        "-o", str(OUT_PNG),
        str(PCB_PATH),
    ], check=True)
    print(f"SUCCESS: Rendered official 3D PCB -> {OUT_PNG}")
    subprocess.run(["open", str(OUT_PNG)], check=False)


if __name__ == "__main__":
    main()
