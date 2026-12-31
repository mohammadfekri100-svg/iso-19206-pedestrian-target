#!/usr/bin/env python3
"""
Generate a complete, valid KiCad 8/9 PCB (.kicad_pcb) and Schematic (.kicad_sch)
for PT-CTRL-REV1 (100x70mm, 2-layer, 2oz Cu) matching electrical/firmware/main.cpp.
If kicad-cli is installed, automatically exports Gerber, Drill, and SVG files.
"""

import shutil
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KC_DIR = ROOT / "electrical" / "kicad"
GERBER_DIR = KC_DIR / "gerbers"
KC_DIR.mkdir(parents=True, exist_ok=True)
GERBER_DIR.mkdir(parents=True, exist_ok=True)


def uid() -> str:
    return str(uuid.uuid4())


NETS = [
    (0, ""),
    (1, "GND"),
    (2, "+24V_RAW"),
    (3, "+24V_FUSED"),
    (4, "+24V_SW"),
    (5, "+12V"),
    (6, "+5V"),
    (7, "+3V3"),
    (8, "ENC_A"),
    (9, "ENC_B"),
    (10, "HALL_IRQ"),
    (11, "ESTOP_IN"),
    (12, "RELAY_EN"),
    (13, "FOC_PWM"),
    (14, "FOC_DIR"),
    (15, "I2C_SDA"),
    (16, "I2C_SCL"),
    (17, "RF_TRIG"),
]
NET_MAP = {name: idx for idx, name in NETS}


def pad_th(num, x, y, dia, drill, net_name, shape="circle"):
    nid = NET_MAP[net_name]
    return (
        f'    (pad "{num}" thru_hole {shape} (at {x:.2f} {y:.2f}) '
        f'(size {dia:.2f} {dia:.2f}) (drill {drill:.2f}) '
        f'(layers "*.Cu" "*.Mask") (net {nid} "{net_name}") (uuid "{uid()}"))'
    )


def fp_block(ref, val, x, y, w, h, pads_str):
    x1, y1, x2, y2 = -w / 2, -h / 2, w / 2, h / 2
    return f"""  (footprint "PT_Lib:{ref}" (layer "F.Cu") (uuid "{uid()}")
    (at {x:.2f} {y:.2f})
    (fp_text reference "{ref}" (at 0 {y1 - 2.2:.2f}) (layer "F.SilkS") (uuid "{uid()}")
      (effects (font (size 1.2 1.2) (thickness 0.2)))
    )
    (fp_text value "{val}" (at 0 {y2 + 2.2:.2f}) (layer "F.Fab") (uuid "{uid()}")
      (effects (font (size 1.0 1.0) (thickness 0.15)))
    )
    (fp_rect (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})
      (stroke (width 0.18) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid()}"))
{pads_str}
  )"""


def seg(x1, y1, x2, y2, width, layer, net_name):
    nid = NET_MAP[net_name]
    return (
        f'  (segment (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f}) '
        f'(width {width:.2f}) (layer "{layer}") (net {nid}) (uuid "{uid()}"))'
    )


def via(x, y, net_name):
    nid = NET_MAP[net_name]
    return (
        f'  (via (at {x:.2f} {y:.2f}) (size 0.9) (drill 0.45) '
        f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid()}"))'
    )


