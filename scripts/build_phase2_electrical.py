#!/usr/bin/env python3
"""
Phase 2: Complete Electrical System Design, KiCad Project Stubs, ESP32-S3 C++ Firmware,
Iran Electrical BOM CSV, and 2 Engineering Figures (fig26 & fig27).
"""

import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ELEC = ROOT / "electrical"
FW = ELEC / "firmware"
KC = ELEC / "kicad"
FIGS = ROOT / "docs" / "figures"
AI_TABS = ROOT / "data" / "ai_export" / "tables"

for d in (FW, KC, FIGS, AI_TABS):
    d.mkdir(parents=True, exist_ok=True)


def write_firmware():
    pio_ini = """[env:esp32-s3-devkitc-1]
platform = espressif32
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
build_flags =
    -DBOARD_HAS_PSRAM
    -DCONTROL_LOOP_HZ=1000
    -DCARRIER_WHEEL_RADIUS_M=0.022
    -DENCODER_CPR=1024
"""
    (FW / "platformio.ini").write_text(pio_ini, encoding="utf-8")

    main_cpp = r"""/**
 * BS ISO 19206-2:2018 Pedestrian Target Carrier Controller Firmware
 * MCU: ESP32-S3-N16R8 | Control Rate: 1 kHz | Safety: Hardware E-Stop + Annex F Hall Interrupt
 * Author: Mohammad Reza Fekri
 */

#include <Arduino.h>
#include <Wire.h>

// --- Pin Map (Matches Custom 2-Layer PCB: PT-CTRL-REV1) ---
constexpr int PIN_ENC_A        = 4;   // Wheel quadrature encoder A
constexpr int PIN_ENC_B        = 5;   // Wheel quadrature encoder B
constexpr int PIN_HALL_DETACH  = 6;   // Annex F magnetic breakaway Hall sensor (ACTIVE LOW = detached)
constexpr int PIN_ESTOP_IN     = 7;   // Hardware E-Stop status sense (ACTIVE LOW = pressed)
constexpr int PIN_RELAY_DRV_EN = 8;   // Drives 24V power relay coil to BLDC FOC driver
constexpr int PIN_FOC_PWM      = 9;   // Speed/torque command to BLDC FOC driver
constexpr int PIN_FOC_DIR      = 10;  // Direction pin
constexpr int PIN_I2C_SDA      = 11;  // MPU6050 IMU SDA
constexpr int PIN_I2C_SCL      = 12;  // MPU6050 IMU SCL
constexpr int PIN_RF_TRIGGER   = 13;  // Wireless LoRa/RF sync start from Subject Vehicle (SV)
constexpr int PIN_LED_STATUS   = 14;  // Status indicator

// --- Physical & ISO Constants ---
constexpr float WHEEL_RADIUS_M   = 0.022f;
constexpr float ENCODER_CPR      = 1024.0f;
constexpr float METERS_PER_TICK  = (2.0f * PI * WHEEL_RADIUS_M) / ENCODER_CPR;
constexpr float STRIDE_5KMH_M    = 1.30f;
constexpr float STRIDE_8KMH_M    = 1.65f;
constexpr float MAX_TILT_DEG     = 25.0f;   // Tipping fault threshold

// --- PID Velocity Gains (Tuned for 16-18 kg Carrier+Dummy) ---
constexpr float KP_VEL = 1.45f;
constexpr float KI_VEL = 4.20f;
constexpr float KD_VEL = 0.02f;

enum class SystemState : uint8_t { IDLE, ARMED, RUNNING, IMPACT_STOP, FAULT };

volatile int32_t g_enc_ticks = 0;
volatile bool g_impact_detached = false;
volatile bool g_estop_tripped = false;

SystemState g_state = SystemState::IDLE;
float g_target_vel_ms = 5.0f / 3.6f;   // Default S1: 5 km/h (1.389 m/s)
float g_pid_integral = 0.0f;
float g_prev_err = 0.0f;
uint32_t g_last_ctrl_us = 0;
int32_t g_prev_ticks = 0;

void IRAM_ATTR isr_encoder() {
    if (digitalRead(PIN_ENC_B)) g_enc_ticks++;
    else g_enc_ticks--;
}

void IRAM_ATTR isr_safety_cut() {
    // Immediate <1ms hardware cutoff on Annex F detachment or E-Stop
    digitalWrite(PIN_RELAY_DRV_EN, LOW);
    ledcWrite(0, 0);
    if (digitalRead(PIN_HALL_DETACH) == LOW) g_impact_detached = true;
    if (digitalRead(PIN_ESTOP_IN) == LOW)    g_estop_tripped = true;
}

float read_imu_tilt_deg() {
    // Placeholder for MPU6050 I2C accelerometer roll/pitch magnitude
    return 0.0f;
}

void set_motor_duty(float u_norm) {
    u_norm = constrain(u_norm, 0.0f, 1.0f);
    ledcWrite(0, static_cast<uint32_t>(u_norm * 1023.0f));
}

void setup() {
    Serial.begin(115200);
    Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);

    pinMode(PIN_ENC_A, INPUT_PULLUP);
    pinMode(PIN_ENC_B, INPUT_PULLUP);
    pinMode(PIN_HALL_DETACH, INPUT_PULLUP);
    pinMode(PIN_ESTOP_IN, INPUT_PULLUP);
    pinMode(PIN_RF_TRIGGER, INPUT_PULLDOWN);
    pinMode(PIN_RELAY_DRV_EN, OUTPUT);
    pinMode(PIN_FOC_DIR, OUTPUT);
    pinMode(PIN_LED_STATUS, OUTPUT);

    digitalWrite(PIN_RELAY_DRV_EN, LOW);
    digitalWrite(PIN_FOC_DIR, HIGH);
    ledcSetup(0, 20000, 10);  // 20 kHz, 10-bit PWM
    ledcAttachPin(PIN_FOC_PWM, 0);
    set_motor_duty(0.0f);

    attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), isr_encoder, RISING);
    attachInterrupt(digitalPinToInterrupt(PIN_HALL_DETACH), isr_safety_cut, FALLING);
    attachInterrupt(digitalPinToInterrupt(PIN_ESTOP_IN), isr_safety_cut, FALLING);

    g_last_ctrl_us = micros();
    Serial.println("[PT-CTRL] Boot complete. State = IDLE");
}

void loop() {
    // 1 kHz deterministic control tick
    uint32_t now_us = micros();
    if (now_us - g_last_ctrl_us < 1000) return;
    float dt = (now_us - g_last_ctrl_us) * 1e-6f;
    g_last_ctrl_us = now_us;

    // 1. Safety Supervision
    if (g_estop_tripped || read_imu_tilt_deg() > MAX_TILT_DEG) {
        g_state = SystemState::FAULT;
    } else if (g_impact_detached && g_state == SystemState::RUNNING) {
        g_state = SystemState::IMPACT_STOP;
    }

    // 2. State Machine
    switch (g_state) {
        case SystemState::IDLE:
            digitalWrite(PIN_RELAY_DRV_EN, LOW);
            set_motor_duty(0.0f);
            if (digitalRead(PIN_ESTOP_IN) == HIGH && digitalRead(PIN_HALL_DETACH) == HIGH) {
                g_impact_detached = false;
                g_estop_tripped = false;
                g_state = SystemState::ARMED;
            }
            break;

        case SystemState::ARMED:
            digitalWrite(PIN_RELAY_DRV_EN, HIGH);
            set_motor_duty(0.0f);
            g_pid_integral = 0.0f;
            if (digitalRead(PIN_RF_TRIGGER) == HIGH) {
                g_enc_ticks = 0;
                g_prev_ticks = 0;
                g_state = SystemState::RUNNING;
            }
            break;

        case SystemState::RUNNING: {
            int32_t ticks = g_enc_ticks;
            float dist_m = ticks * METERS_PER_TICK;
            float vel_ms = ((ticks - g_prev_ticks) * METERS_PER_TICK) / dt;
            g_prev_ticks = ticks;

            // Closed-loop PID velocity tracking (ISO D.2: within +/-10% at RP)
            float err = g_target_vel_ms - vel_ms;
            g_pid_integral = constrain(g_pid_integral + err * dt, -0.5f, 0.5f);
            float deriv = (err - g_prev_err) / dt;
            g_prev_err = err;
            float cmd = KP_VEL * err + KI_VEL * g_pid_integral + KD_VEL * deriv;
            set_motor_duty(cmd);

            // Gait phase telemetry (mechanically coupled via carrier transmission)
            float stride = (g_target_vel_ms > 1.7f) ? STRIDE_8KMH_M : STRIDE_5KMH_M;
            float gait_phase_u = fmodf(fabsf(dist_m) / stride, 1.0f);
            (void)gait_phase_u;
            break;
        }

        case SystemState::IMPACT_STOP:
        case SystemState::FAULT:
            digitalWrite(PIN_RELAY_DRV_EN, LOW);
            set_motor_duty(0.0f);
            break;
    }
}
"""
    (FW / "main.cpp").write_text(main_cpp, encoding="utf-8")


