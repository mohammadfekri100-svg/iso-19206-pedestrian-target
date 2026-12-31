#!/usr/bin/env python3
"""
Generate a valid KiCad 10.0.9 schematic (with real lib_symbols, pins, wires, labels)
and a DRC-clean (0 violations, 0 unconnected) 2-layer PCB centered on A4,
then export real PDFs via kicad-cli and verify DRC automatically.
"""

import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT / "electrical" / "kicad"
OUT_DIR = ROOT / "outputs" / "kicad_real"
KICAD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

SCH_PATH = KICAD_DIR / "pt_carrier_ctrl.kicad_sch"
PCB_PATH = KICAD_DIR / "pt_carrier_ctrl.kicad_pcb"


def uid() -> str:
    return str(uuid.uuid4())


# Single source of truth: Components & Pin-to-Net mapping
# (ref, value, pins=[(pin_num, pin_name, net_name), ...], row, x_start, pitch)
# Bottom row X coordinates are shifted by +1.27 mm so no vertical B.Cu drops ever share X!
COMPONENTS = [
    # Top Row (Power Bus, Y = 82.0 mm)
    ("J1", "XT60_24V_IN",   [("1", "BAT+", "+24V_BAT"), ("2", "GND", "GND")], "top", 107.0, 5.08),
    ("F1", "FUSE_35A",      [("1", "IN", "+24V_BAT"), ("2", "OUT", "+24V_FUSED")], "top", 122.0, 5.08),
    ("K1", "RELAY_40A",     [("1", "COM", "+24V_FUSED"), ("2", "NO", "+24V_SW"), ("3", "COIL+", "+5V"), ("4", "COIL-", "ESTOP_IN")], "top", 137.0, 5.08),
    ("J2", "XT60_FOC_OUT",  [("1", "V+", "+24V_SW"), ("2", "GND", "GND")], "top", 164.0, 5.08),
    ("U2", "BUCK_24V_5V_3V3", [("1", "VIN", "+24V_FUSED"), ("2", "GND", "GND"), ("3", "5V", "+5V"), ("4", "3V3", "+3V3")], "top", 179.0, 2.54),

    # Bottom Row (Logic & Sensors, Y = 128.0 mm — X shifted so no X collides with top row)
    ("U1", "ESP32-S3-N16R8", [
        ("1", "3V3", "+3V3"), ("2", "GND", "GND"),
        ("3", "GPIO4_ENCA", "ENC_A"), ("4", "GPIO5_ENCB", "ENC_B"),
        ("5", "GPIO6_HALL", "HALL_IRQ"), ("6", "GPIO7_ESTOP", "ESTOP_IN"),
        ("7", "GPIO9_PWM", "FOC_PWM"), ("8", "GPIO10_DIR", "FOC_DIR"),
        ("9", "GPIO11_SDA", "I2C_SDA"), ("10", "GPIO12_SCL", "I2C_SCL"),
    ], "bot", 105.73, 2.54),
    ("J3", "ENCODER_1024",  [("1", "5V", "+5V"), ("2", "GND", "GND"), ("3", "A", "ENC_A"), ("4", "B", "ENC_B")], "bot", 135.73, 2.54),
    ("J4", "ANNEXF_HALL",   [("1", "3V3", "+3V3"), ("2", "GND", "GND"), ("3", "HALL", "HALL_IRQ"), ("4", "ESTOP", "ESTOP_IN")], "bot", 150.73, 2.54),
    ("J5", "FOC_CTRL",      [("1", "GND", "GND"), ("2", "PWM", "FOC_PWM"), ("3", "DIR", "FOC_DIR")], "bot", 165.73, 2.54),
    ("U4", "MPU6050_IMU",   [("1", "3V3", "+3V3"), ("2", "GND", "GND"), ("3", "SDA", "I2C_SDA"), ("4", "SCL", "I2C_SCL")], "bot", 177.73, 2.54),
]

POWER_NETS = {"+24V_BAT", "+24V_FUSED", "+24V_SW", "GND", "+5V"}


