#!/usr/bin/env python3
"""Package a rendered video + ground_truth.csv into jobs/pending/<RUN_ID>/ atomically with a progress bar and push to GitHub."""

import argparse
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PENDING = ROOT / "jobs" / "pending"


def copy_atomic_progress(src: Path, dst: Path):
    total = src.stat().st_size
    tmp = dst.with_name(f".tmp_{dst.name}")
    copied = 0
    chunk = 128 * 1024
    t0 = time.monotonic()
    with src.open("rb") as f_in, tmp.open("wb") as f_out:
        while True:
            buf = f_in.read(chunk)
            if not buf:
                break
            f_out.write(buf)
            copied += len(buf)
            pct = (copied / total * 100.0) if total > 0 else 100.0
            filled = int(26 * pct // 100)
            bar = "#" * filled + "-" * (26 - filled)
            elapsed = time.monotonic() - t0
            sys.stdout.write(
                f"\r[{bar}] {pct:5.1f}% | {src.name} ({copied/1024:.1f}/{total/1024:.1f} KB) | {elapsed:.2f}s"
            )
            sys.stdout.flush()
    os.replace(tmp, dst)
    sys.stdout.write("\n")


def main():
    p = argparse.ArgumentParser(description="Submit a Blender scenario job to GitHub queue")
    p.add_argument("--run-id", required=True, help="e.g. S1_v02_ik_720p")
    p.add_argument("--video", required=True, help="Path to MP4 file")
    p.add_argument("--gt", default="", help="Optional path to ground_truth.csv")
    p.add_argument("--mechanism", default="baseline", help="mechA | mechB | mechC | baseline")
    p.add_argument("--model", default="yolov8m-pose.pt", help="YOLO model for Colab")
    p.add_argument("--no-push", action="store_true", help="Stage & commit only without pushing")
    args = p.parse_args()

    vid = Path(args.video)
    if not vid.exists():
        sys.exit(f"Error: video not found: {vid}")
    if vid.stat().st_size > 25 * 1024 * 1024:
        sys.exit("Error: video exceeds 25 MB; compress it or use GitHub Releases.")

    job_dir = PENDING / args.run_id
    job_dir.mkdir(parents=True, exist_ok=True)

    copy_atomic_progress(vid, job_dir / "video.mp4")
    has_gt = False
    if args.gt and Path(args.gt).exists():
        copy_atomic_progress(Path(args.gt), job_dir / "ground_truth.csv")
        has_gt = True

    meta = {
        "run_id": args.run_id,
        "mechanism": args.mechanism,
        "model": args.model,
        "has_gt": has_gt,
        "submitted_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    tmp_json = job_dir / ".tmp_job.json"
    tmp_json.write_text(json.dumps(meta, indent=2) + "\n")
    os.replace(tmp_json, job_dir / "job.json")

    subprocess.run(["git", "add", f"jobs/pending/{args.run_id}"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", f"Queue job {args.run_id}"], cwd=ROOT, check=True)
    if not args.no_push:
        subprocess.run(["git", "push"], cwd=ROOT, check=True)
    print(f"DONE. Job '{args.run_id}' is queued on GitHub.")


if __name__ == "__main__":
    main()