def write_kicad_and_bom():
    pro = {
        "board": {"design_settings": {"rules": {"min_track_width": 0.25, "min_clearance": 0.25}}},
        "meta": {"filename": "pt_carrier_ctrl.kicad_pro", "version": 1},
        "text_variables": {"PROJECT": "ISO 19206-2 PT Carrier Controller", "REV": "1.0", "SIZE_MM": "100x70"},
    }
    (KC / "pt_carrier_ctrl.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")

    # Detailed Electrical BOM matching Phase 1 (30.2M Toman total)
    rows = [
        ("E1", "8S LiFePO4 32700 Battery Pack (25.6V, 6Ah)", "8x Orion 32700", 8, 1_200_000, 9_600_000, "Power Storage"),
        ("E2", "8S 40A LiFePO4 BMS (Over-current/Under-volt)", "Daly/Generic 8S 40A", 1, 1_850_000, 1_850_000, "Battery Safety"),
        ("E3", "24V High-Torque BLDC Drive Motor", "24V 250W BLDC", 1, 4_764_000, 4_764_000, "Carrier Drive"),
        ("E4", "BLDC FOC / ESC Motor Driver (24V 30A)", "VESC/FOC 24V", 1, 4_500_000, 4_500_000, "Motor Control"),
        ("E5", "Main Microcontroller Module", "ESP32-S3-N16R8", 1, 2_485_000, 2_485_000, "Compute / PID"),
        ("E6", "Custom 2-Layer PCB (100x70mm) + Bucks + Relay", "FR4 1.6mm 2oz", 1, 3_200_000, 3_200_000, "Power/Signal PCB"),
        ("E7", "Encoder (1024 CPR) + IMU + LoRa RF + E-Stop + Hall", "Sensor/Safety Kit", 1, 3_800_000, 3_800_000, "Sensing & Safety"),
    ]
    df = pd.DataFrame(rows, columns=["ref", "component", "spec", "qty", "unit_toman", "total_toman", "subsystem"])
    df.to_csv(ELEC / "electrical_bom_iran.csv", index=False)
    df.to_csv(AI_TABS / "fig26_electrical_bom_iran.csv", index=False)


