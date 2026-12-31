#!/usr/bin/env python3
"""Run Phase 1 Iranian market cost model, export CSVs + JSON, and generate fig25."""

import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pt_core.iran_cost_model import LABOR_HOURLY_TOMAN, LABOR_MONTHLY_TOMAN, compute_iran_lifecycle

FIGS = ROOT / "docs" / "figures"
AI_TABS = ROOT / "data" / "ai_export" / "tables"
FIGS.mkdir(parents=True, exist_ok=True)
AI_TABS.mkdir(parents=True, exist_ok=True)

MECHS = ["mechA_hip", "mechB", "mechA", "mechC"]
COLORS = {"mechA_hip": "#2ca02c", "mechB": "#008080", "mechA": "#1f4e79", "mechC": "#c00000"}


def main():
    summaries = []
    for m in MECHS:
        res = compute_iran_lifecycle(m, n_hits=25)
        pd.DataFrame(res["items"]).to_csv(AI_TABS / f"iran_bom_{m}.csv", index=False)
        summaries.append({k: v for k, v in res.items() if k != "items"})

    sdf = pd.DataFrame(summaries)
    sdf.to_csv(AI_TABS / "fig25_iran_lifecycle_25hits.csv", index=False)

    # Update AI_MASTER_DATA_BUNDLE.json
    master_p = ROOT / "data" / "ai_export" / "AI_MASTER_DATA_BUNDLE.json"
    master = json.loads(master_p.read_text(encoding="utf-8")) if master_p.exists() else {}
    master["iran_cost_model_1405"] = {
        "labor_monthly_toman": LABOR_MONTHLY_TOMAN,
        "labor_hourly_toman": round(LABOR_HOURLY_TOMAN),
        "summary_25_hits_mtoman": summaries,
    }
    master_p.write_text(json.dumps(master, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Plot fig25 (3 panels)
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.7))
    x = np.arange(len(MECHS))

    # Panel 1: Initial Build Cost (Mechanical vs Electrical)
    b1 = axes[0].bar(x, sdf["init_mech_mtoman"], width=0.52, color="#1f4e79", label="Mechanical & Transmission")
    b2 = axes[0].bar(x, sdf["init_elec_mtoman"], width=0.52, bottom=sdf["init_mech_mtoman"], color="#d95f02", label="Electrical & Actuators")
    for i, tot in enumerate(sdf["init_total_mtoman"]):
        axes[0].text(i, tot + 1.8, f"{tot:.1f} M", ha="center", fontweight="bold", fontsize=8.5)
    axes[0].set_xticks(x); axes[0].set_xticklabels(MECHS); axes[0].set_ylim(0, sdf["init_total_mtoman"].max() * 1.2)
    axes[0].set_ylabel("Cost [Million Toman]"); axes[0].set_title("Initial Build Cost (Iran Market 1405)")
    axes[0].legend(fontsize=8); axes[0].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 2: 25-Hit Repair Cost Split (Spare Parts vs Iranian Labor @ 25M/mo)
    axes[1].bar(x, sdf["repair_spare_25hits_mtoman"], width=0.52, color="#c00000", alpha=0.85, label="Spare Parts (60 km/h hits)")
    axes[1].bar(x, sdf["repair_labor_25hits_mtoman"], width=0.52, bottom=sdf["repair_spare_25hits_mtoman"], color="#2ca02c", label="Tech Labor (25M/mo)")
    for i, r in sdf.iterrows():
        tot_rep = r["repair_spare_25hits_mtoman"] + r["repair_labor_25hits_mtoman"]
        axes[1].text(i, tot_rep + 3.5, f"{tot_rep:.1f} M\n(Labor {r['labor_share_of_repair_pct']:.1f}%)", ha="center", fontsize=7.8, fontweight="bold")
    axes[1].set_xticks(x); axes[1].set_xticklabels(MECHS); axes[1].set_ylim(0, (sdf["repair_spare_25hits_mtoman"] + sdf["repair_labor_25hits_mtoman"]).max() * 1.25)
    axes[1].set_ylabel("25-Hit Repair Cost [Million Toman]"); axes[1].set_title("25-Hit Repair: Parts Dominate Over Labor")
    axes[1].legend(fontsize=8); axes[1].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 3: Cumulative Lifecycle Cost over 0..50 Hits
    hits = np.arange(0, 51, 5)
    for _, r in sdf.iterrows():
        m = r["mechanism"]
        cum = r["init_total_mtoman"] + hits * (r["spare_per_hit_mtoman"] + r["labor_per_hit_mtoman"])
        axes[2].plot(hits, cum, lw=2.2, marker="o", ms=4, color=COLORS[m], label=f"{m} (50h: {cum[-1]:.0f}M)")
    axes[2].axvline(25, color="gray", ls="--", lw=1.1, label="25-Hit Campaign")
    axes[2].set_xlabel("Number of 60 km/h Impacts"); axes[2].set_ylabel("Cumulative Cost [Million Toman]")
    axes[2].set_title("Cumulative Lifecycle Cost (Iran Market)"); axes[2].legend(fontsize=7.6); axes[2].grid(True, ls="--", alpha=0.35)

    plt.tight_layout()
    out_png = FIGS / "fig25_iran_cost_and_repair_model.png"
    fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    print("\n=== Phase 1: Iran Market Cost & 25-Hit Repair Summary (Million Toman | Labor = 25M/month) ===")
    cols = ["mechanism", "init_mech_mtoman", "init_elec_mtoman", "init_total_mtoman",
            "repair_spare_25hits_mtoman", "repair_labor_25hits_mtoman", "labor_share_of_repair_pct", "lifecycle_25hits_mtoman"]
    print(sdf[cols].to_string(index=False))
    print(f"\nSaved figure: {out_png}")


if __name__ == "__main__":
    main()
