#!/usr/bin/env python3
"""Move breakaway_design_workspace.py from ~/Downloads into the project root and run it."""

import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path.home() / "Downloads" / "breakaway_design_workspace.py"
DST = ROOT / "breakaway_design_workspace.py"

if not SRC.exists():
    print(f"ERROR: File not found at {SRC}", file=sys.stderr)
    sys.exit(1)

if DST.exists():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = ROOT / "local_artifacts" / f"breakaway_design_workspace.bak_{stamp}.py"
    bak.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(DST, bak)
    print(f"Backed up existing destination to {bak.relative_to(ROOT)}")

shutil.move(str(SRC), str(DST))
print(f"Moved {SRC} -> {DST}")

res = subprocess.run([sys.executable, str(DST)], cwd=ROOT)
sys.exit(res.returncode)
