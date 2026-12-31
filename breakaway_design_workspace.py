#!/usr/bin/env python3
"""
PT Breakaway Design Workspace — Phase 01
========================================
A single-file engineering bookkeeping and specification-audit tool.

Scope:
- Stores the v03 project dimensions and mass properties.
- Checks arithmetic consistency and basic geometric constraints.
- Records unknown/verification-required properties explicitly.
- Produces JSON, CSV and Markdown audit reports.

Out of scope:
- Vehicle collision or impact simulation.
- Dummy trajectories, launch/wrap calculations, or collision replication.
- Magnet release-force prediction or connector failure-load sizing.
- Certification or a claim of compliance with BS ISO 19206-2:2018.

Run:
    python breakaway_design_workspace.py
    python breakaway_design_workspace.py --out ./outputs
    python breakaway_design_workspace.py --show-config
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# 1) Project configuration — values transcribed from the v03 review brief
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Dimensions:
    carrier_length_m: float = 0.760
    carrier_width_m: float = 0.520
    carrier_height_m: float = 0.065
    shell_wall_m: float = 0.005
    ramp_angle_deg: float = 18.0

    total_height_m: float = 1.800
    hip_height_m: float = 0.923
    thigh_length_m: float = 0.3978
    shin_length_m: float = 0.3852
    torso_height_m: float = 0.517
    torso_depth_m: float = 0.235
    torso_lean_deg: float = 5.0
    head_height_m: float = 0.260
    head_width_m: float = 0.170
    upper_arm_length_m: float = 0.300
    lower_arm_length_m: float = 0.280
    shoulder_half_width_m: float = 0.250


@dataclass(frozen=True)
class Masses:
    carrier_total_kg: float = 16.39
    dummy_only_kg: float = 6.15
    total_kg: float = 22.54
    mast_kg: float = 0.454


@dataclass(frozen=True)
class ConnectorInventory:
    magnet_count: int = 6
    dowel_pin_count: int = 2
    hall_sensor_count: int = 1
    magnet_grade_as_reported: str = "N52"


@dataclass(frozen=True)
class ProjectConfig:
    project_name: str = "PT-Breakaway-Simulator"
    source_document: str = "ISO 19206-2:2018 Review Pack v03"
    mechanism: str = "mechA_hip"
    dimensions: Dimensions = Dimensions()
    masses: Masses = Masses()
    connector: ConnectorInventory = ConnectorInventory()


CONFIG = ProjectConfig()


# ---------------------------------------------------------------------------
# 2) Validation model
# ---------------------------------------------------------------------------

@dataclass
class Check:
    check_id: str
    category: str
    status: str  # PASS, REVIEW, FAIL
    summary: str
    detail: str


def _finite_positive(value: float) -> bool:
    return math.isfinite(value) and value > 0.0


def run_audit(cfg: ProjectConfig) -> list[Check]:
    d, m, c = cfg.dimensions, cfg.masses, cfg.connector
    checks: list[Check] = []

    # Mass arithmetic
    mass_sum = m.carrier_total_kg + m.dummy_only_kg
    mass_ok = math.isclose(mass_sum, m.total_kg, rel_tol=0.0, abs_tol=1e-9)
    checks.append(Check(
        "MASS-001", "mass", "PASS" if mass_ok else "FAIL",
        "Carrier + dummy mass consistency",
        f"{m.carrier_total_kg:.3f} + {m.dummy_only_kg:.3f} = "
        f"{mass_sum:.3f} kg; stated total = {m.total_kg:.3f} kg."
    ))

    # Positive finite dimensions
    dimension_values = asdict(d)
    invalid = [k for k, v in dimension_values.items()
               if not _finite_positive(float(v))]
    checks.append(Check(
        "GEO-001", "geometry", "FAIL" if invalid else "PASS",
        "Dimensions are finite and positive",
        "Invalid fields: " + (", ".join(invalid) if invalid else "none")
    ))

    # Shell thickness smaller than carrier height
    shell_ok = d.shell_wall_m < d.carrier_height_m
    checks.append(Check(
        "GEO-002", "geometry", "PASS" if shell_ok else "FAIL",
        "Shell thickness is smaller than carrier height",
        f"Wall = {d.shell_wall_m * 1000:.1f} mm; "
        f"carrier height = {d.carrier_height_m * 1000:.1f} mm."
    ))

    # Angle sanity check only; not a structural validation
    angle_ok = 0.0 < d.ramp_angle_deg < 45.0
    checks.append(Check(
        "GEO-003", "geometry", "PASS" if angle_ok else "REVIEW",
        "Ramp angle is within a broad bookkeeping range",
        f"Recorded ramp angle = {d.ramp_angle_deg:.2f} deg. "
        "This check does not establish ramp strength or safe operation."
    ))

    # Vertical reference values
    vertical_ok = d.hip_height_m < d.total_height_m
    checks.append(Check(
        "GEO-004", "geometry", "PASS" if vertical_ok else "FAIL",
        "Hip reference is below total height",
        f"Hip datum = {d.hip_height_m:.4f} m; "
        f"overall height = {d.total_height_m:.4f} m."
    ))

    # Connector inventory completeness
    inventory_ok = (
        c.magnet_count > 0
        and c.dowel_pin_count > 0
        and c.hall_sensor_count > 0
    )
    checks.append(Check(
        "CON-001", "connector_inventory",
        "PASS" if inventory_ok else "FAIL",
        "Connector component inventory is populated",
        f"Magnets={c.magnet_count}, dowel pins={c.dowel_pin_count}, "
        f"Hall sensors={c.hall_sensor_count}. Inventory only; "
        "no release-force or strength inference is made."
    ))

    # Explicit evidence gaps
    checks.append(Check(
        "EVID-001", "evidence", "REVIEW",
        "Magnet force-distance characterization is not supplied",
        "The source brief does not provide a verified force-distance curve, "
        "test method, uncertainty, or validated release threshold."
    ))
    checks.append(Check(
        "EVID-002", "evidence", "REVIEW",
        "Material allowables and joint test data are not supplied",
        "Material grades, certified allowables, manufacturing tolerances, "
        "and repeatable connector test results require controlled evidence."
    ))
    checks.append(Check(
        "EVID-003", "evidence", "REVIEW",
        "Standards conformity is not established by this program",
        "This script checks recorded data consistency only. It is not a "
        "standards interpretation, certification, or compliance assessment."
    ))

    return checks


# ---------------------------------------------------------------------------
# 3) Report generation
# ---------------------------------------------------------------------------

def make_summary(cfg: ProjectConfig, checks: list[Check]) -> dict[str, Any]:
    counts = {
        status: sum(1 for item in checks if item.status == status)
        for status in ("PASS", "REVIEW", "FAIL")
    }
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "project": asdict(cfg),
        "audit_counts": counts,
        "overall_status": "FAIL" if counts["FAIL"] else (
            "REVIEW" if counts["REVIEW"] else "PASS"
        ),
        "scope_note": (
            "Specification and bookkeeping audit only; no collision, "
            "trajectory, release-force, or connector-strength simulation."
        ),
        "checks": [asdict(item) for item in checks],
    }


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )


def write_csv(path: Path, checks: list[Check]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["check_id", "category", "status", "summary", "detail"]
        )
        writer.writeheader()
        for item in checks:
            writer.writerow(asdict(item))


def write_markdown(path: Path, cfg: ProjectConfig,
                   checks: list[Check]) -> None:
    counts = {
        status: sum(1 for item in checks if item.status == status)
        for status in ("PASS", "REVIEW", "FAIL")
    }
    lines = [
        f"# {cfg.project_name} — Phase 01 Audit",
        "",
        f"- Source: {cfg.source_document}",
        f"- Mechanism: `{cfg.mechanism}`",
        f"- Generated (UTC): {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Recorded baseline",
        "",
        "| Parameter | Recorded value |",
        "|---|---:|",
        f"| Carrier envelope | {cfg.dimensions.carrier_length_m:.3f} × "
        f"{cfg.dimensions.carrier_width_m:.3f} × "
        f"{cfg.dimensions.carrier_height_m:.3f} m |",
        f"| Shell wall | {cfg.dimensions.shell_wall_m * 1000:.1f} mm |",
        f"| Carrier mass | {cfg.masses.carrier_total_kg:.3f} kg |",
        f"| Dummy mass | {cfg.masses.dummy_only_kg:.3f} kg |",
        f"| Stated combined mass | {cfg.masses.total_kg:.3f} kg |",
        f"| Connector inventory | {cfg.connector.magnet_count} magnets, "
        f"{cfg.connector.dowel_pin_count} dowel pins, "
        f"{cfg.connector.hall_sensor_count} Hall sensor |",
        "",
        "## Audit summary",
        "",
        f"- PASS: {counts['PASS']}",
        f"- REVIEW: {counts['REVIEW']}",
        f"- FAIL: {counts['FAIL']}",
        "",
        "## Checks",
        "",
        "| ID | Category | Status | Check |",
        "|---|---|---|---|",
    ]
    for item in checks:
        lines.append(
            f"| {item.check_id} | {item.category} | **{item.status}** "
            f"| {item.summary} |"
        )
    lines += ["", "## Details", ""]
    for item in checks:
        lines += [
            f"### {item.check_id} — {item.summary}",
            "",
            item.detail,
            ""
        ]
    lines += [
        "## Engineering limitations",
        "",
        "This report is a consistency audit of values transcribed from the "
        "project review brief. It does not calculate impact behavior, "
        "trajectory, breakaway force, connector strength, or certification.",
        "",
        "Unknown values must remain marked as unknown until supported by "
        "traceable drawings, supplier data, calibrated measurements, and "
        "documented laboratory results.",
        ""
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def print_console(checks: list[Check]) -> None:
    print("\nPT Breakaway Design Workspace — Phase 01")
    print("=" * 48)
    for item in checks:
        print(f"[{item.status:6}] {item.check_id}: {item.summary}")
    print("-" * 48)
    print("Audit complete. REVIEW items require documentary or lab evidence.")


# ---------------------------------------------------------------------------
# 4) Main
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path("outputs/phase01"),
        help="Directory for generated reports (default: outputs/phase01)"
    )
    parser.add_argument(
        "--show-config", action="store_true",
        help="Print the source-derived configuration as JSON"
    )
    args = parser.parse_args()

    if args.show_config:
        print(json.dumps(asdict(CONFIG), indent=2, ensure_ascii=False))
        return 0

    checks = run_audit(CONFIG)
    args.out.mkdir(parents=True, exist_ok=True)

    payload = make_summary(CONFIG, checks)
    write_json(args.out / "phase01_audit.json", payload)
    write_csv(args.out / "phase01_checks.csv", checks)
    write_markdown(args.out / "phase01_audit.md", CONFIG, checks)
    print_console(checks)

    print(f"\nReports written to: {args.out.resolve()}")
    print("Files: phase01_audit.json, phase01_checks.csv, phase01_audit.md")

    return 1 if any(item.status == "FAIL" for item in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())
