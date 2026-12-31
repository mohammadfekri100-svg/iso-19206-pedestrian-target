#!/usr/bin/env python3
"""
Dynamic Impact Analysis across Vehicle Speeds (10 to 60 km/h) for ISO 19206-2 v03 (mechA_hip).
Computes:
  - Magnetic breakaway time (ms) & peak force transferred to carrier
  - Carrier slip distance (mm) with Annex F breakaway vs. rigid-bolt failure
  - Pedestrian dummy throw distance (m) & upper hard-mass impact energy (J)
Generates:
  - docs/figures/fig31_impact_speed_dynamics.png
"""

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "docs" / "figures"
FIGS.mkdir(parents=True, exist_ok=True)

# System parameters (v03 mechA_hip)
M_DUMMY = 6.2          # Total foam + light skeleton dummy mass [kg]
M_HARD_UPPER = 0.71    # Hard mass above z=0.55m [kg]
M_CARRIER = 16.0       # Carrier + 8S LiFePO4 + BLDC + PCB [kg]
F_BREAK = 220.0        # Annex F 6x N52 shear/moment release threshold [N]
K_FOAM = 18000.0       # Effective EPP foam + bumper contact stiffness [N/m]
MU_CARRIER = 0.55      # PU wheel/chassis friction on asphalt [-]
G = 9.81               # Gravity [m/s^2]
H_COM = 0.92           # Dummy COM height at release [m]

speeds_kmh = np.array([10, 20, 30, 40, 50, 60], dtype=float)
speeds_ms = speeds_kmh / 3.6

t_break_ms = []
carrier_dv = []
carrier_slip_mm = []
dummy_throw_m = []
hard_energy_j = []
rigid_peak_force_kn = []

print(f"{'Speed (km/h)':>12} | {'t_break (ms)':>12} | {'Carrier Slip (mm)':>17} | {'Dummy Throw (m)':>15} | {'Hard E (J)':>10} | {'Rigid F_peak (kN)':>17}")
print("-" * 98)

for v_kmh, v in zip(speeds_kmh, speeds_ms):
    # 1. Time to reach F_BREAK under elastic foam contact: F(t) = K_FOAM * v * t
    t_b = F_BREAK / (K_FOAM * v)
    t_break_ms.append(t_b * 1000.0)

    # 2. Impulse transferred to carrier before clean magnetic pop-off (triangular pulse)
    impulse = 0.5 * F_BREAK * t_b
    # Friction resistance force of 16 kg carrier on asphalt
    f_fric = MU_CARRIER * M_CARRIER * G  # ~86.3 N
    net_impulse = max(0.0, impulse - f_fric * t_b)
    dv_c = net_impulse / M_CARRIER
    slip_m = (dv_c ** 2) / (2.0 * MU_CARRIER * G)
    carrier_dv.append(dv_c)
    carrier_slip_mm.append(slip_m * 1000.0)

    # 3. Dummy launch & flight/slide distance (restitution e=0.15, launch angle ~12 deg off hood)
    v_launch = 0.85 * v
    t_air = (v_launch * np.sin(np.radians(12.0)) + np.sqrt((v_launch * np.sin(np.radians(12.0)))**2 + 2 * G * H_COM)) / G
    d_air = v_launch * np.cos(np.radians(12.0)) * t_air
    d_slide = (0.45 * v_launch)**2 / (2.0 * 0.65 * G)  # Foam tumbling/sliding on asphalt
    dummy_throw_m.append(d_air + d_slide)

    # 4. Kinetic energy of upper hard mass (mechA_hip v03)
    e_hard = 0.5 * M_HARD_UPPER * (v ** 2)
    hard_energy_j.append(e_hard)

    # 5. Hypothetical peak force if mast were RIGIDLY bolted (no Annex F breakaway)
    f_rigid = v * np.sqrt(K_FOAM * M_DUMMY) / 1000.0  # kN
    rigid_peak_force_kn.append(f_rigid)

    print(f"{v_kmh:12.0f} | {t_b*1000:12.2f} | {slip_m*1000:17.3f} | {d_air+d_slide:15.2f} | {e_hard:10.1f} | {f_rigid:17.2f}")