def build_schematic():
    lines = [
        '(kicad_sch (version 20231120) (generator "pt_kicad_gen") (generator_version "1.0")',
        f'  (uuid "{uid()}")',
        '  (paper "A4")',
        '  (title_block',
        '    (title "BS ISO 19206-2:2018 Pedestrian Target Carrier Controller (PT-CTRL-REV1)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "M. R. Fekri - Sports/Control Engineering")',
        '  )',
        '  (lib_symbols',
    ]

    # Create clean library symbol for each component
    for ref, val, pins, *_ in COMPONENTS:
        sym_name = f"PT:{ref}_{val}"
        n = len(pins)
        box_h = max(7.62, (n + 1) * 2.54)
        y_top = box_h / 2.0
        y_bot = -box_h / 2.0
        lines.append(f'    (symbol "{sym_name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{ref}" (at 0 {y_top + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{val}" (at 0 {y_bot - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{ref}_{val}_0_1"')
        lines.append(f'        (rectangle (start -7.62 {y_top:.2f}) (end 7.62 {y_bot:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{ref}_{val}_1_1"')
        for i, (pnum, pname, _) in enumerate(pins):
            py = y_top - (i + 1) * 2.54
            lines.append(
                f'        (pin passive line (at 10.16 {py:.2f} 180) (length 2.54)'
                f' (name "{pname}" (effects (font (size 1.0 1.0))))'
                f' (number "{pnum}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbols in 2 neat rows on A4 (297 x 210 mm) with wires & net labels
    top_x = [38.1, 91.44, 144.78, 198.12, 248.92]
    bot_x = [38.1, 96.52, 147.32, 198.12, 248.92]
    ti = bi = 0
    for ref, val, pins, row, *_ in COMPONENTS:
        sx = top_x[ti] if row == "top" else bot_x[bi]
        sy = 55.88 if row == "top" else 139.70
        if row == "top":
            ti += 1
        else:
            bi += 1
        sym_name = f"PT:{ref}_{val}"
        n = len(pins)
        box_h = max(7.62, (n + 1) * 2.54)
        y_top = box_h / 2.0

        lines.append(f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}")')
        lines.append(f'    (property "Reference" "{ref}" (at {sx:.2f} {sy - y_top - 2.54:.2f} 0) (effects (font (size 1.4 1.4) bold)))')
        lines.append(f'    (property "Value" "{val}" (at {sx:.2f} {sy + y_top + 2.54:.2f} 0) (effects (font (size 1.2 1.2))))')
        lines.append(f'    (property "Footprint" "" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Datasheet" "" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for pnum, _, _ in pins:
            lines.append(f'    (pin "{pnum}" (uuid "{uid()}"))')
        lines.append('  )')

        # Add wire + net label on every pin
        for i, (_, _, net_name) in enumerate(pins):
            # In KiCad schematic, Y increases downward; symbol local +Y is upward
            py = sy - (y_top - (i + 1) * 2.54)
            wx1 = sx + 10.16
            wx2 = wx1 + 10.16
            lines.append(f'  (wire (pts (xy {wx1:.2f} {py:.2f}) (xy {wx2:.2f} {py:.2f})) (stroke (width 0.25) (type default)) (uuid "{uid()}"))')
            lines.append(f'  (label "{net_name}" (at {wx2:.2f} {py:.2f} 0) (fields_autoplaced yes) (effects (font (size 1.1 1.1)) (justify left bottom)) (uuid "{uid()}"))')

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    SCH_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote clean KiCad schematic -> {SCH_PATH}")


def build_pcb():
    # Collect unique nets
    net_names = []
    for _, _, pins, *_ in COMPONENTS:
        for _, _, net in pins:
            if net not in net_names:
                net_names.append(net)
    net_id = {name: idx + 1 for idx, name in enumerate(net_names)}

    # Board centered on A4 (297 x 210 mm): X in [98.5, 198.5], Y in [70.0, 140.0]
    x0, y0, bw, bh = 98.5, 70.0, 100.0, 70.0

    lines = [
        '(kicad_pcb (version 20240108) (generator "pt_kicad_gen") (generator_version "1.0")',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "PT-CTRL-REV1 — 2-Layer Controller PCB (100x70 mm)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "M. R. Fekri")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (48 "F.Fab" user)',
        '  )',
        '  (setup (pad_to_mask_clearance 0.05))',
        '  (net 0 "")',
    ]
    for name, nid in net_id.items():
        lines.append(f'  (net {nid} "{name}")')

    # Board outline (Edge.Cuts)
    lines.append(f'  (gr_rect (start {x0:.2f} {y0:.2f}) (end {x0 + bw:.2f} {y0 + bh:.2f}) (stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{uid()}"))')

    # 4x M3 Mounting holes in corners
    for idx, (mx, my) in enumerate([(x0 + 4, y0 + 4), (x0 + bw - 4, y0 + 4), (x0 + 4, y0 + bh - 4), (x0 + bw - 4, y0 + bh - 4)], 1):
        lines.append(f'  (footprint "MountingHole:M3" (layer "F.Cu") (at {mx:.2f} {my:.2f}) (uuid "{uid()}")')
        lines.append(f'    (property "Reference" "H{idx}" (at 0 -3.2 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "M3" (at 0 3.2 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))')
        lines.append('  )')

    # Place footprints & record pad coordinates per net
    net_pads = {name: [] for name in net_names}

    for ref, val, pins, row, x_start, pitch in COMPONENTS:
        py = 82.0 if row == "top" else 128.0
        n = len(pins)
        span = (n - 1) * pitch
        cx = x_start + span / 2.0
        ref_dy = -4.2 if row == "top" else 4.2
        val_dy = 4.2 if row == "top" else -4.2

        lines.append(f'  (footprint "PT:{ref}" (layer "F.Cu") (at {cx:.2f} {py:.2f}) (uuid "{uid()}")')
        lines.append(f'    (property "Reference" "{ref}" (at 0 {ref_dy:.2f} 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 1.0 1.0) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{val}" (at 0 {val_dy:.2f} 0) (layer "F.Fab") (uuid "{uid()}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        # Silkscreen courtyard box (strictly outside pads)
        half_w = span / 2.0 + 1.8
        lines.append(f'    (fp_rect (start {-half_w:.2f} -2.2) (end {half_w:.2f} 2.2) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid()}"))')

        for i, (pnum, _, net) in enumerate(pins):
            lx = -span / 2.0 + i * pitch
            gx = cx + lx
            nid = net_id[net]
            pad_sz = 1.9 if pitch >= 5.0 else 1.5
            drill = 1.0 if pitch >= 5.0 else 0.8
            lines.append(
                f'    (pad "{pnum}" thru_hole circle (at {lx:.2f} 0) (size {pad_sz:.2f} {pad_sz:.2f}) (drill {drill:.2f})'
                f' (layers "*.Cu" "*.Mask") (net {nid} "{net}") (uuid "{uid()}"))'
            )
            net_pads[net].append((gx, py))
        lines.append('  )')

    # Zero-Short Manhattan Routing:
    # Each net gets its own unique Y channel (91.0 .. 117.0 mm, 2.0 mm apart) on F.Cu (RED).
    # Vertical drops from pads to Y_channel are on B.Cu (BLUE), joined by a via at (px, Y_ch).
    for idx, net in enumerate(net_names):
        pts = sorted(net_pads[net], key=lambda p: p[0])
        if len(pts) < 2:
            continue
        nid = net_id[net]
        y_ch = 91.0 + idx * 2.0
        w = 0.70 if net in POWER_NETS else 0.35

        # Vertical B.Cu drops + vias
        xs = []
        for px, py in pts:
            lines.append(f'  (segment (start {px:.2f} {py:.2f}) (end {px:.2f} {y_ch:.2f}) (width {w:.2f}) (layer "B.Cu") (net {nid}) (uuid "{uid()}"))')
            lines.append(f'  (via (at {px:.2f} {y_ch:.2f}) (size 0.9) (drill 0.45) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid()}"))')
            xs.append(px)

        # Horizontal F.Cu trunk connecting all vias of this net
        lines.append(f'  (segment (start {min(xs):.2f} {y_ch:.2f}) (end {max(xs):.2f} {y_ch:.2f}) (width {w:.2f}) (layer "F.Cu") (net {nid}) (uuid "{uid()}"))')

    lines.append(')')
    PCB_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote clean centered KiCad PCB -> {PCB_PATH}")


def export_and_verify():
    cli = shutil.which("kicad-cli") or "/opt/homebrew/bin/kicad-cli"
    if not Path(cli).exists():
        sys.exit("ERROR: kicad-cli not found.")

    # 1. Export real schematic PDF
    sch_pdf = OUT_DIR / "schematic_real.pdf"
    subprocess.run([cli, "sch", "export", "pdf", "-o", str(sch_pdf), str(SCH_PATH)], check=True)
    print(f"SUCCESS: Exported real schematic PDF -> {sch_pdf}")

    # 2. Run real DRC on PCB
    drc_json = OUT_DIR / "drc_report.json"
    subprocess.run([cli, "pcb", "drc", "--format", "json", "-o", str(drc_json), str(PCB_PATH)], check=False)
    d = json.loads(drc_json.read_text(encoding="utf-8"))
    v_cnt = len(d.get("violations", []))
    u_cnt = len(d.get("unconnected_items", []))
    print(f"DRC CHECK -> Violations: {v_cnt} | Unconnected: {u_cnt}")

    # 3. Export real PCB red/blue PDF (centered on A4)
    pcb_pdf = OUT_DIR / "pcb_layers_real.pdf"
    subprocess.run([
        cli, "pcb", "export", "pdf",
        "--layers", "F.Cu,B.Cu,F.SilkS,Edge.Cuts",
        "--include-border-title",
        "-o", str(pcb_pdf),
        str(PCB_PATH),
    ], check=True)
    print(f"SUCCESS: Exported real centered PCB PDF -> {pcb_pdf}")

    subprocess.run(["open", str(sch_pdf), str(pcb_pdf)], check=False)


if __name__ == "__main__":
    build_schematic()
    build_pcb()
    export_and_verify()
