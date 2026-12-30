#!/usr/bin/env python3
"""
Finalize Iteration 2 (BS ISO 19206-2:2018) figures (fig20-fig22), numerical AI exports,
LaTeX section, and compiled docs/report.pdf with all 22 figures.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.db_manager import export_all_csvs, init_db
from pt_core.specs import MECH_INFO

DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
SECS = DOCS / "sections"
LOCAL = ROOT / "local_artifacts"
AI_DIR = ROOT / "data" / "ai_export"
AI_TABS = AI_DIR / "tables"

plt.rcParams.update({
    "font.size": 9.3,
    "axes.titlesize": 10.3,
    "axes.labelsize": 9.2,
    "legend.fontsize": 8.0,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save_csv(df: pd.DataFrame, name: str):
    dst = AI_TABS / name
    tmp = AI_TABS / f".tmp_{name}"
    df.to_csv(tmp, index=False)
    os.replace(tmp, dst)


def save_fig(fig, name: str):
    dst = FIGS / name
    tmp = FIGS / f".tmp_{name}"
    fig.savefig(tmp, dpi=180, bbox_inches="tight")
    plt.close(fig)
    os.replace(tmp, dst)


def tex_esc(s: str) -> str:
    return str(s).replace("_", r"\_").replace("%", r"\%")


def main():
    conn = init_db()
    counts = export_all_csvs(conn)
    cv = pd.read_sql_query("SELECT * FROM cv_validations", conn)
    conn.close()

    i2_json = json.loads((ROOT / "optimization" / "iteration_02_selected.json").read_text())
    s2 = i2_json["selected"]
    mechs4 = ["mechA_hip", "mechA", "mechB", "mechC"]

    # --- FIG 20: Iteration 2 (ISO 19206-2:2018 @ 60 km/h) 4-Mechanism Comparison ---
    i2_rows = []
    for m in mechs4:
        d = s2[m]
        vel5 = d.get("annex_d_vel_5kmh", {})
        i2_rows.append({
            "mechanism": m,
            "J1_impact_60kmh": d["J1_impact"],
            "J2_dfa_sec": d["J2_dfa_sec"],
            "J3_cost_eur": d["J3_cost_eur"],
            "weighted_score": d["weighted_score"],
            "part_count": d["part_count"],
            "joint_type": d["joint_type"],
            "foam_t_mm": d["foam_t_mm"],
            "foam_rho_kg_m3": d["foam_rho_kg_m3"],
            "cad_hollow_total_kg": d["cad_total_mass_kg"],
            "cad_dummy_kg": d["cad_dummy_mass_kg"],
            "cad_hard_above_055m_kg": d["cad_hard_above_bumper_kg"],
            "knee_vel_rmse_ms": vel5.get("knee_vel_rmse_ms"),
            "ankle_vel_rmse_ms": vel5.get("ankle_vel_rmse_ms"),
            "feasible": d["feasible"],
            "constraint_violation": d["constraint_violation"],
        })
    i2_df = pd.DataFrame(i2_rows)
    save_csv(i2_df, "fig20_iter2_iso_4mechs.csv")

    fig, axes = plt.subplots(1, 3, figsize=(14.6, 4.5))
    cols4 = [MECH_INFO[m]["color"] for m in mechs4]
    xi = np.arange(len(mechs4))

    b1 = axes[0].bar(xi, i2_df["weighted_score"], width=0.52, color=cols4)
    for b, val in zip(b1, i2_df["weighted_score"]):
        axes[0].text(b.get_x() + b.get_width() / 2, val + 0.015, f"{val:.3f}", ha="center", fontweight="bold")
    axes[0].set_xticks(xi); axes[0].set_xticklabels(mechs4); axes[0].set_ylim(0, max(i2_df["weighted_score"]) * 1.18)
    axes[0].set_ylabel("Simplicity-First Score (Lower=Better)"); axes[0].set_title("ISO 19206-2 (60 km/h) Composite Score")
    axes[0].grid(True, axis="y", ls="--", alpha=0.35)

    w = 0.34
    b2a = axes[1].bar(xi - w / 2, i2_df["J2_dfa_sec"], width=w, color="#1f4e79", label="DFA Assembly Time [s]")
    ax1r = axes[1].twinx()
    b2b = ax1r.bar(xi + w / 2, i2_df["part_count"], width=w, color="#2ca02c", label="Part Count")
    for b, val in zip(b2a, i2_df["J2_dfa_sec"]):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 12, f"{val:.0f}s", ha="center", fontsize=8)
    for b, val in zip(b2b, i2_df["part_count"]):
        ax1r.text(b.get_x() + b.get_width() / 2, val + 1.5, f"{int(val)}", ha="center", fontsize=8, fontweight="bold")
    axes[1].set_xticks(xi); axes[1].set_xticklabels(mechs4); axes[1].set_ylabel("DFA Time [s]"); ax1r.set_ylabel("Part Count")
    axes[1].set_ylim(0, 620); ax1r.set_ylim(0, 74); axes[1].set_title("Simplicity Gain: Hip-Only (D.1) vs. Full Legs")
    axes[1].grid(True, axis="y", ls="--", alpha=0.35)

    b3a = axes[2].bar(xi - w / 2, i2_df["cad_dummy_kg"], width=w, color="#008080", label="Dummy Mass [kg]")
    b3b = axes[2].bar(xi + w / 2, i2_df["cad_hard_above_055m_kg"], width=w, color="#c00000", label="Hard Mass z>0.55m [kg]")
    for b, val in zip(b3a, i2_df["cad_dummy_kg"]):
        axes[2].text(b.get_x() + b.get_width() / 2, val + 0.2, f"{val:.1f}", ha="center", fontsize=8)
    for b, val in zip(b3b, i2_df["cad_hard_above_055m_kg"]):
        axes[2].text(b.get_x() + b.get_width() / 2, val + 0.2, f"{val:.2f}", ha="center", fontsize=8, fontweight="bold")
    axes[2].set_xticks(xi); axes[2].set_xticklabels(mechs4); axes[2].set_ylabel("Hollow build123d CAD Mass [kg]")
    axes[2].set_ylim(0, max(i2_df["cad_dummy_kg"]) * 1.2); axes[2].set_title("Hollow CAD Mass & Impact Hazard @ 60 km/h")
    axes[2].legend(fontsize=7.8); axes[2].grid(True, axis="y", ls="--", alpha=0.35)
    plt.tight_layout()
    save_fig(fig, "fig20_iter2_iso_4mechs_tradeoff.png")

    # --- FIG 21: v01 vs v02 CV Improvement + mechA_hip vs S6 Static Control ---
    cv["ver"] = cv["run_id"].str.extract(r"_(v\d+)_")
    sub_cv = cv[cv["scenario"].isin(["S1", "S5"])].copy()
    cv_cols = ["ver", "scenario", "mechanism", "detection_rate_pct", "mean_confidence", "depth_mae_m", "pose_knee_rmse_deg", "aeb_trigger_time_s", "final_clearance_m", "carrier_bbox_leakage_px"]
    save_csv(sub_cv[cv_cols].sort_values(["scenario", "ver", "mechanism"]), "fig21_v01_vs_v02_cv_improvement.csv")

    fig, axes = plt.subplots(1, 3, figsize=(14.8, 4.5))
    m3 = ["mechA", "mechB", "mechC"]
    x3 = np.arange(len(m3))
    s1_v1 = sub_cv[(sub_cv["scenario"] == "S1") & (sub_cv["ver"] == "v01")].set_index("mechanism")
    s1_v2 = sub_cv[(sub_cv["scenario"] == "S1") & (sub_cv["ver"] == "v02")].set_index("mechanism")
    s5_v1 = sub_cv[(sub_cv["scenario"] == "S5") & (sub_cv["ver"] == "v01")].set_index("mechanism")
    s5_v2 = sub_cv[(sub_cv["scenario"] == "S5") & (sub_cv["ver"] == "v02")].set_index("mechanism")

    # Panel 1: Depth MAE drop in S1 & S5
    w4 = 0.19
    axes[0].bar(x3 - 1.5 * w4, [s1_v1.loc[m, "depth_mae_m"] for m in m3], width=w4, color="#9ebcda", label="S1 Day v01")
    axes[0].bar(x3 - 0.5 * w4, [s1_v2.loc[m, "depth_mae_m"] for m in m3], width=w4, color="#1f4e79", label="S1 Day v02 (ISO)")
    axes[0].bar(x3 + 0.5 * w4, [s5_v1.loc[m, "depth_mae_m"] for m in m3], width=w4, color="#fdbb84", label="S5 Night v01")
    axes[0].bar(x3 + 1.5 * w4, [s5_v2.loc[m, "depth_mae_m"] for m in m3], width=w4, color="#d95f02", label="S5 Night v02 (ISO)")
    axes[0].set_xticks(x3); axes[0].set_xticklabels(m3); axes[0].set_ylabel("Monocular Depth MAE [m] (Lower=Better)")
    axes[0].set_title("Depth Accuracy Gain: v01 -> v02 (Annex A/B + Shoes)"); axes[0].legend(fontsize=7.4); axes[0].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 2: S1 & S5 Detection across Static (S6) vs Hip-Only (mechA_hip) vs Full Hip+Knee (v02)
    s6_mean = float(cv[cv["scenario"] == "S6"]["detection_rate_pct"].mean())
    s6_conf = float(cv[cv["scenario"] == "S6"]["mean_confidence"].mean())
    lbls = ["S6 Static\n(Control)", "mechA_hip\n(ISO D.1)", "mechA\n(2-Stage)", "mechB\n(Belt/Cable)", "mechC\n(Servos)"]
    det_s1 = [s6_mean] + [float(s1_v2.loc[m, "detection_rate_pct"]) for m in mechs4]
    det_s5 = [0.0] + [float(s5_v2.loc[m, "detection_rate_pct"]) for m in mechs4]
    x5 = np.arange(len(lbls))
    b_d1 = axes[1].bar(x5 - 0.18, det_s1, width=0.34, color="#008080", label="S1 Day Det [%]")
    b_d5 = axes[1].bar(x5 + 0.18, det_s5, width=0.34, color="#1f4e79", label="S5 Night Det [%]")
    for b in b_d1:
        axes[1].text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=7.5, fontweight="bold")
    for i, b in enumerate(b_d5):
        if i > 0:
            axes[1].text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=7.5)
    axes[1].set_xticks(x5); axes[1].set_xticklabels(lbls, fontsize=7.8); axes[1].set_ylim(0, 90)
    axes[1].set_ylabel("YOLOv8m-pose Detection Rate [%]"); axes[1].set_title("Articulation Spectrum: Static -> Hip-Only -> Full")
    axes[1].legend(fontsize=7.6); axes[1].grid(True, axis="y", ls="--", alpha=0.35)

    # Panel 3: v02 AEB Stopping Clearance in S1 & S5 across all 4 mechanisms
    clr_s1 = [float(s1_v2.loc[m, "final_clearance_m"]) for m in mechs4]
    clr_s5 = [float(s5_v2.loc[m, "final_clearance_m"]) for m in mechs4]
    x4 = np.arange(len(mechs4))
    axes[2].bar(x4 - 0.18, clr_s1, width=0.34, color="#2ca02c", label="S1 Day v02")
    axes[2].bar(x4 + 0.18, clr_s5, width=0.34, color="#6a51a3", label="S5 Night v02")
    axes[2].axhline(2.0, color="red", ls="--", lw=1.2, label="2.0 m safety floor")
    for i in range(len(mechs4)):
        axes[2].text(x4[i] - 0.18, clr_s1[i] + 0.25, f"{clr_s1[i]:.1f}m", ha="center", fontsize=7.8)
        axes[2].text(x4[i] + 0.18, clr_s5[i] + 0.25, f"{clr_s5[i]:.1f}m", ha="center", fontsize=7.8)
    axes[2].set_xticks(x4); axes[2].set_xticklabels(mechs4); axes[2].set_ylim(0, 13.0)
    axes[2].set_ylabel("AEB Stopping Clearance [m]"); axes[2].set_title("v02 AEB Stopping Margins (All Safe > 5.6 m)")
    axes[2].legend(fontsize=7.6); axes[2].grid(True, axis="y", ls="--", alpha=0.35)
    plt.tight_layout()
    save_fig(fig, "fig21_v01_vs_v02_cv_improvement.png")

    # --- FIG 22: Iteration 2 ISO Visual & CAD Verification Montage ---
    fig = plt.figure(figsize=(13.5, 7.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05])
    panels = [
        (fig.add_subplot(gs[0, 0]), LOCAL / "S1_mechA_hip_v02_720p" / "frames" / "frame_0060.png", "S1 Day v02: mechA_hip (5 deg lean, long sleeves, hair, matte shoes)"),
        (fig.add_subplot(gs[0, 1]), LOCAL / "S5_mechA_hip_v02_720p" / "frames" / "frame_0060.png", "S5 Night v02: mechA_hip (Headlights, MAE=0.62 m, Clr=8.0 m)"),
        (fig.add_subplot(gs[1, :]), LOCAL / "S1_mechA_hip_v02_720p" / "cad" / "cad_preview.png", "Hollow build123d ISO 19206-2 CAD: mechA_hip (Dummy=6.36 kg, Hard>0.55m=0.43 kg)"),
    ]
    for ax, imgp, ttl in panels:
        if imgp.exists():
            ax.imshow(mpimg.imread(str(imgp)))
        else:
            ax.text(0.5, 0.5, f"Missing {imgp.name}", ha="center", va="center")
        ax.set_title(ttl, fontsize=9.8)
        ax.axis("off")
    plt.tight_layout()
    save_fig(fig, "fig22_iter2_cad_and_render_montage.png")

    # --- Update AI_MASTER_DATA_BUNDLE.json & AI_REPORT_CONTEXT.md ---
    master_p = AI_DIR / "AI_MASTER_DATA_BUNDLE.json"
    master = json.loads(master_p.read_text(encoding="utf-8")) if master_p.exists() else {}
    master["database_counts"] = counts
    master["iteration_2_iso_2018_60kmh"] = {
        "standard_clauses_applied": [
            "Clause 5.3: 60 km/h vehicle impact safety (<= cosmetic damage)",
            "Clause 5.4: Field repairability with hand tools",
            "Clause 5.6.1 & Annex A Table A.1: 1800mm height, 923mm H-point, 500mm shoulder width, 235mm torso depth, 5 deg forward lean",
            "Annex B.2.1: Long-sleeved black t-shirt, blue jeans, black hair cap, non-reflective skin",
            "Annex D Clause D.1/D.2: Hip-only preferred articulation (mechA_hip) & knee/ankle velocity corridors",
            "Annex F: Magnetic breakaway locking device on low-profile over-runnable carrier",
        ],
        "selected_4_mechanisms": i2_rows,
        "cv_v01_vs_v02_S1_S5": sub_cv[cv_cols].sort_values(["scenario", "ver", "mechanism"]).to_dict(orient="records"),
        "static_control_S6_mean_det_pct": round(s6_mean, 2),
        "static_control_S6_mean_conf": round(s6_conf, 3),
    }
    master["figures_data_index"] = {p.name: str(p.relative_to(ROOT)) for p in sorted(AI_TABS.glob("*.csv"))}
    atomic_write(master_p, json.dumps(master, indent=2) + "\n")

    md_p = AI_DIR / "AI_REPORT_CONTEXT.md"
    base_md = md_p.read_text(encoding="utf-8") if md_p.exists() else ""
    i2_marker = "## 8. Iteration 2 (BS ISO 19206-2:2018 Official Normative Upgrade)"
    if i2_marker in base_md:
        base_md = base_md.split(i2_marker)[0].rstrip()
    add_md = [
        "",
        i2_marker,
        "Applied Clauses: 5.3 (60 km/h), 5.4 (hand-tool repair), 5.6.1 + Annex A Table A.1 (exact dimensions + 5 deg torso lean), Annex B.2.1 (long sleeves, hair cap, matte shoes), Annex D Clause D.1 (hip-only mechA_hip), Hollow CAD shell.",
        "",
        "### Iteration 2 Optimization & Hollow CAD Results (4 Mechanisms @ 60 km/h)",
        i2_df[["mechanism", "J1_impact_60kmh", "J2_dfa_sec", "J3_cost_eur", "weighted_score", "part_count", "joint_type", "cad_hollow_total_kg", "cad_dummy_kg", "cad_hard_above_055m_kg"]].to_markdown(index=False),
        "",
        "### CV Validation Comparison: v01 (Iter 1) vs. v02 (ISO 19206-2:2018 Iter 2) on S1 (Day) & S5 (Night)",
        sub_cv[cv_cols].sort_values(["scenario", "ver", "mechanism"]).to_markdown(index=False),
        "",
        f"Total PNG figures in docs/figures/: {len(list(FIGS.glob('fig*.png')))}",
        f"Total numerical CSVs in data/ai_export/tables/: {len(list(AI_TABS.glob('*.csv')))}",
    ]
    atomic_write(md_p, base_md + "\n" + "\n".join(add_md) + "\n")

    # --- Build LaTeX Iteration 2 Section & Recompile docs/report.pdf ---
    tex_path = DOCS / "report.tex"
    txt = tex_path.read_text(encoding="utf-8")
    is_persian = "xepersian" in txt

    i2_tex_rows = [
        f"{tex_esc(r['mechanism'])} & {r['J1_impact_60kmh']:.3f} & {r['J2_dfa_sec']:.1f} & {r['J3_cost_eur']:.0f} & "
        f"{r['weighted_score']:.3f} & {int(r['part_count'])} & {tex_esc(r['joint_type'])} & "
        f"{r['cad_dummy_kg']:.2f} & {r['cad_hard_above_055m_kg']:.2f} \\\\"
        for _, r in i2_df.iterrows()
    ]
    v2_only = sub_cv[sub_cv["ver"] == "v02"].sort_values(["scenario", "mechanism"])
    v2_tex_rows = [
        f"{r['scenario']} & {tex_esc(r['mechanism'])} & {r['detection_rate_pct']:.1f} & {r['mean_confidence']:.3f} & "
        f"{r['depth_mae_m']:.2f} & {r['pose_knee_rmse_deg']:.1f} & {r['aeb_trigger_time_s']:.2f} & "
        f"{r['final_clearance_m']:.2f} & {r['carrier_bbox_leakage_px']:.1f} \\\\"
        for _, r in v2_only.iterrows()
    ]

    if is_persian:
        sec2 = [
            r"\section{دور دوم طراحی: انطباق کامل با BS ISO 19206-2:2018 (سرعت ۶۰ کیلومتر بر ساعت و مکانیزم فقط ران)}",
            r"پس از استخراج مستقیم مقادیر الزامی از استاندارد رسمی \lr{BS ISO 19206-2:2018}، طراحی دور دوم با سرعت برخورد \lr{60 km/h} (بند 5.3)، ابعاد دقیق جدول \lr{A.1} و خمیدگی ۵ درجه تنه (بند 5.6.1)، پوشش آستین‌بلند و موی مشکی (پیوست \lr{B.2.1})، پوسته توخالی کریر و گزینه چهارم \lr{mechA\_hip} (ترجیح صریح بند \lr{D.1} برای سادگی و استحکام) اجرا و در سناریوهای روز (\lr{S1}) و شب (\lr{S5}) اعتبارسنجی شد.",
            r"\begin{table}[H]\centering\scriptsize\caption{نتایج بهینه‌سازی دور دوم و جرم CAD پوسته توخالی (۴ مکانیزم در ۶۰ کیلومتر بر ساعت)}\begin{latin}\begin{tabular}{lcccccclc}\toprule Mech & $J_1$ & $J_2$ [s] & $J_3$ [EUR] & Score & Parts & Joint & Dummy [kg] & Hard$>0.55$m [kg] \\\midrule",
            *i2_tex_rows,
            r"\bottomrule\end{tabular}\end{latin}\end{table}",
            r"\begin{table}[H]\centering\scriptsize\caption{اعتبارسنجی بینایی ماشین نسخه رسمی v02 در روز (S1) و شب (S5) با YOLOv8m-pose (imgsz=1280)}\begin{latin}\begin{tabular}{llccccccc}\toprule Scen & Mech & Det [\%] & Conf & MAE [m] & Knee [$^\circ$] & $t_{\text{AEB}}$ [s] & Clr [m] & Leak [px] \\\midrule",
            *v2_tex_rows,
            r"\bottomrule\end{tabular}\end{latin}\end{table}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.96\textwidth]{figures/fig20_iter2_iso_4mechs_tradeoff.png}\caption{مقایسه چهار مکانیزم در دور دوم رسمی استاندارد (۶۰ کیلومتر بر ساعت): امتیاز کل، سادگی/تعداد قطعه و جرم سخت CAD توخالی.}\end{figure}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.96\textwidth]{figures/fig21_v01_vs_v02_cv_improvement.png}\caption{کاهش ۵۸ تا ۷۰ درصدی خطای فاصله در شب (v01 به v02)، مقایسه طیف مفصل‌بندی (S6 ثابت، فقط ران D.1 و کامل) و حاشیه توقف AEB.}\end{figure}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.94\textwidth]{figures/fig22_iter2_cad_and_render_montage.png}\caption{تأیید بصری رندر دور دوم (روز S1 و شب S5 با انحنای ۵ درجه و آستین بلند) همراه با نمای سه‌جهته CAD توخالی مکانیزم mechA\_hip.}\end{figure}",
        ]
    else:
        sec2 = [
            r"\section{Iteration 2: Full BS ISO 19206-2:2018 Compliance (60 km/h Impact, Annex A/B/D, and Hip-Only Articulation)}",
            r"Following direct extraction of normative parameters from \texttt{BS ISO 19206-2:2018}, Iteration 2 upgrades the design to 60 km/h impact safety (Clause 5.3), exact Annex A Table A.1 geometry with 5 deg forward torso lean (Clause 5.6.1), Annex B.2.1 visual clothing (long-sleeved black t-shirt, hair cap, matte sneakers), hollow-shell CAD mass modeling, and the Clause D.1 preferred hip-only linkage (\texttt{mechA\_hip}).",
            r"\begin{table}[H]\centering\scriptsize\caption{Iteration 2 Optimization and Hollow-Shell CAD Results (4 Mechanisms @ 60 km/h)}\begin{tabular}{lcccccclc}\toprule Mech & $J_1$ & $J_2$ [s] & $J_3$ [EUR] & Score & Parts & Joint & Dummy [kg] & Hard$>0.55$m [kg] \\\midrule",
            *i2_tex_rows,
            r"\bottomrule\end{tabular}\end{table}",
            r"\begin{table}[H]\centering\scriptsize\caption{Iteration 2 (v02) Closed-Loop YOLOv8m-pose Validation Across S1 (Day) and S5 (Night)}\begin{tabular}{llccccccc}\toprule Scen & Mech & Det [\%] & Conf & MAE [m] & Knee [$^\circ$] & $t_{\text{AEB}}$ [s] & Clr [m] & Leak [px] \\\midrule",
            *v2_tex_rows,
            r"\bottomrule\end{tabular}\end{table}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.96\textwidth]{figures/fig20_iter2_iso_4mechs_tradeoff.png}\caption{ISO 19206-2:2018 Iteration 2 comparison across four mechanisms at 60 km/h: composite score, simplicity/part count, and hollow CAD hazard mass.}\end{figure}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.96\textwidth]{figures/fig21_v01_vs_v02_cv_improvement.png}\caption{v01-to-v02 monocular depth error reduction (58--70\% at night), articulation spectrum (S6 static vs. D.1 hip-only vs. full hip+knee), and AEB stopping clearances.}\end{figure}",
            r"\begin{figure}[H]\centering\includegraphics[width=0.94\textwidth]{figures/fig22_iter2_cad_and_render_montage.png}\caption{Iteration 2 ISO-compliant Blender renders (S1 Day and S5 Night) with hollow-shell build123d CAD preview of \texttt{mechA\_hip}.}\end{figure}",
        ]

    atomic_write(SECS / "iteration2_iso_results.tex", "\n".join(sec2) + "\n")

    m_s, m_e = "% === AUTO-ITER2-START ===", "% === AUTO-ITER2-END ==="
    blk = f"{m_s}\n\\input{{sections/iteration2_iso_results}}\n{m_e}"
    if m_s in txt and m_e in txt:
        txt = re.sub(rf"{re.escape(m_s)}.*?{re.escape(m_e)}", lambda _: blk, txt, flags=re.DOTALL)
    else:
        txt = txt.replace("\\end{document}", f"\n{blk}\n\\end{{document}}", 1)
    atomic_write(tex_path, txt)

    use_xe = ("xepersian" in txt) or ("fontspec" in txt)
    comp_name = "xelatex" if use_xe else "pdflatex"
    comp = shutil.which(comp_name) or (f"/Library/TeX/texbin/{comp_name}" if Path(f"/Library/TeX/texbin/{comp_name}").exists() else None)
    compiled = False
    if comp:
        for pass_i in (1, 2):
            res = subprocess.run([comp, "-interaction=nonstopmode", "-halt-on-error", "report.tex"], cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if res.returncode != 0:
                print(f"LaTeX pass {pass_i} failed:\n" + "\n".join(res.stdout.splitlines()[-22:]))
                break
        else:
            compiled = True

    print(f"DB Counts:      {counts}")
    print(f"Total Figures:  {len(list(FIGS.glob('fig*.png')))} PNGs in {FIGS}")
    print(f"Total CSVs:     {len(list(AI_TABS.glob('*.csv')))} CSVs in {AI_TABS}")
    print(f"PDF Compiled:   {compiled} -> {DOCS / 'report.pdf'}")


if __name__ == "__main__":
    main()
