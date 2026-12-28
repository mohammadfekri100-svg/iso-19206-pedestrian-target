#!/usr/bin/env python3
"""
Archive a simulation run into media/runs/<RUN_ID>/ atomically with a progress bar,
save metadata.json, and append a clean row to EXPERIMENTS.md.
"""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "media" / "runs"
REGISTRY = ROOT / "EXPERIMENTS.md"
BLENDER_BIN = "/Applications/Blender.app/Contents/MacOS/Blender"


def get_git_commit():
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL
        )
        return out.decode().strip()
    except Exception:
        return "uncommitted"


def get_blender_version():
    try:
        out = subprocess.check_output([BLENDER_BIN, "--version"], stderr=subprocess.DEVNULL).decode()
        m = re.search(r"Blender\s+([0-9]+\.[0-9]+\.[0-9]+)", out)
        return m.group(1) if m else "unknown"
    except Exception:
        return "unknown"


def copy_atomic_with_progress(src: Path, dst: Path, label: str):
    total = src.stat().st_size
    tmp = dst.with_name(f".tmp_{dst.name}")
    copied = 0
    chunk_size = 256 * 1024
    t0 = time.monotonic()

    with src.open("rb") as f_in, tmp.open("wb") as f_out:
        while True:
            buf = f_in.read(chunk_size)
            if not buf:
                break
            f_out.write(buf)
            copied += len(buf)
            pct = (copied / total * 100) if total > 0 else 100.0
            filled = int(24 * pct // 100)
            bar = "#" * filled + "-" * (24 - filled)
            elapsed = time.monotonic() - t0
            sys.stdout.write(
                f"\r[{bar}] {pct:5.1f}% | {label} ({copied/1024:.1f}/{total/1024:.1f} KB) | {elapsed:.2f}s"
            )
            sys.stdout.flush()
    os.replace(tmp, dst)
    sys.stdout.write("\n")


def main():
    p = argparse.ArgumentParser(description="Archive a Blender/Colab run and log it in EXPERIMENTS.md")
    p.add_argument("--run-id", required=True, help="e.g. S1_v02_ik_720p")
    p.add_argument("--scenario", required=True, help="e.g. S1")
    p.add_argument("--script", required=True, help="Relative path to Blender script")
    p.add_argument("--video", default="", help="Path to rendered MP4 video")
    p.add_argument("--gt", default="", help="Path to ground_truth.csv")
    p.add_argument("--colab", default="Pending", help="Colab notebook / status")
    p.add_argument("--notes", default="", help="Short notes about parameters or results")
    args = p.parse_args()

    run_dir = RUNS_DIR / args.run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    blender_ver = get_blender_version()
    git_commit = get_git_commit()
    today = datetime.date.today().isoformat()

    video_rel = "-"
    if args.video:
        src_v = Path(args.video)
        if src_v.exists():
            dst_v = run_dir / f"{args.run_id}.mp4"
            copy_atomic_with_progress(src_v, dst_v, f"Copying {dst_v.name}")
            video_rel = str(dst_v.relative_to(ROOT))
        else:
            print(f"Warning: video not found at {src_v}", file=sys.stderr)

    gt_rel = "-"
    if args.gt:
        src_gt = Path(args.gt)
        if src_gt.exists():
            dst_gt = run_dir / "ground_truth.csv"
            copy_atomic_with_progress(src_gt, dst_gt, "Copying ground_truth.csv")
            gt_rel = str(dst_gt.relative_to(ROOT))
        else:
            print(f"Warning: ground truth not found at {src_gt}", file=sys.stderr)

    meta = {
        "run_id": args.run_id,
        "date": today,
        "scenario": args.scenario,
        "blender_version": blender_ver,
        "script": args.script,
        "git_commit": git_commit,
        "local_video": video_rel,
        "ground_truth": gt_rel,
        "colab_status": args.colab,
        "notes": args.notes,
    }
    meta_path = run_dir / "metadata.json"
    tmp_meta = run_dir / ".tmp_metadata.json"
    tmp_meta.write_text(json.dumps(meta, indent=2) + "\n")
    os.replace(tmp_meta, meta_path)

    safe_notes = args.notes.replace("|", "/")
    row = (
        f"| `{args.run_id}` | {today} | {args.scenario} | {blender_ver} | "
        f"`{args.script}` | `{git_commit}` | `{video_rel}` | {args.colab} | {safe_notes} |\n"
    )

    content = REGISTRY.read_text() if REGISTRY.exists() else ""
    if f"| `{args.run_id}` |" in content:
        print(f"Run ID '{args.run_id}' already exists in EXPERIMENTS.md (metadata.json updated).")
    else:
        with REGISTRY.open("a") as fh:
            fh.write(row)
        print(f"Logged '{args.run_id}' to EXPERIMENTS.md successfully.")


if __name__ == "__main__":
    main()
