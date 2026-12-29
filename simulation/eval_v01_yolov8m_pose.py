"""
Google Colab validation pipeline (v01) for ISO 19206-2 Pedestrian Target.
Reads rendered Blender video + optional ground_truth.csv from Google Drive
(/content/drive/MyDrive/ISO_19206_PT), runs YOLOv8m-Pose with a live progress bar,
computes pinhole monocular distance, TTC, simulated AEB, and saves plots + CSV to Drive.
"""

import json
import cv2
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from tqdm.auto import tqdm
from ultralytics import YOLO

DRIVE_DIR = Path("/content/drive/MyDrive/ISO_19206_PT")
FOCAL_LENGTH_MM = 35.0
SENSOR_WIDTH_MM = 36.0
H_REAL = 1.80
V_CAR_INIT = 10.0
D_INIT = 30.0
A_BRAKE = -6.0
TTC_THRESH = 1.5
CONF_THRESH = 0.20


def knee_flexion_deg(hip, knee, ankle):
    v1 = hip - knee
    v2 = ankle - knee
    denom = np.linalg.norm(v1) * np.linalg.norm(v2)
    if denom < 1e-6:
        return np.nan
    cos_a = np.clip(np.dot(v1, v2) / denom, -1.0, 1.0)
    return 180.0 - np.degrees(np.arccos(cos_a))


def run_evaluation(drive_dir: Path = DRIVE_DIR):
    mp4_files = sorted(drive_dir.glob("*.mp4"))
    assert len(mp4_files) > 0, f"No MP4 video found in {drive_dir}"
    video_path = mp4_files[-1]
    gt_path = drive_dir / "ground_truth.csv"
    out_dir = drive_dir / f"results_{video_path.stem}"
    out_dir.mkdir(parents=True, exist_ok=True)

    model = YOLO("yolov8m-pose.pt")
    gt_df = pd.read_csv(gt_path) if gt_path.exists() else None

    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    f_px = (FOCAL_LENGTH_MM * width) / SENSOR_WIDTH_MM

    out_video_path = out_dir / f"{video_path.stem}_annotated.mp4"
    writer = cv2.VideoWriter(
        str(out_video_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )

    records = []
    for idx in tqdm(range(total_frames), desc="YOLOv8m-Pose Evaluation", unit="frame"):
        ret, frame = cap.read()
        if not ret:
            break

        if gt_df is not None and idx < len(gt_df):
            t = float(gt_df.loc[idx, "time_s"])
            d_gt = float(gt_df.loc[idx, "depth_m"])
        else:
            t = idx / fps
            d_gt = max(0.0, D_INIT - V_CAR_INIT * t)

        res = model.predict(frame, conf=CONF_THRESH, verbose=False)[0]
        annotated = res.plot()
        conf, d_est, h_px, knee_l, knee_r = [np.nan] * 5

        if res.boxes is not None and len(res.boxes) > 0:
            confs = res.boxes.conf.cpu().numpy()
            best_i = int(np.argmax(confs))
            conf = float(confs[best_i])
            x1, y1, x2, y2 = res.boxes.xyxy[best_i].cpu().numpy()
            h_px = float(y2 - y1)
            if h_px > 5:
                d_est = (f_px * H_REAL) / h_px

            if res.keypoints is not None and len(res.keypoints.xy) > best_i:
                kpts = res.keypoints.xy[best_i].cpu().numpy()
                kconfs = (
                    res.keypoints.conf[best_i].cpu().numpy()
                    if res.keypoints.conf is not None
                    else np.ones(17)
                )
                if min(kconfs[11], kconfs[13], kconfs[15]) > 0.25:
                    knee_l = knee_flexion_deg(kpts[11], kpts[13], kpts[15])
                if min(kconfs[12], kconfs[14], kconfs[16]) > 0.25:
                    knee_r = knee_flexion_deg(kpts[12], kpts[14], kpts[16])

        label = (
            f"t={t:.2f}s | GT={d_gt:.1f}m | Est={d_est:.1f}m | Conf={conf:.2f}"
            if not np.isnan(d_est)
            else f"t={t:.2f}s | GT={d_gt:.1f}m | NO DET"
        )
        cv2.putText(annotated, label, (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
        writer.write(annotated)
        records.append({
            "frame": idx + 1, "t": t, "d_gt": d_gt, "h_px": h_px,
            "d_est": d_est, "depth_err_m": (d_est - d_gt) if not np.isnan(d_est) else np.nan,
            "conf": conf, "knee_L_deg": knee_l, "knee_R_deg": knee_r,
        })

    cap.release()
    writer.release()

    df = pd.DataFrame(records)
    valid_d = df.dropna(subset=["d_est"])
    det_rate = 100.0 * len(valid_d) / max(1, len(df))
    depth_mae = float(np.abs(valid_d["depth_err_m"]).mean()) if len(valid_d) else np.nan
    depth_rmse = float(np.sqrt((valid_d["depth_err_m"] ** 2).mean())) if len(valid_d) else np.nan

    t_trigger, final_clearance = None, np.nan
    if len(valid_d) >= 5:
        df["d_smooth"] = df["d_est"].interpolate(limit_direction="both").rolling(5, min_periods=1, center=True).mean()
        df["v_rel"] = -np.gradient(df["d_smooth"], df["t"])
        df["ttc"] = np.where(df["v_rel"] > 0.5, df["d_smooth"] / df["v_rel"], np.nan)
        trig = df[(df["ttc"] > 0) & (df["ttc"] <= TTC_THRESH) & (df["v_rel"] > 1.0) & (df["d_smooth"] < 25)]
        if len(trig) > 0:
            t_trigger = float(trig.iloc[0]["t"])
            d_trig_gt = float(trig.iloc[0]["d_gt"])
            d_aeb = []
            for t_v, d_v in zip(df["t"], df["d_gt"]):
                if t_v < t_trigger:
                    d_aeb.append(d_v)
                else:
                    dt = min(t_v - t_trigger, V_CAR_INIT / abs(A_BRAKE))
                    d_aeb.append(max(0.0, d_trig_gt - (V_CAR_INIT * dt + 0.5 * A_BRAKE * dt**2)))
            df["d_aeb"] = d_aeb
            final_clearance = float(d_aeb[-1])
        else:
            df["d_aeb"] = np.nan
    else:
        df["d_smooth"], df["ttc"], df["d_aeb"] = np.nan, np.nan, np.nan

    df.to_csv(out_dir / "colab_results.csv", index=False)
    summary = {
        "video": video_path.name,
        "model": "yolov8m-pose.pt",
        "detection_rate_pct": round(det_rate, 2),
        "mean_confidence": round(float(valid_d["conf"].mean()), 3) if len(valid_d) else None,
        "depth_mae_m": round(depth_mae, 3) if not np.isnan(depth_mae) else None,
        "depth_rmse_m": round(depth_rmse, 3) if not np.isnan(depth_rmse) else None,
        "aeb_trigger_time_s": round(t_trigger, 3) if t_trigger is not None else None,
        "final_clearance_m": round(final_clearance, 3) if not np.isnan(final_clearance) else None,
    }
    (out_dir / "metrics_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run_evaluation()