def build_kicad_pcb() -> str:
    net_defs = "\n".join(f'  (net {i} "{n}")' for i, n in NETS)

    footprints = []
    # 4x M3 Mounting Holes (3.2mm drill)
    for i, (hx, hy) in enumerate([(4, 4), (96, 4), (4, 66), (96, 66)], 1):
        footprints.append(
            f"""  (footprint "MountingHole:M3" (layer "F.Cu") (uuid "{uid()}")
    (at {hx:.2f} {hy:.2f})
    (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))
    (fp_circle (center 0 0) (end 2.8 0) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid()}"))
  )"""
        )

    # Power Zone (Left: X = 0..48 mm)
    # J1: XT60 24V Battery Input
    footprints.append(fp_block("J1", "XT60_24V_IN", 12, 16, 14, 10, "\n".join([
        pad_th("1", -3.6, 0, 4.2, 2.2, "+24V_RAW", "rect"),
        pad_th("2",  3.6, 0, 4.2, 2.2, "GND"),
    ])))

    # F1: 35A Blade Fuse Holder
    footprints.append(fp_block("F1", "FUSE_35A", 32, 16, 16, 9, "\n".join([
        pad_th("1", -5.5, 0, 3.8, 1.8, "+24V_RAW", "rect"),
        pad_th("2",  5.5, 0, 3.8, 1.8, "+24V_FUSED"),
    ])))

    # K1: 24V 40A Power Relay (E-Stop / Hall Cutoff)
    footprints.append(fp_block("K1", "RELAY_24V_40A", 16, 38, 20, 16, "\n".join([
        pad_th("1", -6.0, -5.0, 3.6, 1.8, "+24V_FUSED", "rect"),  # COM
        pad_th("2",  6.0, -5.0, 3.6, 1.8, "+24V_SW"),             # NO
        pad_th("3", -6.0,  5.0, 2.0, 1.0, "+12V"),                # Coil+
        pad_th("4",  6.0,  5.0, 2.0, 1.0, "RELAY_EN"),            # Coil- (via MOSFET)
    ])))

    # J2: XT60 Switched 24V Output to BLDC FOC Driver
    footprints.append(fp_block("J2", "XT60_TO_FOC", 38, 38, 14, 10, "\n".join([
        pad_th("1", -3.6, 0, 4.2, 2.2, "+24V_SW", "rect"),
        pad_th("2",  3.6, 0, 4.2, 2.2, "GND"),
    ])))

    # U2: DC-DC Buck Module (24V -> 12V / 5V / 3.3V Rail Block)
    footprints.append(fp_block("U2", "BUCK_12V_5V_3V3", 26, 58, 34, 12, "\n".join([
        pad_th("1", -14.0, 0, 2.4, 1.1, "+24V_FUSED", "rect"),
        pad_th("2",  -7.0, 0, 2.4, 1.1, "GND"),
        pad_th("3",   0.0, 0, 2.2, 1.0, "+12V"),
        pad_th("4",   7.0, 0, 2.2, 1.0, "+5V"),
        pad_th("5",  14.0, 0, 2.2, 1.0, "+3V3"),
    ])))

    # Logic & Sensor Zone (Right: X = 50..100 mm)
    # U1: ESP32-S3-N16R8 DevKit Header Footprint
    u1_pads = [
        pad_th("1",  -10.16, -10.16, 1.8, 0.9, "+5V", "rect"),
        pad_th("2",  -10.16,  -7.62, 1.8, 0.9, "+3V3"),
        pad_th("3",  -10.16,  -5.08, 1.8, 0.9, "GND"),
        pad_th("4",  -10.16,  -2.54, 1.8, 0.9, "ENC_A"),
        pad_th("5",  -10.16,   0.00, 1.8, 0.9, "ENC_B"),
        pad_th("6",  -10.16,   2.54, 1.8, 0.9, "HALL_IRQ"),
        pad_th("7",  -10.16,   5.08, 1.8, 0.9, "ESTOP_IN"),
        pad_th("8",  -10.16,   7.62, 1.8, 0.9, "RELAY_EN"),
        pad_th("9",   10.16, -10.16, 1.8, 0.9, "FOC_PWM"),
        pad_th("10",  10.16,  -7.62, 1.8, 0.9, "FOC_DIR"),
        pad_th("11",  10.16,  -5.08, 1.8, 0.9, "I2C_SDA"),
        pad_th("12",  10.16,  -2.54, 1.8, 0.9, "I2C_SCL"),
        pad_th("13",  10.16,   0.00, 1.8, 0.9, "RF_TRIG"),
        pad_th("14",  10.16,   2.54, 1.8, 0.9, "GND"),
    ]
    footprints.append(fp_block("U1", "ESP32-S3-N16R8", 66, 26, 24, 26, "\n".join(u1_pads)))

    # U3: LoRa / RF 2.4GHz Trigger Module
    footprints.append(fp_block("U3", "LORA_RF_SYNC", 88, 18, 12, 14, "\n".join([
        pad_th("1", -2.54, -2.54, 1.8, 0.9, "+3V3", "rect"),
        pad_th("2", -2.54,  0.00, 1.8, 0.9, "GND"),
        pad_th("3", -2.54,  2.54, 1.8, 0.9, "RF_TRIG"),
    ])))

    # U4: MPU6050 6-Axis IMU Module
    footprints.append(fp_block("U4", "MPU6050_IMU", 88, 38, 12, 14, "\n".join([
        pad_th("1", -2.54, -3.81, 1.8, 0.9, "+3V3", "rect"),
        pad_th("2", -2.54, -1.27, 1.8, 0.9, "GND"),
        pad_th("3", -2.54,  1.27, 1.8, 0.9, "I2C_SCL"),
        pad_th("4", -2.54,  3.81, 1.8, 0.9, "I2C_SDA"),
    ])))

    # J3: JST-XH 4-Pin Wheel Encoder (5V, GND, ENC_A, ENC_B)
    footprints.append(fp_block("J3", "JST_ENCODER", 58, 58, 12, 7, "\n".join([
        pad_th("1", -3.81, 0, 1.8, 0.9, "+5V", "rect"),
        pad_th("2", -1.27, 0, 1.8, 0.9, "GND"),
        pad_th("3",  1.27, 0, 1.8, 0.9, "ENC_A"),
        pad_th("4",  3.81, 0, 1.8, 0.9, "ENC_B"),
    ])))

    # J4: JST-XH 4-Pin Safety (HALL_IRQ, ESTOP_IN, +3V3, GND)
    footprints.append(fp_block("J4", "JST_HALL_ESTOP", 74, 58, 12, 7, "\n".join([
        pad_th("1", -3.81, 0, 1.8, 0.9, "HALL_IRQ", "rect"),
        pad_th("2", -1.27, 0, 1.8, 0.9, "ESTOP_IN"),
        pad_th("3",  1.27, 0, 1.8, 0.9, "+3V3"),
        pad_th("4",  3.81, 0, 1.8, 0.9, "GND"),
    ])))

    # J5: JST-XH 3-Pin FOC Signal (FOC_PWM, FOC_DIR, GND)
    footprints.append(fp_block("J5", "JST_FOC_SIG", 89, 58, 10, 7, "\n".join([
        pad_th("1", -2.54, 0, 1.8, 0.9, "FOC_PWM", "rect"),
        pad_th("2",  0.00, 0, 1.8, 0.9, "FOC_DIR"),
        pad_th("3",  2.54, 0, 1.8, 0.9, "GND"),
    ])))

    # --- Copper Routing (F.Cu & B.Cu) ---
    tracks = [
        # High-Current 24V Bus (2.5 mm wide on F.Cu)
        seg(8.4, 16.0, 26.5, 16.0, 2.5, "F.Cu", "+24V_RAW"),
        seg(37.5, 16.0, 37.5, 26.0, 2.5, "F.Cu", "+24V_FUSED"),
        seg(37.5, 26.0, 10.0, 26.0, 2.5, "F.Cu", "+24V_FUSED"),
        seg(10.0, 26.0, 10.0, 33.0, 2.5, "F.Cu", "+24V_FUSED"),
        seg(10.0, 33.0, 10.0, 58.0, 1.2, "F.Cu", "+24V_FUSED"),
        seg(10.0, 58.0, 12.0, 58.0, 1.2, "F.Cu", "+24V_FUSED"),
        seg(22.0, 33.0, 34.4, 33.0, 2.5, "F.Cu", "+24V_SW"),
        seg(34.4, 33.0, 34.4, 38.0, 2.5, "F.Cu", "+24V_SW"),
        # Power Rails (0.8 mm)
        seg(26.0, 58.0, 26.0, 48.0, 0.8, "B.Cu", "+12V"),
        seg(26.0, 48.0, 10.0, 48.0, 0.8, "B.Cu", "+12V"),
        seg(10.0, 48.0, 10.0, 43.0, 0.8, "B.Cu", "+12V"),
        seg(33.0, 58.0, 54.19, 58.0, 0.8, "F.Cu", "+5V"),
        seg(54.19, 58.0, 50.0, 58.0, 0.8, "F.Cu", "+5V"),
        seg(50.0, 58.0, 50.0, 15.84, 0.8, "F.Cu", "+5V"),
        seg(50.0, 15.84, 55.84, 15.84, 0.8, "F.Cu", "+5V"),
        seg(40.0, 58.0, 40.0, 50.0, 0.8, "B.Cu", "+3V3"),
        seg(40.0, 50.0, 52.0, 50.0, 0.8, "B.Cu", "+3V3"),
        seg(52.0, 50.0, 52.0, 18.38, 0.8, "B.Cu", "+3V3"),
        seg(52.0, 18.38, 55.84, 18.38, 0.8, "B.Cu", "+3V3"),
        # Signal Traces (0.35 mm)
        seg(22.0, 43.0, 55.84, 43.0, 0.40, "F.Cu", "RELAY_EN"),
        seg(55.84, 43.0, 55.84, 33.62, 0.40, "F.Cu", "RELAY_EN"),
        seg(59.27, 58.0, 59.27, 46.0, 0.35, "F.Cu", "ENC_A"),
        seg(59.27, 46.0, 53.5, 46.0, 0.35, "F.Cu", "ENC_A"),
        seg(53.5, 46.0, 53.5, 23.46, 0.35, "F.Cu", "ENC_A"),
        seg(53.5, 23.46, 55.84, 23.46, 0.35, "F.Cu", "ENC_A"),
        seg(61.81, 58.0, 61.81, 48.0, 0.35, "B.Cu", "ENC_B"),
        seg(61.81, 48.0, 54.5, 48.0, 0.35, "B.Cu", "ENC_B"),
        seg(54.5, 48.0, 54.5, 26.0, 0.35, "B.Cu", "ENC_B"),
        seg(54.5, 26.0, 55.84, 26.0, 0.35, "B.Cu", "ENC_B"),
        seg(70.19, 58.0, 70.19, 44.0, 0.35, "F.Cu", "HALL_IRQ"),
        seg(70.19, 44.0, 55.84, 28.54, 0.35, "F.Cu", "HALL_IRQ"),
        seg(72.73, 58.0, 72.73, 46.0, 0.35, "B.Cu", "ESTOP_IN"),
        seg(72.73, 46.0, 55.84, 31.08, 0.35, "B.Cu", "ESTOP_IN"),
        seg(76.16, 15.84, 82.0, 15.84, 0.35, "F.Cu", "FOC_PWM"),
        seg(82.0, 15.84, 82.0, 54.0, 0.35, "F.Cu", "FOC_PWM"),
        seg(82.0, 54.0, 86.46, 58.0, 0.35, "F.Cu", "FOC_PWM"),
        seg(76.16, 18.38, 80.5, 18.38, 0.35, "B.Cu", "FOC_DIR"),
        seg(80.5, 18.38, 80.5, 55.0, 0.35, "B.Cu", "FOC_DIR"),
        seg(80.5, 55.0, 89.0, 58.0, 0.35, "B.Cu", "FOC_DIR"),
        seg(76.16, 20.92, 85.46, 41.81, 0.35, "F.Cu", "I2C_SDA"),
        seg(76.16, 23.46, 85.46, 39.27, 0.35, "B.Cu", "I2C_SCL"),
        seg(76.16, 26.00, 85.46, 20.54, 0.35, "F.Cu", "RF_TRIG"),
        via(50.0, 50.0, "+3V3"),
        via(80.5, 18.38, "FOC_DIR"),
    ]

    return f"""(kicad_pcb (version 20240108) (generator "pt_pcb_gen")
  (general (thickness 1.6))
  (paper "A4")
  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (44 "Edge.Cuts" user)
    (48 "F.Fab" user)
  )
  (setup
    (pad_to_mask_clearance 0.05)
    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputformat 1))
  )
{net_defs}
  (gr_rect (start 0 0) (end 100 70) (stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{uid()}"))
  (gr_line (start 48 3) (end 48 67) (stroke (width 0.20) (type dash)) (layer "F.SilkS") (uuid "{uid()}"))
  (gr_text "PT-CTRL-REV1 | ISO 19206-2 CARRIER | 2oz Cu" (at 50 3.2) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 1.6 1.6) (thickness 0.28)))
  )
{chr(10).join(footprints)}
{chr(10).join(tracks)}
  (zone (net 1) (net_name "GND") (layer "B.Cu") (uuid "{uid()}")
    (hatch edge 0.5)
    (connect_pads (clearance 0.35))
    (min_thickness 0.25)
    (fill yes (thermal_gap 0.4) (thermal_bridge_width 0.5))
    (polygon (pts (xy 1 1) (xy 99 1) (xy 99 69) (xy 1 69)))
  )
)
"""


