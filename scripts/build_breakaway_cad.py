#!/usr/bin/env python3
"""Parametric CAD generator (STEP + STL) for Annex F Breakaway Socket with properly aligned 4x Gusset ribs."""

from pathlib import Path
from build123d import (
    BuildPart, BuildSketch, BuildLine, Cylinder, Cone, Locations, PolarLocations,
    Mode, Plane, Polyline, make_face, extrude, export_step, export_stl, Compound, add
)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "cad"
OUT.mkdir(parents=True, exist_ok=True)

R_PIVOT = 65.0
R_PITCH = 45.0
R_MAG = 10.15
H_MAG = 8.0
R_BOLT = 56.0
R_PIN = 32.0

with BuildPart() as base_flange:
    Cylinder(radius=R_PIVOT, height=14.0)
    with Locations((0, 0, 7.0)):
        with PolarLocations(radius=R_PITCH, count=6, start_angle=30):
            Cylinder(radius=R_MAG, height=H_MAG, mode=Mode.SUBTRACT)
        with PolarLocations(radius=R_BOLT, count=6, start_angle=0):
            Cylinder(radius=2.6, height=20.0, mode=Mode.SUBTRACT)
    for sgn in (-1.0, 1.0):
        with Locations((sgn * R_PIN, 0, 12.0)):
            Cylinder(radius=5.0, height=10.0)
        with Locations((sgn * R_PIN, 0, 20.5)):
            Cone(bottom_radius=5.0, top_radius=1.5, height=7.0)

with BuildPart() as single_gusset:
    with BuildSketch(Plane.XZ):
        with BuildLine():
            Polyline((23.0, 37.0), (52.0, 37.0), (23.0, 61.0), close=True)
        make_face()
    extrude(amount=2.0, both=True)

with BuildPart() as upper_flange:
    with Locations((0, 0, 32.0)):
        Cylinder(radius=R_PIVOT, height=10.0)
        with Locations((0, 0, 17.0)):
            Cylinder(radius=24.0, height=24.0)
            Cylinder(radius=16.1, height=40.0, mode=Mode.SUBTRACT)
        with PolarLocations(radius=R_BOLT, count=6, start_angle=0):
            Cylinder(radius=2.7, height=16.0, mode=Mode.SUBTRACT)
        for sgn in (-1.0, 1.0):
            with Locations((sgn * R_PIN, 0, 0)):
                Cylinder(radius=5.2, height=14.0, mode=Mode.SUBTRACT)
    with PolarLocations(radius=0.0, count=4, start_angle=45.0):
        add(single_gusset.part)

assembly = Compound(children=[base_flange.part, upper_flange.part])
step_path = OUT / "breakaway_socket_rev1.step"
stl_path = OUT / "breakaway_socket_rev1.stl"
export_step(assembly, str(step_path))
export_stl(assembly, str(stl_path))
print(f"SUCCESS: Fixed CAD STEP -> {step_path}")
print(f"SUCCESS: Fixed CAD STL  -> {stl_path}")
