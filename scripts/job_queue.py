#!/usr/bin/env python3
"""Collect completed Colab job results from GitHub jobs/done/ into SQLite + feedback JSON."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from data.db_manager import export_all_csvs, init_db, log_cv_validation

ROOT = Path(__file__).resolve().parent.parent
DONE_DIR = ROOT / "jobs" / "done"
FEEDBACK_PATH = ROOT / "optimization" / "cv_feedback.json"


def collect():
    subprocess.run(["git", "pull", "--rebase", "--autostash"], cwd=ROOT, check=False)
    conn = init_db()
    summaries = sorted(DONE_DIR.glob("*/metrics_summary.json"))
    if not summaries:
        print("No completed CV summaries found in jobs/done/ yet.")
        conn.close()
        return

    feedback = {}
    for sf in summaries:
        d = json.loads(sf.read_text())
        run_id = d.get("run_id", sf.parent.name)
        parts = run_id.split("_")
        scenario = parts[0] if len(parts) > 0 else "S1"
        mech = d.get("mechanism") or (parts[1] if len(parts) > 1 else "unknown")
        iter_num = 1
        for p in parts:
            if p.startswith("v") and p[1:].isdigit():
                iter_num = int(p[1:])
        rec = {
            "run_id": run_id,
            "iteration": iter_num,
            "mechanism": mech,
            "scenario": scenario,
            "model": d.get("model", "yolov8m-pose.pt"),
            "imgsz": int(d.get("imgsz", 1280)),
            "detection_rate_pct": d.get("detection_rate_pct"),
            "mean_confidence": d.get("mean_confidence"),
            "depth_mae_m": d.get("depth_mae_m"),
            "depth_rmse_m": d.get("depth_rmse_m"),
            "pose_knee_rmse_deg": d.get("pose_knee_rmse_deg"),
            "aeb_trigger_time_s": d.get("aeb_trigger_time_s"),
            "final_clearance_m": d.get("final_clearance_m"),
            "carrier_bbox_leakage_px": d.get("carrier_bbox_leakage_px"),
        }
        log_cv_validation(conn, rec)
        pen = 0.0
        if rec["mean_confidence"] is not None and rec["mean_confidence"] < 0.70:
            pen += (0.70 - rec["mean_confidence"]) * 5.0
        if rec["detection_rate_pct"] is not None and rec["detection_rate_pct"] < 65.0:
            pen += (65.0 - rec["detection_rate_pct"]) * 0.05
        feedback[mech] = round(max(feedback.get(mech, 0.0), pen), 4)
        print(f"Collected {run_id}: det={rec['detection_rate_pct']}% | conf={rec['mean_confidence']} | MAE={rec['depth_mae_m']}m | pen={pen:.3f}")

    counts = export_all_csvs(conn)
    conn.close()
    tmp = FEEDBACK_PATH.with_name(".tmp_cv_feedback.json")
    tmp.write_text(json.dumps(feedback, indent=2) + "\n")
    os.replace(tmp, FEEDBACK_PATH)
    print(f"Updated DB & CSVs: {counts} | Saved {FEEDBACK_PATH}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["collect"])
    args = p.parse_args()
    if args.action == "collect":
        collect()


if __name__ == "__main__":
    main()