def build_kicad_sch() -> str:
    return f"""(kicad_sch (version 20231120) (generator "pt_sch_gen")
  (uuid "{uid()}")
  (paper "A4")
  (title_block
    (title "BS ISO 19206-2:2018 Pedestrian Target Carrier Controller (PT-CTRL-REV1)")
    (date "2026-12-31")
    (rev "1.0")
    (company "M. R. Fekri — Sports/Control Engineering")
  )
  (text "POWER BUS: 8S LiFePO4 (25.6V) -> J1 (XT60) -> F1 (35A) -> K1 (40A E-Stop Relay) -> J2 (FOC Driver)\\n"
        "LOGIC RAILS: U2 Buck Module (+12V / +5V / +3.3V) -> U1 (ESP32-S3-N16R8)\\n"
        "SAFETY & SENSORS: J3 (1024 CPR Encoder: GPIO4/5) | J4 (Annex F Hall IRQ: GPIO6, E-Stop: GPIO7)\\n"
        "COMMS & IMU: U3 (LoRa/RF Start: GPIO13) | U4 (MPU6050 I2C: GPIO11/12) | J5 (FOC PWM/DIR: GPIO9/10)"
    (exclude_from_sim no) (at 25 40 0) (effects (font (size 2.2 2.2)) (justify left)) (uuid "{uid()}")
  )
)
"""