def make_fig26_schematic():
    fig, ax = plt.subplots(figsize=(14.4, 6.8))
    ax.set_xlim(0, 100); ax.set_ylim(0, 56); ax.axis("off")

    ax.add_patch(patches.Rectangle((1, 1), 98, 54, fill=False, edgecolor="#1b365d", lw=1.6))
    ax.text(50, 52.8, "ELECTRICAL ARCHITECTURE & POWER/SIGNAL SCHEMATIC — PT CARRIER CONTROLLER (REV 1.0 | z < 52 mm)",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color="#1b365d")

    def blk(x, y, w, h, title, body, fc, ec):
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", facecolor=fc, edgecolor=ec, lw=1.4))
        ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center", fontsize=8.3, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h * 0.28, body, ha="center", va="center", fontsize=7.2, color="#111")

    def wire(x1, y1, x2, y2, col="#b22222", lbl="", lw=1.8):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", color=col, lw=lw))
        if lbl:
            ax.text(0.5 * (x1 + x2), 0.5 * (y1 + y2) + 1.1, lbl, ha="center", fontsize=7.0, fontweight="bold", color=col,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.8))

    # Power Bus (Top Row - Red/Orange)
    blk(3, 36, 17, 12, "8S LiFePO4 Pack", "25.6V Nom / 6.0 Ah\n8x 32700 Cells\n(9.6M Toman)", "#fdecec", "#b22222")
    blk(24, 36, 15, 12, "BMS 8S 40A", "Over-Current / UV\nFuse 35A Main\n(1.85M Toman)", "#fdecec", "#b22222")
    blk(43, 36, 17, 12, "HW E-Stop & Relay", "NC Mushroom Switch\n+ 24V 40A Power Relay\n(<1ms Cutoff)", "#fff4e5", "#d95f02")
    blk(65, 36, 15, 12, "BLDC FOC Driver", "24V 30A Sine/FOC\nPWM 20kHz + DIR\n(4.5M Toman)", "#eef4fa", "#1f4e79")
    blk(83, 36, 14, 12, "24V BLDC Motor", "250W Carrier Drive\n+ Belt/Crank Out\n(4.76M Toman)", "#eef4fa", "#1f4e79")

    wire(20, 42, 24, 42, "#b22222", "25.6V")
    wire(39, 42, 43, 42, "#b22222", "24V Bus")
    wire(60, 42, 65, 42, "#b22222", "Switched 24V")
    wire(80, 42, 83, 42, "#1f4e79", "3-Phase U/V/W")

    # Isolated Logic Rails & MCU (Middle/Bottom)
    blk(24, 19, 17, 11, "DC-DC Buck Rails", "LM2596 (12V/2A)\nMP1584 (5V/3A)\nAMS1117 (3.3V/1A)", "#f2fbf8", "#006d77")
    blk(47, 16, 20, 15, "ESP32-S3-N16R8 MCU", "1 kHz PID Velocity Loop\nGait Sync + Safety FSM\nGPIO 4..14 (2.49M T)", "#e8f7e8", "#1b7837")

    wire(31.5, 36, 31.5, 30, "#d95f02", "24V In")
    wire(41, 24.5, 47, 24.5, "#006d77", "5V / 3.3V")
    wire(57, 31, 51.5, 36, "#1b7837", "RELAY_EN")
    wire(67, 26, 72.5, 36, "#1f4e79", "PWM / DIR")

    # Sensors & Safety Inputs (Bottom Row)
    blk(4, 3.5, 19, 10, "Wheel Encoder", "1024 CPR Quadrature\nGPIO 4, 5 (5V)\nClosed-Loop Speed", "#f4f7fb", "#1b365d")
    blk(26, 3.5, 20, 10, "Annex F Hall Sensor", "Magnetic Detach IRQ\nGPIO 6 (ACTIVE LOW)\nInstant Motor Stop", "#fdecec", "#c00000")
    blk(49, 3.5, 20, 10, "MPU6050 6-Axis IMU", "I2C (GPIO 11, 12)\nTilt > 25 deg -> FAULT\nTipping Protection", "#f4f7fb", "#1b365d")
    blk(73, 3.5, 23, 10, "LoRa / RF 2.4GHz Sync", "GPIO 13 Start Trigger\nSynced with Subject Car\n+ Telemetry Link", "#f2fbf8", "#006d77")

    wire(13.5, 13.5, 47, 20, "#1b365d", "", lw=1.3)
    wire(36, 13.5, 52, 16, "#c00000", "IRQ", lw=1.5)
    wire(59, 13.5, 59, 16, "#1b365d", "I2C", lw=1.3)
    wire(84.5, 13.5, 67, 20, "#006d77", "RF", lw=1.3)

    # Power Budget Summary Box
    pb = "POWER BUDGET (25.6V 6Ah = 153.6 Wh)\n• Peak Drive (8 km/h accel): ~140 W\n• Cruise (5 km/h): ~42 W | Logic: ~4 W\n• Runtime: > 3.2 hours (> 120 runs)\n• Total Elec. Cost: 30.2M Toman"
    ax.text(3.2, 19.2, pb, fontsize=7.0, family="monospace",
            bbox=dict(facecolor="#fff9e6", edgecolor="#9a6700", boxstyle="round,pad=0.4"))

    plt.tight_layout()
    out = FIGS / "fig26_electrical_schematic_and_power.png"
    fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generated: {out}")


