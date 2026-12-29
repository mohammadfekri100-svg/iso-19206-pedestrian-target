#!/usr/bin/env python3
"""Copy rendered videos and ground_truth.csv to Google Drive (MyDrive/ISO_19206_PT) with a progress bar."""

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EMAIL = "fekrimohammad100@gmail.com"
CLOUD_STORAGE = Path.home() / "Library" / "CloudStorage"


def find_gdrive_root():
    exact = CLOUD_STORAGE / f"GoogleDrive-{EMAIL}" / "My Drive"
    if exact.exists():
        return exact
    if CLOUD_STORAGE.exists():
        for p in CLOUD_STORAGE.glob("GoogleDrive-*"):
            md = p / "My Drive"
            if md.exists():
                return md
    return None


def copy_with_progress(src: Path, dst: Path):
    total = src.stat().st_size
    tmp = dst.with_name(f".tmp_{dst.name}")
    copied = 0
    chunk = 256 * 1024
    t0 = time.monotonic()

    with src.open("rb") as f_in, tmp.open("wb") as f_out:
        while True:
            buf = f_in.read(chunk)
            if not buf:
                break
            f_out.write(buf)
            copied += len(buf)
            pct = (copied / total * 100.0) if total > 0 else 100.0
            filled = int(28 * pct // 100)
            bar = "#" * filled + "-" * (28 - filled)
            elapsed = time.monotonic() - t0
            speed = (copied / 1024 / 1024) / max(elapsed, 1e-3)
            sys.stdout.write(
                f"\r[{bar}] {pct:5.1f}% | {src.name} ({copied/1024:.1f}/{total/1024:.1f} KB) | {speed:.1f} MB/s"
            )
            sys.stdout.flush()
    os.replace(tmp, dst)
    sys.stdout.write("\n")


def main():
    files_to_send = []
    for rel in ["media/poc_scenario_hq.mp4", "media/poc_scenario.mp4", "media/ground_truth.csv"]:
        p = ROOT / rel
        if p.exists():
            files_to_send.append(p)

    if not files_to_send:
        sys.exit("No rendered MP4 or ground_truth.csv found in media/.")

    gdrive = find_gdrive_root()
    if gdrive is None:
        print("Google Drive for Desktop is not mounted in ~/Library/CloudStorage/.")
        print("Use rclone instead (one-time setup):")
        print("  brew install rclone")
        print("  rclone config   # New remote -> name: gdrive -> storage: drive -> sign in with fekrimohammad100@gmail.com")
        print("  rclone copy --progress media/poc_scenario.mp4 gdrive:ISO_19206_PT/")
        sys.exit(2)

    target_dir = gdrive / "ISO_19206_PT"
    target_dir.mkdir(parents=True, exist_ok=True)
    print(f"Uploading {len(files_to_send)} file(s) to: {target_dir}\n")

    for idx, src in enumerate(files_to_send, 1):
        print(f"({idx}/{len(files_to_send)}) Transferring {src.name}...")
        copy_with_progress(src, target_dir / src.name)

    print("\nDONE! Files are syncing to Google Drive -> MyDrive/ISO_19206_PT/")


if __name__ == "__main__":
    main()