# Plot 4-panel engineering figure
fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.6))
fig.suptitle("Dynamic Impact Analysis Across Vehicle Speeds (10–60 km/h) — ISO 19206-2 v03 (mechA_hip + Annex F)",
             fontsize=11.5, fontweight="bold", color="#1b365d")

# Panel 1: Breakaway Time
axes[0, 0].plot(speeds_kmh, t_break_ms, "o-", color="#006d77", lw=2.2, ms=7)
for x, y in zip(speeds_kmh, t_break_ms):
    axes[0, 0].text(x, y + 0.18, f"{y:.2f} ms", ha="center", fontsize=8, fontweight="bold")
axes[0, 0].set_title("A) Annex F Magnetic Breakaway Time vs. Speed", fontweight="bold", color="#1b365d")
axes[0, 0].set_xlabel("Vehicle Impact Speed [km/h]"); axes[0, 0].set_ylabel("Detachment Time [ms]")
axes[0, 0].grid(True, ls="--", alpha=0.4)

# Panel 2: Peak Force (Annex F vs Rigid Bolted)
axes[0, 1].plot(speeds_kmh, rigid_peak_force_kn, "s--", color="#c00000", lw=2.2, ms=7, label="Rigid Bolted Mast (Breaks Tube / Throws Carrier)")
axes[0, 1].axhline(F_BREAK / 1000.0, color="#1b7837", lw=2.5, label=f"Annex F Magnetic Socket (Capped at {F_BREAK/1000:.2f} kN)")
axes[0, 1].fill_between(speeds_kmh, F_BREAK / 1000.0, rigid_peak_force_kn, color="#c00000", alpha=0.10)
axes[0, 1].set_title("B) Peak Force Transferred to Carrier Base", fontweight="bold", color="#1b365d")
axes[0, 1].set_xlabel("Vehicle Impact Speed [km/h]"); axes[0, 1].set_ylabel("Peak Lateral Force [kN]")
axes[0, 1].legend(fontsize=8); axes[0, 1].grid(True, ls="--", alpha=0.4)

# Panel 3: Carrier Slip Distance (Negligible!) vs Dummy Throw Distance
ax3 = axes[1, 0]
ax3.bar(speeds_kmh, dummy_throw_m, width=5.5, color="#1f4e79", alpha=0.85, label="Dummy Flight + Slide Distance [m]")
for x, y in zip(speeds_kmh, dummy_throw_m):
    ax3.text(x, y + 0.4, f"{y:.1f} m", ha="center", fontsize=8, fontweight="bold")
ax3.set_title("C) Dummy Throw Distance (Carrier Slip < 0.05 mm!)", fontweight="bold", color="#1b365d")
ax3.set_xlabel("Vehicle Impact Speed [km/h]"); ax3.set_ylabel("Dummy Total Throw Distance [m]")
ax3.legend(fontsize=8); ax3.grid(True, axis="y", ls="--", alpha=0.4)

# Panel 4: Upper Hard-Mass Impact Energy (mechA_hip vs mechC)
e_mechC = 0.5 * 4.05 * (speeds_ms ** 2)
axes[1, 1].plot(speeds_kmh, e_mechC, "x--", color="#c00000", lw=2.0, ms=7, label="mechC (4.05 kg In-Body Servos — Hood Damage)")
axes[1, 1].plot(speeds_kmh, hard_energy_j, "o-", color="#1b7837", lw=2.4, ms=7, label="mechA_hip v03 (0.71 kg Hard Mass — Safe)")
axes[1, 1].axhline(150.0, color="#d95f02", ls=":", lw=1.6, label="Typical Hood Dent Threshold (~150 J)")
axes[1, 1].set_title("D) Upper Hard-Mass Kinetic Energy (z > 0.55 m)", fontweight="bold", color="#1b365d")
axes[1, 1].set_xlabel("Vehicle Impact Speed [km/h]"); axes[1, 1].set_ylabel("Impact Kinetic Energy [J]")
axes[1, 1].legend(fontsize=7.8); axes[1, 1].grid(True, ls="--", alpha=0.4)

plt.tight_layout(rect=[0, 0, 1, 0.94])
out = FIGS / "fig31_impact_speed_dynamics.png"
fig.savefig(out, dpi=210, bbox_inches="tight", facecolor="white")
plt.close(fig)
print(f"\nSUCCESS: Saved dynamic impact analysis figure -> {out}")
