#!/usr/bin/env python3
"""Post-hoc statistical, correlation, and sensitivity analysis from data/experiments.db."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from data.db_manager import init_db, export_all_csvs
from pt_core.specs import MECH_INFO

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "local_artifacts" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)


def save_fig(fig, name: str):
    dst = OUT / name
    tmp = OUT / f".tmp_{name}"
    fig.savefig(tmp, dpi=170, bbox_inches="tight")
    plt.close(fig)
    os.replace(tmp, dst)


def main():
    conn = init_db()
    export_all_csvs(conn)
    df = pd.read_sql_query("SELECT * FROM evaluations", conn)
    cv = pd.read_sql_query("SELECT * FROM cv_validations", conn)
    conn.close()

    if df.empty:
        sys.exit("Database is empty. Run optimize_pt first.")

    # 1. Correlation Heatmap
    num_cols = ["foam_rho_kg_m3", "foam_t_mm", "tube_d_mm", "carrier_h_mm", "part_count",
                "mass_kg", "hard_mass_above_bumper_kg", "rmse_theta_deg",
                "J1_impact", "J2_dfa_sec", "J3_cost_eur", "weighted_score"]
    corr = df[num_cols].corr()
    fig, ax = plt.subplots(figsize=(9.5, 7.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax, annot_kws={"size": 7})
    ax.set_title("Correlation Matrix Across All NSGA-II Evaluations")
    save_fig(fig, "correlation_heatmap.png")

    # 2. Pareto & Trade-off Plots
    feas = df[df["feasible"] == 1]
    src = feas if len(feas) > 10 else df
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0))
    for mech, meta in MECH_INFO.items():
        sub = src[src["mechanism"] == mech]
        if sub.empty:
            continue
        axes[0].scatter(sub["J1_impact"], sub["J2_dfa_sec"], label=meta["label"], color=meta["color"], marker=meta["marker"], s=26, alpha=0.65)
        axes[1].scatter(sub["J2_dfa_sec"], sub["J3_cost_eur"], label=meta["label"], color=meta["color"], marker=meta["marker"], s=26, alpha=0.65)
    axes[0].set_xlabel("J1: Vehicle Impact Damage (Lower=Safer)")
    axes[0].set_ylabel("J2: DFA Assembly Time [s] (Lower=Simpler)")
    axes[0].set_title("Safety vs. Design Simplicity"); axes[0].grid(True, ls="--", alpha=0.35); axes[0].legend(fontsize=8)
    axes[1].set_xlabel("J2: DFA Assembly Time [s] (Lower=Simpler)")
    axes[1].set_ylabel("J3: Lifecycle Cost [EUR]")
    axes[1].set_title("Simplicity vs. Lifecycle Cost"); axes[1].grid(True, ls="--", alpha=0.35); axes[1].legend(fontsize=8)
    save_fig(fig, "tradeoff_simplicity_first.png")

    # 3. Sensitivity Plot: Foam Density & Thickness vs Impact Damage
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    for mech, meta in MECH_INFO.items():
        sub = src[src["mechanism"] == mech]
        axes[0].scatter(sub["foam_t_mm"], sub["J1_impact"], color=meta["color"], s=18, alpha=0.5, label=mech)
        axes[1].scatter(sub["foam_rho_kg_m3"], sub["J1_impact"], color=meta["color"], s=18, alpha=0.5, label=mech)
    axes[0].set_xlabel("Foam Thickness [mm]"); axes[0].set_ylabel("J1 Impact Index"); axes[0].set_title("Sensitivity: Foam Thickness"); axes[0].grid(True, ls="--", alpha=0.35); axes[0].legend()
    axes[1].set_xlabel("Foam Density [kg/m^3]"); axes[1].set_ylabel("J1 Impact Index"); axes[1].set_title("Sensitivity: Foam Density"); axes[1].grid(True, ls="--", alpha=0.35); axes[1].legend()
    save_fig(fig, "sensitivity_foam.png")

    # 4. LaTeX summary table snippet for selected optima
    sel = df[df["is_selected"] == 1].sort_values("weighted_score")
    tex_lines = [
        r"\begin{tabular}{|l|c|c|c|c|c|}",
        r"\hline",
        r"\textbf{Mechanism} & $J_1$ & $J_2$ [s] & $J_3$ [\euro] & \textbf{Score} & \textbf{Parts} \\ \hline",
    ]
    for _, r in sel.iterrows():
        tex_lines.append(f"{r['mechanism']} & {r['J1_impact']:.3f} & {r['J2_dfa_sec']:.1f} & {r['J3_cost_eur']:.0f} & {r['weighted_score']:.3f} & {int(r['part_count'])} \\\\ \\hline")
    tex_lines.append(r"\end{tabular}")
    tmp_tex = OUT / ".tmp_summary.tex"
    tmp_tex.write_text("\n".join(tex_lines) + "\n")
    os.replace(tmp_tex, OUT / "latex_summary_table.tex")

    print(f"Analysis complete ({len(df)} evaluations, {len(cv)} CV validations).")
    print(f"Plots & LaTeX table saved in: {OUT}")


if __name__ == "__main__":
    main()
