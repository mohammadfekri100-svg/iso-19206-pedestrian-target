#!/usr/bin/env python3
"""Atomically import pt_pipeline.zip (or unzipped folder) into the repo with a live progress bar."""

import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def show_bar(done, total, label):
    pct = 100.0 * done / max(1, total)
    filled = int(28 * done // max(1, total))
    bar = "#" * filled + "-" * (28 - filled)
    sys.stdout.write(f"\r[Import] [{bar}] {pct:5.1f}% ({done}/{total}) | {str(label)[:36]:<36}")
    sys.stdout.flush()


def find_source(custom_path=None):
    if custom_path:
        p = Path(custom_path).expanduser().resolve()
        if p.exists():
            return p
        sys.exit(f"Path not found: {p}")

    bases = [Path.home() / "Downloads", Path.home() / "Desktop", Path.home() / "Documents", ROOT]
    for base in bases:
        if not base.exists():
            continue
        zips = sorted(base.glob("*pt_pipeline*.zip"), key=lambda x: x.stat().st_mtime, reverse=True)
        if zips:
            return zips[0]
    for base in bases:
        if not base.exists():
            continue
        for cand in [base / "pt_pipeline", *sorted(base.glob("*pt_pipeline*"))]:
            if cand.is_dir() and (cand / "PIPELINE.md").exists():
                return cand
    sys.exit("pt_pipeline.zip not found. Download it from Claude to ~/Downloads, then re-run.")


def main():
    src = find_source(sys.argv[1] if len(sys.argv) > 1 else None)
    skipped = []

    if src.is_file() and src.suffix.lower() == ".zip":
        with zipfile.ZipFile(src, "r") as zf:
            members = [m for m in zf.infolist() if not m.is_dir() and "__MACOSX" not in m.filename]
            for idx, m in enumerate(members, 1):
                parts = Path(m.filename).parts
                rel = (
                    Path(*parts[1:])
                    if (len(parts) > 1 and parts[0] in ("pt_pipeline", "iso-19206-pedestrian-target"))
                    else Path(m.filename)
                )
                dst = ROOT / rel
                if dst.exists():
                    skipped.append(str(rel))
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    tmp = dst.with_name(f".tmp_{dst.name}")
                    with zf.open(m) as f_in, tmp.open("wb") as f_out:
                        f_out.write(f_in.read())
                    os.replace(tmp, dst)
                show_bar(idx, len(members), rel)
    else:
        files = [p for p in src.rglob("*") if p.is_file() and ".DS_Store" not in p.name]
        for idx, f in enumerate(files, 1):
            rel = f.relative_to(src)
            dst = ROOT / rel
            if dst.exists():
                skipped.append(str(rel))
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                tmp = dst.with_name(f".tmp_{dst.name}")
                tmp.write_bytes(f.read_bytes())
                os.replace(tmp, dst)
            show_bar(idx, len(files), rel)

    sys.stdout.write("\n")
    print(f"Imported from: {src}")
    print(f"Skipped existing files: {len(skipped)}")
    if skipped:
        print("  Skipped:", skipped)


if __name__ == "__main__":
    main()
