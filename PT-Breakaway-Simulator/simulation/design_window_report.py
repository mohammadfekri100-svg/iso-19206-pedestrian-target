#!/usr/bin/env python3
"""Compute baseline breakaway engineering numbers and plot the safe design window."""

import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SIM_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SIM_ROOT))

from models.annex_f_socket import BreakawaySpec, overturning_analysis, total_pull_force_n

OUT = SIM_ROOT / "outputs" / "reports"
OUT.mkdir(parents=True, exist_ok=True)

spec = BreakawaySpec()
res = overturning_analysis(spec)
(OUT / "breakaway_engineering_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")

print("=== Annex F Breakaway Engineering Summary ===")
for k, v in res.items():
    print(f"  {k:32s}: {v}")

# Plot 1: Air-gap sensitivity & Plot 2: Safe Design Window (R_pivot vs Total Pull Force)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))

gaps = np.linspace(0.05, 1.5, 60)
pulls = [total_pull_force_n(spec, g) for g in gaps]
ax1.plot(gaps, pulls, color="#1d4ed8", lw=2.2)
ax1.axvline(spec.residual_air_gap_mm, color="#dc2626", ls="--", label=f"Nominal gap = {spec.residual_air_gap_mm} mm")
ax1.set_xlabel("Residual Air Gap g [mm]")
ax1.set_ylabel("Total Axial Pull Force [N]")
ax1.set_title("Magnetic Pull Force vs. Air Gap")
ax1.grid(True, ls="--", alpha=0.4)
ax1.legend()

r_piv = np.linspace(30, 90, 100)  # mm
m_req = res["required_accel_moment_nm"]
f_min = m_req / (r_piv * 1e-3)
f_max = (spec.max_impact_lat_force_n * spec.dummy_cog_height_m) / (r_piv * 1e-3)

ax2.plot(r_piv, f_min, color="#dc2626", lw=2.0, label="Min Pull (Accel Stability SF=1.5)")
ax2.plot(r_piv, f_max, color="#15803d", lw=2.0, label="Max Pull (Safe Impact Release)")
ax2.fill_between(r_piv, f_min, np.minimum(f_max, 1200), where=(f_max > f_min), color="#bbf7d0", alpha=0.45, label="Safe Design Window")
ax2.scatter([spec.pivot_radius_mm], [res["total_pull_n"]], color="#0f172a", s=70, zorder=5, label="Baseline Design Point")
ax2.set_ylim(0, 1000)
ax2.set_xlabel("Flange Pivot Radius R_pivot [mm]")
ax2.set_ylabel("Total Axial Pull Force [N]")
ax2.set_title("Breakaway Socket Safe Design Window")
ax2.grid(True, ls="--", alpha=0.4)
ax2.legend(fontsize=8)

plt.tight_layout()
fig_path = OUT / "breakaway_design_window.png"
fig.savefig(fig_path, dpi=200, bbox_inches="tight")
plt.close(fig)
print(f"Saved design window plot -> {fig_path}")