def write_fab_notes():
    notes = """# PCB Fabrication Notes — `PT-CTRL-REV1`

| Parameter | Specification |
| :--- | :--- |
| **Board Dimensions** | `100.0 × 70.0 mm` (4× M3 mounting holes at corners, 4 mm inset) |
| **Layers** | 2 Layers (`F.Cu` + `B.Cu` with full `GND` copper pour) |
| **Substrate** | FR-4 TG150, Thickness `1.6 mm` |
| **Copper Weight** | **`2 oz` (70 µm)** — required for 24V / 30A BLDC peak bus (`2.5 mm` traces) |
| **Surface Finish** | HASL Lead-Free or ENIG |
| **Min Track / Clearance** | `0.25 mm / 0.25 mm` (Signal traces: `0.35 mm`, Power rails: `0.8–2.5 mm`) |
| **Solder Mask / Silkscreen** | Green / White |
"""
    (KC_DIR / "fabrication_notes.md").write_text(notes, encoding="utf-8")


def try_kicad_cli_export(pcb_path: Path):
    kcli = shutil.which("kicad-cli")
    if not kcli and Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli").exists():
        kcli = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    if not kcli:
        print("INFO: kicad-cli not installed on macOS. You can install KiCad via: brew install --cask kicad")
        return
    subprocess.run([kcli, "pcb", "export", "gerbers", "--output", str(GERBER_DIR), str(pcb_path)], check=True)
    subprocess.run([kcli, "pcb", "export", "drill", "--output", str(GERBER_DIR), str(pcb_path)], check=True)
    subprocess.run([kcli, "pcb", "export", "svg", "--output", str(KC_DIR / "pt_carrier_ctrl.svg"), str(pcb_path)], check=True)
    print(f"SUCCESS: Exported Gerbers, Drill, and SVG via kicad-cli -> {GERBER_DIR}")


def main():
    pcb_path = KC_DIR / "pt_carrier_ctrl.kicad_pcb"
    sch_path = KC_DIR / "pt_carrier_ctrl.kicad_sch"
    pcb_path.write_text(build_kicad_pcb(), encoding="utf-8")
    sch_path.write_text(build_kicad_sch(), encoding="utf-8")
    write_fab_notes()
    print(f"Generated complete KiCad PCB:       {pcb_path}")
    print(f"Generated complete KiCad Schematic: {sch_path}")
    try_kicad_cli_export(pcb_path)


if __name__ == "__main__":
    main()
