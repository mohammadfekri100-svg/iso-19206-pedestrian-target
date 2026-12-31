#!/usr/bin/env python3
"""
Scaffold the PT-Breakaway-Simulator phase inside the existing iso-19206-pedestrian-target repository.
"""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
SIM = ROOT / "PT-Breakaway-Simulator"

dirs = [
    SIM / "docs",
    SIM / "models",
    SIM / "simulation",
    SIM / "tests",
    SIM / "outputs" / "storyboard",
    SIM / "outputs" / "reports",
]
for d in dirs:
    d.mkdir(parents=True, exist_ok=True)

(SIM / "requirements.txt").write_text(
    "numpy>=1.26\nmatplotlib>=3.8\npytest>=8.0\n", encoding="utf-8"
)

(SIM / "config.py").write_text(
    '''"""Configuration parameters for Annex F magnetic breakaway socket (v03 baseline)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SocketConfig:
    num_magnets: int = 6
    magnet_grade: str = "N52"
    magnet_radius_mm: float = 6.0
    magnet_height_mm: float = 5.0
    pitch_circle_radius_mm: float = 28.0
    dowel_pin_count: int = 2
    dowel_pin_diameter_mm: float = 6.0
    residual_air_gap_mm: float = 0.25
    target_breakaway_force_n: float = 220.0
    carrier_mass_kg: float = 16.0
    friction_coeff: float = 0.55
    gravity_mps2: float = 9.81
''',
    encoding="utf-8",
)

(SIM / "docs" / "engineering_spec.md").write_text(
    "# Engineering Specification — Annex F Breakaway Socket\n\n"
    "Independent quasi-static and parametric detachment model derived from `v03` carrier baseline.\n",
    encoding="utf-8",
)
(SIM / "docs" / "design_assumptions.md").write_text(
    "# Design Assumptions\n\n"
    "- Magnetic flux density and shear resistance are evaluated parametrically.\n"
    "- Dowel pins carry lateral alignment loads prior to shear release.\n",
    encoding="utf-8",
)
(SIM / "docs" / "validation_plan.md").write_text(
    "# Validation Plan\n\n"
    "Compare predicted pull-off and shear release forces against benchtop load-cell measurements.\n",
    encoding="utf-8",
)

(SIM / "models" / "annex_f_socket.py").write_text(
    '''"""Annex F 6-magnet breakaway socket model."""

import math
from config import SocketConfig


def magnet_ring_coordinates_mm(cfg: SocketConfig) -> list[tuple[float, float]]:
    return [
        (
            cfg.pitch_circle_radius_mm * math.cos(2 * math.pi * i / cfg.num_magnets),
            cfg.pitch_circle_radius_mm * math.sin(2 * math.pi * i / cfg.num_magnets),
        )
        for i in range(cfg.num_magnets)
    ]


def nominal_pull_force_n(cfg: SocketConfig, br_tesla: float = 1.45) -> float:
    area_m2 = math.pi * (cfg.magnet_radius_mm * 1e-3) ** 2
    mu_0 = 4e-7 * math.pi
    gap_m = max(cfg.residual_air_gap_mm * 1e-3, 1e-4)
    # Simplified dipole/pole approximation scaled for engineering sweep
    single_n = (br_tesla ** 2) * area_m2 / (2 * mu_0) * (cfg.magnet_height_mm / (cfg.magnet_height_mm + gap_m * 1e3))
    return cfg.num_magnets * single_n
''',
    encoding="utf-8",
)

(SIM / "simulation" / "geometry.py").write_text(
    '''"""Geometry helpers for PT-Breakaway-Simulator."""

from config import SocketConfig
from models.annex_f_socket import magnet_ring_coordinates_mm


def socket_summary(cfg: SocketConfig) -> dict:
    coords = magnet_ring_coordinates_mm(cfg)
    return {
        "magnet_count": len(coords),
        "pitch_circle_radius_mm": cfg.pitch_circle_radius_mm,
        "coordinates_mm": coords,
    }
''',
    encoding="utf-8",
)

(SIM / "simulation" / "static_analysis.py").write_text(
    '''"""Static breakaway margin and carrier slip check."""

from config import SocketConfig
from models.annex_f_socket import nominal_pull_force_n


def evaluate_static_release(cfg: SocketConfig, shear_ratio: float = 0.35) -> dict:
    f_pull = nominal_pull_force_n(cfg)
    f_shear = f_pull * shear_ratio
    f_fric = cfg.carrier_mass_kg * cfg.gravity_mps2 * cfg.friction_coeff
    return {
        "nominal_pull_n": round(f_pull, 2),
        "estimated_shear_n": round(f_shear, 2),
        "carrier_friction_n": round(f_fric, 2),
        "target_breakaway_n": cfg.target_breakaway_force_n,
    }
''',
    encoding="utf-8",
)

(SIM / "simulation" / "parameter_sweep.py").write_text(
    '''"""Parameter sweep over residual air gap."""

from config import SocketConfig
from models.annex_f_socket import nominal_pull_force_n


def sweep_air_gap_mm(gaps_mm: list[float]) -> list[dict]:
    rows = []
    for g in gaps_mm:
        cfg = SocketConfig(residual_air_gap_mm=g)
        rows.append({"gap_mm": g, "pull_n": round(nominal_pull_force_n(cfg), 2)})
    return rows
''',
    encoding="utf-8",
)

(SIM / "simulation" / "visualization.py").write_text(
    '''"""Save parameter sweep plot to outputs/reports."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from simulation.parameter_sweep import sweep_air_gap_mm


def save_gap_sweep_plot(out_path: Path) -> Path:
    gaps = [0.05, 0.15, 0.25, 0.5, 1.0, 2.0]
    rows = sweep_air_gap_mm(gaps)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot([r["gap_mm"] for r in rows], [r["pull_n"] for r in rows], marker="o")
    ax.set_xlabel("Residual Air Gap [mm]")
    ax.set_ylabel("Nominal Pull Force [N]")
    ax.set_title("Annex F Gap Sensitivity")
    ax.grid(True, ls="--", alpha=0.4)
    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return out_path
''',
    encoding="utf-8",
)

(SIM / "tests" / "test_geometry.py").write_text(
    '''import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import SocketConfig
from simulation.geometry import socket_summary
from simulation.static_analysis import evaluate_static_release


def test_socket_geometry_and_statics():
    cfg = SocketConfig()
    summary = socket_summary(cfg)
    assert summary["magnet_count"] == 6
    res = evaluate_static_release(cfg)
    assert res["nominal_pull_n"] > 0
''',
    encoding="utf-8",
)

(SIM / "README.md").write_text(
    "# PT-Breakaway-Simulator\n\n"
    "Integrated inside `iso-19206-pedestrian-target` for Annex F breakaway socket modeling, "
    "static checks, air-gap sweeps, and verification tests.\n",
    encoding="utf-8",
)

props_path = ROOT / "local_artifacts" / "v03_fabrication_cad" / "cad_v03_properties.json"
if props_path.exists():
    (SIM / "outputs" / "reports" / "v03_baseline_snapshot.json").write_text(
        json.dumps({"source": str(props_path.relative_to(ROOT)), "status": "linked"}, indent=2),
        encoding="utf-8",
    )

print(f"Scaffolded {SIM}")
