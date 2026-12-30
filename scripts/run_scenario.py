#!/usr/bin/env python3
"""Orchestrator: CAD (build123d) -> Blender 5.3.1 render -> ffmpeg MP4 -> optional GitHub queue submit."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local_artifacts"
OPT_DIR = ROOT / "optimization"
BLENDER_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"

RES_MAP = {"480p": (640, 480), "720p": (1280, 720), "1080p": (1920, 1080)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--scenario", default="S1")
    p.add_argument("--mech", nargs="+", default=["mechA", "mechB", "mechC"])
    p.add_argument("--iteration", type=int, default=1)
    p.add_argument("--res", default="720p", choices=sorted(RES_MAP.keys()))
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    p.add_argument("--submit", action="store_true", help="Queue rendered videos to GitHub jobs/pending/")
    args = p.parse_args()

    sel_file = OPT_DIR / f"iteration_{args.iteration:02d}_selected.json"
    if not sel_file.exists():
        sys.exit(f"Missing {sel_file}. Run: .venv/bin/python -m optimization.optimize_pt --iteration {args.iteration}")

    sel_data = json.loads(sel_file.read_text())["selected"]
    w, h = RES_MAP[args.res]

    for mech in args.mech:
        run_id = f"{args.scenario}_{mech}_v{args.iteration:02d}_{args.res}"
        run_dir = LOCAL / run_id
        cad_dir = run_dir / "cad"
        run_dir.mkdir(parents=True, exist_ok=True)
        params_path = run_dir / "design_params.json"
        params = sel_data[mech]
        params_path.write_text(json.dumps(params, indent=2) + "\n")

        print(f"\n=== [{run_id}] Step 1/3: Generating build123d CAD ===")
        subprocess.run(
            [sys.executable, "-m", "cad_gen.build_pt_cad", "--params", str(params_path), "--out-dir", str(cad_dir)],
            cwd=ROOT, check=True,
        )

        print(f"=== [{run_id}] Step 2/3: Rendering in Blender 5.3.1 ({args.engine}, {w}x{h}) ===")
        subprocess.run(
            [
                BLENDER_BIN, "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", str(ROOT / "blender" / "render_scenario.py"), "--",
                "--cad-dir", str(cad_dir), "--out-dir", str(run_dir),
                "--scenario", args.scenario, "--mechanism", mech,
                "--linkage-stages", str(params.get("linkage_stages", 2)),
                "--width", str(w), "--height", str(h),
                "--samples", str(args.samples), "--engine", args.engine,
            ],
            cwd=ROOT, check=True,
        )

        print(f"=== [{run_id}] Step 3/3: Stitching MP4 with ffmpeg ===")
        out_mp4 = run_dir / "video.mp4"
        tmp_mp4 = run_dir / ".tmp_video.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-framerate", "30",
                "-start_number", "1", "-i", str(run_dir / "frames" / "frame_%04d.png"),
                "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(tmp_mp4),
            ],
            check=True,
        )
        os.replace(tmp_mp4, out_mp4)
        size_kb = out_mp4.stat().st_size / 1024.0
        print(f"READY: {out_mp4} ({size_kb:.1f} KB)")

        if args.submit:
            subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts" / "submit_job.py"),
                    "--run-id", run_id, "--video", str(out_mp4),
                    "--gt", str(run_dir / "ground_truth.csv"),
                    "--mechanism", mech, "--model", "yolov8m-pose.pt",
                ],
                cwd=ROOT, check=True,
            )


if __name__ == "__main__":
    main()
