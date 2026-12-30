#!/usr/bin/env python3
"""Atomic SQLite database manager + CSV exporter for all optimization evaluations and CV runs."""

import csv
import datetime
import os
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "experiments.db"
EXPORT_DIR = ROOT / "data" / "exports"


def get_git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "uncommitted"


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                iteration INTEGER,
                scenario TEXT,
                mechanism TEXT,
                timestamp TEXT,
                git_commit TEXT,
                notes TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS evaluations (
                eval_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT,
                iteration INTEGER,
                generation INTEGER,
                mechanism TEXT,
                foam_rho_kg_m3 REAL,
                foam_t_mm REAL,
                tube_d_mm REAL,
                joint_type TEXT,
                carrier_h_mm REAL,
                linkage_stages INTEGER,
                part_count INTEGER,
                unique_parts INTEGER,
                mass_kg REAL,
                hard_mass_above_bumper_kg REAL,
                rmse_theta_deg REAL,
                tip_deflection_mm REAL,
                magnet_margin REAL,
                foam_durability_margin REAL,
                J1_impact REAL,
                J2_dfa_sec REAL,
                J3_cost_eur REAL,
                J1_norm REAL,
                J2_norm REAL,
                J3_norm REAL,
                weighted_score REAL,
                cv_penalty REAL,
                constraint_violation REAL,
                feasible INTEGER,
                pareto_rank INTEGER,
                is_selected INTEGER
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cv_validations (
                val_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT,
                iteration INTEGER,
                mechanism TEXT,
                scenario TEXT,
                model TEXT,
                imgsz INTEGER,
                detection_rate_pct REAL,
                mean_confidence REAL,
                depth_mae_m REAL,
                depth_rmse_m REAL,
                pose_knee_rmse_deg REAL,
                aeb_trigger_time_s REAL,
                final_clearance_m REAL,
                carrier_bbox_leakage_px REAL,
                recorded_at TEXT
            )
        """)
    return conn


def log_run(conn: sqlite3.Connection, run_id: str, iteration: int, scenario: str, mechanism: str, notes: str = ""):
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (run_id, iteration, scenario, mechanism, datetime.datetime.now(datetime.timezone.utc).isoformat(), get_git_commit(), notes),
        )


def log_evaluations_bulk(conn: sqlite3.Connection, rows: list[dict]):
    if not rows:
        return
    cols = list(rows[0].keys())
    placeholders = ", ".join(["?"] * len(cols))
    sql = f"INSERT INTO evaluations ({', '.join(cols)}) VALUES ({placeholders})"
    with conn:
        conn.executemany(sql, [[r[c] for c in cols] for r in rows])


def log_cv_validation(conn: sqlite3.Connection, rec: dict):
    rec = dict(rec)
    rec.setdefault("recorded_at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    cols = list(rec.keys())
    placeholders = ", ".join(["?"] * len(cols))
    with conn:
        conn.execute(
            "DELETE FROM cv_validations WHERE run_id = ?",
            (rec["run_id"],),
        )
        conn.execute(
            f"INSERT INTO cv_validations ({', '.join(cols)}) VALUES ({placeholders})",
            [rec[c] for c in cols],
        )


def _atomic_dump_query(conn: sqlite3.Connection, query: str, dst: Path):
    cur = conn.execute(query)
    headers = [d[0] for d in cur.description]
    rows = cur.fetchall()
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".tmp_{dst.name}")
    with tmp.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    os.replace(tmp, dst)
    return len(rows)


def export_all_csvs(conn: sqlite3.Connection, export_dir: Path = EXPORT_DIR) -> dict:
    n_eval = _atomic_dump_query(conn, "SELECT * FROM evaluations", export_dir / "evaluations.csv")
    n_par = _atomic_dump_query(conn, "SELECT * FROM evaluations WHERE pareto_rank = 0 AND feasible = 1", export_dir / "pareto_front.csv")
    n_cv = _atomic_dump_query(conn, "SELECT * FROM cv_validations", export_dir / "cv_summary.csv")
    return {"evaluations": n_eval, "pareto_front": n_par, "cv_summary": n_cv}
