/**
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
