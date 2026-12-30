#!/usr/bin/env python3
"""Install project dependencies into .venv with a live progress bar and verify imports."""

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKGS = [
    ("pip (upgrade)", ["--upgrade", "pip"]),
    ("numpy & scipy", ["numpy", "scipy"]),
    ("pandas & tqdm", ["pandas", "tqdm"]),
    ("matplotlib & seaborn", ["matplotlib", "seaborn"]),
    ("pymoo & trimesh", ["pymoo", "trimesh"]),
    ("build123d (CAD kernel)", ["build123d"]),
]


def draw_bar(done, total, label, t0):
    pct = 100.0 * done / total
    filled = int(28 * done // total)
    bar = "#" * filled + "-" * (28 - filled)
    elapsed = time.monotonic() - t0
    sys.stdout.write(f"\r[Setup] [{bar}] {pct:5.1f}% ({done}/{total}) | {label:<26} | {elapsed:5.1f}s")
    sys.stdout.flush()


def main():
    t0 = time.monotonic()
    total = len(PKGS) + 1
    draw_bar(0, total, "Starting...", t0)

    for idx, (label, args) in enumerate(PKGS, 1):
        draw_bar(idx - 1, total, f"Installing {label}...", t0)
        res = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if res.returncode != 0:
            sys.stdout.write("\n")
            print(f"\nError while installing {label}:\n{res.stdout}")
            sys.exit(res.returncode)
        draw_bar(idx, total, f"Installed {label}", t0)

    draw_bar(len(PKGS), total, "Verifying CAD & data libs...", t0)
    import numpy, pandas, matplotlib, scipy, seaborn, tqdm, pymoo, trimesh, sqlite3
    from build123d import Box
    vol = Box(1, 2, 3).volume
    assert abs(vol - 6.0) < 1e-6, f"Unexpected CAD test volume: {vol}"

    draw_bar(total, total, "All packages verified!", t0)
    sys.stdout.write("\n")
    print(f"OK | Python {sys.version.split()[0]} | build123d Box(1,2,3).volume = {vol}")


if __name__ == "__main__":
    main()