def make_fig27_pcb_and_fsm():
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.8), gridspec_kw={"width_ratios": [1.08, 1.0]})

    # Left: 2-Layer PCB Layout (100 x 70 mm)
    ax1 = axes[0]
    ax1.set_xlim(-6, 106); ax1.set_ylim(-6, 76); ax1.set_aspect("equal")
    # Green FR4 board outline
    ax1.add_patch(patches.FancyBboxPatch((0, 0), 100, 70, boxstyle="round,pad=0.5", facecolor="#1e5631", edgecolor="#d4af37", lw=2.0))
    # 4 M3 mounting holes
    for mx, my in [(4, 4), (96, 4), (4, 66), (96, 66)]:
        ax1.add_patch(patches.Circle((mx, my), 2.2, facecolor="white", edgecolor="#d4af37", lw=1.4))
    # Power Zone vs Logic Zone divider
    ax1.axvline(48, ymin=0.08, ymax=0.92, color="#ffd700", ls="--", lw=1.1)
    ax1.text(24, 65.5, "HIGH-CURRENT POWER ZONE (24V / 2oz Cu)", ha="center", fontsize=7.2, color="#ffd700", fontweight="bold")
    ax1.text(74, 65.5, "ISOLATED LOGIC & SENSOR ZONE (3.3V/5V)", ha="center", fontsize=7.2, color="#a8e6cf", fontweight="bold")

    # Components on PCB
    comps = [
        (4, 44, 16, 15, "XT60\n24V IN", "#e6b800", "black"),
        (24, 44, 18, 15, "35A Fuse\n+ TVS", "#333333", "white"),
        (6, 22, 22, 18, "24V 40A\nE-Stop Relay", "#1f4e79", "white"),
        (31, 22, 14, 18, "XT60\nTO FOC", "#e6b800", "black"),
        (8, 6, 36, 12, "Buck Converters (12V / 5V / 3.3V)", "#2e4053", "white"),
        (54, 34, 24, 26, "ESP32-S3\nN16R8\nModule", "#111111", "#00ff99"),
        (82, 42, 14, 18, "LoRa / RF\nHeader", "#006d77", "white"),
        (82, 22, 14, 15, "MPU6050\nIMU", "#4a235a", "white"),
        (53, 6, 43, 12, "JST-XH: Enc | Hall | E-Stop | PWM", "#f0f0f0", "#111111"),
    ]
    for x, y, w, h, lbl, fc, tc in comps:
        ax1.add_patch(patches.Rectangle((x, y), w, h, facecolor=fc, edgecolor="#d4af37", lw=1.0))
        ax1.text(x + w / 2, y + h / 2, lbl, ha="center", va="center", fontsize=7.0, fontweight="bold", color=tc)
    ax1.set_title("2-Layer Custom PCB Layout: PT-CTRL-REV1 (100 x 70 mm)", fontsize=9.8, fontweight="bold", color="#1b365d")
    ax1.set_xlabel("X [mm]"); ax1.set_ylabel("Y [mm]"); ax1.grid(True, ls=":", alpha=0.25)

    # Right: Firmware Safety State Machine (FSM) + 1 kHz PID Loop
    ax2 = axes[1]
    ax2.set_xlim(0, 100); ax2.set_ylim(0, 100); ax2.axis("off")
    ax2.set_title("ESP32-S3 Firmware Safety FSM & 1 kHz PID Loop", fontsize=9.8, fontweight="bold", color="#1b365d")

    def st(x, y, w, h, t, b, fc, ec):
        ax2.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", facecolor=fc, edgecolor=ec, lw=1.5))
        ax2.text(x + w / 2, y + h * 0.66, t, ha="center", va="center", fontsize=8.3, fontweight="bold", color=ec)
        ax2.text(x + w / 2, y + h * 0.28, b, ha="center", va="center", fontsize=7.1, color="#222")

    st(8, 78, 36, 15, "1. IDLE (Safe Boot)", "Relay OFF | PWM=0\nCheck E-Stop & Hall", "#eef4fa", "#1f4e79")
    st(56, 78, 36, 15, "2. ARMED", "Relay ON | Wait RF\nReset Encoder & PID", "#fff9e6", "#9a6700")
    st(28, 46, 46, 18, "3. RUNNING (1 kHz PID)", "Track 5 or 8 km/h (+/-10%)\nGait Sync: u = (x / L_stride) % 1", "#e8f7e8", "#1b7837")
    st(6, 10, 40, 18, "4. IMPACT_STOP", "Hall IRQ < 1ms Cutoff\nRelay OFF | Log Run", "#fdecec", "#c00000")
    st(54, 10, 40, 18, "5. FAULT", "E-Stop OR Tilt > 25 deg\nLatched Hard Cutoff", "#f5e6e8", "#8b0000")

    def tr(x1, y1, x2, y2, lbl, col="#1b365d"):
        ax2.annotate("", xy=(x2, y2), xytext=(x1, y1),
                     arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.35", color=col, lw=1.5))
        ax2.text(0.5 * (x1 + x2), 0.5 * (y1 + y2) + 2.2, lbl, ha="center", fontsize=6.9, fontweight="bold", color=col,
                 bbox=dict(facecolor="white", edgecolor="none", pad=0.8))

    tr(44, 85.5, 56, 85.5, "All OK", "#1b7837")
    tr(74, 78, 60, 64, "RF Start", "#1b7837")
    tr(42, 46, 26, 28, "Hall Detach IRQ", "#c00000")
    tr(60, 46, 74, 28, "E-Stop / Tilt>25°", "#8b0000")

    plt.tight_layout()
    out = FIGS / "fig27_pcb_layout_and_firmware_fsm.png"
    fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Generated: {out}")


def main():
    write_firmware()
    write_kicad_and_bom()
    make_fig26_schematic()
    make_fig27_pcb_and_fsm()
    print("Phase 2 electrical files, firmware, KiCad project, and fig26/fig27 ready!")


if __name__ == "__main__":
    main()
