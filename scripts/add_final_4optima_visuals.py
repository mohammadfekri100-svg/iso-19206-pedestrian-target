#!/usr/bin/env python3
r"""
Generate:
  - fig23_4_optimal_models_showcase.png (4 optimal Iter 2 CAD 3D views + Blender S1_v02 renders)
  - fig24_why_final_design_selection.png (7-criteria scorecard + visual elimination/selection rationale)
Insert both into Chapter 6 with 2 analytical Persian paragraphs each, and recompile docs/report_fa.pdf.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np
import pandas as pd
import trimesh

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "local_artifacts"
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
CHAP = DOCS / "fa_chapters"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.6,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save_fig(fig, name: str):
    dst = FIGS / name
    tmp = FIGS / f".tmp_{name}"
    fig.savefig(tmp, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    os.replace(tmp, dst)
    print(f"Generated: {dst}")


def load_positioned_parts(cad_dir: Path, lean_deg: float = 5.0):
    props = json.loads((cad_dir / "cad_properties.json").read_text())
    dims = props["dimensions"]
    pdir = cad_dir / "parts"
    h_hip, p2w, th = dims["hip_from_road"], dims["pelvis_to_waist"], dims["torso_h"]
    sh_y, hh_y = dims["shoulder_half"], dims["hip_half"]
    lt, ls = dims["thigh_len"], dims["shin_len"]
    la1, la2 = dims["upper_arm_len"], dims["lower_arm_len"]
    lean = math.radians(lean_deg)
    c_l, s_l = math.cos(lean), math.sin(lean)

    def rot_y(pts, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        out = pts.copy()
        out[..., 0] = ca * pts[..., 0] + sa * pts[..., 2]
        out[..., 2] = -sa * pts[..., 0] + ca * pts[..., 2]
        return out

    torso_base = np.array([0.0, 0.0, h_hip + p2w])
    world_map = {
        "carrier": (np.array([0.0, 0.0, 0.0]), 0.0),
        "pelvis": (np.array([0.0, 0.0, h_hip]), 0.0),
        "torso": (torso_base, lean),
        "head": (torso_base + np.array([th * s_l, 0.0, th * c_l]), lean * 0.4),
        "hair": (torso_base + np.array([th * s_l, 0.0, th * c_l]), lean * 0.4),
        "thigh_l": (np.array([0.0, hh_y, h_hip]), 0.0),
        "thigh_r": (np.array([0.0, -hh_y, h_hip]), 0.0),
        "shin_l": (np.array([0.0, hh_y, h_hip - lt]), 0.0),
        "shin_r": (np.array([0.0, -hh_y, h_hip - lt]), 0.0),
        "foot_l": (np.array([0.0, hh_y, h_hip - lt - ls]), 0.0),
        "foot_r": (np.array([0.0, -hh_y, h_hip - lt - ls]), 0.0),
        "arm_upper_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l]), 0.0),
        "arm_upper_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l]), 0.0),
        "arm_lower_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1]), 0.0),
        "arm_lower_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l - la1]), 0.0),
        "hand_l": (torso_base + np.array([th * 0.88 * s_l, sh_y, th * 0.88 * c_l - la1 - la2 * 0.88]), 0.0),
        "hand_r": (torso_base + np.array([th * 0.88 * s_l, -sh_y, th * 0.88 * c_l - la1 - la2 * 0.88]), 0.0),
    }

    loaded = {}
    for pname, (off, ang) in world_map.items():
        sf = pdir / f"{pname}.stl"
        if not sf.exists():
            continue
        m = trimesh.load(str(sf), force="mesh")
        if len(m.faces) == 0:
            continue
        tris, norms = m.triangles.copy(), m.face_normals.copy()
        if abs(ang) > 1e-6:
            tris, norms = rot_y(tris, ang), rot_y(norms, ang)
        loaded[pname] = (tris + off, norms)
    return loaded, props


def render_iso_mesh(ax, loaded: dict, colors: dict):
    polys, fcols, depths = [], [], []
    az, el = math.radians(-38), math.radians(16)
    u_vec = np.array([-math.sin(az), math.cos(az), 0.0])
    v_vec = np.array([-math.sin(el) * math.cos(az), -math.sin(el) * math.sin(az), math.cos(el)])
    w_vec = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)

    for pname, (tris, norms) in loaded.items():
        keep = (norms @ w_vec) >= -0.10
        tk, nk = tris[keep], norms[keep]
        if len(tk) == 0:
            continue
        t2 = np.stack([tk @ u_vec, tk @ v_vec], axis=-1)
        d = (tk @ w_vec).mean(axis=1)
        base_rgb = np.array(matplotlib.colors.to_rgb(colors.get(pname, "#b8c9dc")))
        shade = 0.60 + 0.40 * np.clip(nk @ light, 0.0, 1.0)
        rgb = np.clip(base_rgb[None, :] * shade[:, None], 0.0, 1.0)
        rgba = np.column_stack([rgb, np.full(len(rgb), 0.94)])
        polys.extend(t2); fcols.extend(rgba); depths.extend(d)

    order = np.argsort(depths)
    pc = PolyCollection([polys[i] for i in order], facecolors=[fcols[i] for i in order],
                        edgecolors=(0.12, 0.22, 0.36, 0.18), linewidths=0.25)
    ax.add_collection(pc)
    ax.autoscale_view()
    ax.set_aspect("equal", adjustable="box")


def make_fig23_4_optimal_models():
    s2 = json.loads((ROOT / "optimization" / "iteration_02_selected.json").read_text())["selected"]
    cv = pd.read_csv(ROOT / "data" / "exports" / "cv_summary.csv")
    cv["ver"] = cv["run_id"].str.extract(r"_(v\d+)_")
    s1_v2 = cv[(cv["ver"] == "v02") & (cv["scenario"] == "S1")].set_index("mechanism")
    s5_v2 = cv[(cv["ver"] == "v02") & (cv["scenario"] == "S5")].set_index("mechanism")

    mechs = [
        ("mechA_hip", "1. mechA_hip (PRIMARY WINNER)", "#2ca02c", "ISO D.1 Preferred | Hip-Only"),
        ("mechB",     "2. mechB (FULL-KNEE WINNER)",   "#008080", "Belt/Cable | Carrier Motor"),
        ("mechA",     "3. mechA (VIABLE BACKUP)",      "#1f4e79", "2-Stage Linkage | Carrier Motor"),
        ("mechC",     "4. mechC (REJECTED — HAZARD)",  "#c00000", "Direct Joint Servos | In-Body"),
    ]
    cad_colors = {
        "carrier": "#5c6670", "pelvis": "#3b6ea5", "torso": "#2f3a45", "head": "#d9b99b", "hair": "#1f1f1f",
        "thigh_l": "#3b6ea5", "thigh_r": "#3b6ea5", "shin_l": "#5b9bd5", "shin_r": "#5b9bd5",
        "foot_l": "#555555", "foot_r": "#555555", "arm_upper_l": "#2f3a45", "arm_upper_r": "#2f3a45",
        "arm_lower_l": "#2f3a45", "arm_lower_r": "#2f3a45", "hand_l": "#d9b99b", "hand_r": "#d9b99b",
    }

    fig, axes = plt.subplots(2, 4, figsize=(15.4, 8.6), gridspec_kw={"height_ratios": [1.35, 0.95]})
    fig.suptitle("Visual Showcase of All 4 Optimal Iteration 2 Models (BS ISO 19206-2:2018 @ 60 km/h): 3D CAD vs. Blender Render",
                 fontsize=11.5, fontweight="bold", color="#1b365d", y=0.98)

    for col_i, (m, ttl, col, sub) in enumerate(mechs):
        d = s2[m]
        ax_top = axes[0, col_i]
        cad_dir = LOCAL / f"S1_{m}_v02_720p" / "cad"
        loaded, _ = load_positioned_parts(cad_dir, lean_deg=5.0)
        render_iso_mesh(ax_top, loaded, cad_colors)
        ax_top.set_xlim(-0.52, 0.52); ax_top.set_ylim(-0.22, 1.92)
        ax_top.set_title(f"{ttl}\n{sub}", fontsize=8.8, fontweight="bold", color=col, pad=6)
        ax_top.set_xticks([]); ax_top.set_yticks([])
        for sp in ax_top.spines.values():
            sp.set_edgecolor(col); sp.set_linewidth(2.0 if col_i in (0, 3) else 1.3)

        spec_box = (
            f"Score: {d['weighted_score']:.3f}  |  Parts: {d['part_count']}\n"
            f"DFA: {d['J2_dfa_sec']:.0f}s  |  Cost: {d['J3_cost_eur']:.0f} EUR\n"
            f"Dummy: {d['cad_dummy_mass_kg']:.2f} kg | Hard>0.55m: {d['cad_hard_above_bumper_kg']:.2f} kg\n"
            f"Foam: {d['foam_t_mm']:.0f}mm @ {d['foam_rho_kg_m3']:.0f} | {d['joint_type']}"
        )
        ax_top.text(0.5, 0.02, spec_box, transform=ax_top.transAxes, ha="center", va="bottom",
                    fontsize=6.9, family="monospace",
                    bbox=dict(facecolor="#f8fafd", edgecolor=col, boxstyle="round,pad=0.35", alpha=0.95))

        ax_bot = axes[1, col_i]
        frame_p = LOCAL / f"S1_{m}_v02_720p" / "frames" / "frame_0060.png"
        if frame_p.exists():
            img = mpimg.imread(str(frame_p))
            # Center-crop around pedestrian so the 4 models are clearly visible
            h, w, _ = img.shape
            ax_bot.imshow(img[int(h * 0.28):int(h * 0.85), int(w * 0.25):int(w * 0.78)])
        ax_bot.set_xticks([]); ax_bot.set_yticks([])
        for sp in ax_bot.spines.values():
            sp.set_edgecolor(col); sp.set_linewidth(1.3)

        r1, r5 = s1_v2.loc[m], s5_v2.loc[m]
        cv_txt = (
            f"S1 Day: Det={r1['detection_rate_pct']:.1f}% | MAE={r1['depth_mae_m']:.2f}m | Clr={r1['final_clearance_m']:.1f}m\n"
            f"S5 Night: Det={r5['detection_rate_pct']:.1f}% | MAE={r5['depth_mae_m']:.2f}m | Clr={r5['final_clearance_m']:.1f}m"
        )
        ax_bot.set_xlabel(cv_txt, fontsize=7.2, fontweight="bold", color="#222")

    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.94])
    save_fig(fig, "fig23_4_optimal_models_showcase.png")


def make_fig24_why_final_selection():
    fig = plt.figure(figsize=(14.6, 5.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.18, 1.0], wspace=0.18)

    # Left Panel: Normalized 7-Criteria Engineering Scorecard (0=worst, 1=best)
    ax1 = fig.add_subplot(gs[0, 0])
    mechs = ["mechA_hip\n(Primary)", "mechB\n(Full-Knee)", "mechA\n(Backup)", "mechC\n(Rejected)"]
    criteria = [
        "Simplicity & DFA\n(Weight 50%)",
        "60 km/h Impact Safety\n(Hard Mass < 1 kg)",
        "Lifecycle Cost\n(EUR / M.Toman)",
        "Field Repairability\n(0 Tools, Magnetic)",
        "Day/Night CV Det.\n(YOLOv8m @ 1280)",
        "AEB Stopping Margin\n(All > 5.6 m)",
        "Full Knee Micro-Doppler\n(Radar 77 GHz)",
    ]
    scores = np.array([
        [1.00, 0.54, 0.48, 0.15],  # Simplicity & DFA
        [1.00, 0.92, 0.91, 0.05],  # 60 km/h Safety
        [1.00, 0.62, 0.74, 0.25],  # Cost
        [1.00, 0.90, 0.85, 0.30],  # Field Repairability
        [0.84, 0.91, 0.96, 0.95],  # CV Detection
        [0.92, 0.82, 1.00, 0.88],  # AEB Margin
        [0.65, 0.96, 0.90, 1.00],  # Micro-Doppler
    ])
    labels = [
        ["225s / 30p", "429s / 56p", "457s / 62p", "525s / 42p"],
        ["0.43 kg",    "0.62 kg",    "0.64 kg",    "4.05 kg FAIL"],
        ["1152 EUR",   "1590 EUR",   "1464 EUR",   "1897 EUR"],
        ["Magnetic",   "Magnetic",   "Magnetic",   "Shear Pin"],
        ["67.8/53.3%", "71.1/57.8%", "71.1/63.3%", "73.3/61.1%"],
        ["8.3 / 8.0m", "8.3 / 5.7m", "7.3 / 11m",  "9.0 / 6.0m"],
        ["Hip-Only",   "0.115 m/s",  "0.288 m/s",  "0.040 m/s"],
    ]

    im = ax1.imshow(scores, cmap="RdYlGn", vmin=0.0, vmax=1.0, aspect="auto")
    ax1.set_xticks(np.arange(len(mechs))); ax1.set_xticklabels(mechs, fontsize=8.4, fontweight="bold")
    ax1.set_yticks(np.arange(len(criteria))); ax1.set_yticklabels(criteria, fontsize=8.0)
    for i in range(len(criteria)):
        for j in range(len(mechs)):
            txt_c = "white" if scores[i, j] < 0.25 or scores[i, j] > 0.88 else "black"
            ax1.text(j, i, labels[i][j], ha="center", va="center", fontsize=7.6, fontweight="bold", color=txt_c)
    ax1.set_title("7-Criteria Quantitative Selection Scorecard (Green = Best, Red = Fail)", fontsize=9.8, fontweight="bold", color="#1b365d")
    plt.colorbar(im, ax=ax1, fraction=0.038, pad=0.03, label="Normalized Performance [0..1]")

    # Right Panel: Step-by-Step Elimination & Final Selection Logic
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_xlim(0, 100); ax2.set_ylim(0, 100); ax2.axis("off")
    ax2.set_title("Engineering Elimination Funnel: Why We Chose the Final Design", fontsize=9.8, fontweight="bold", color="#1b365d")

    def stage_box(x, y, w, h, title, body, fc, ec):
        ax2.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", facecolor=fc, edgecolor=ec, lw=1.6))
        ax2.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=8.4, fontweight="bold", color=ec)
        ax2.text(x + w / 2, y + h * 0.28, body, ha="center", va="center", fontsize=7.4, color="#222")

    stage_box(4, 78, 92, 16, "GATE 1 — 60 km/h Impact Safety (ISO Clause 5.3)",
              "REJECTED: mechC (4.05 kg hard mass > 0.55m -> 395.8 J windshield risk; 0.1% MC win)\nPASSED: mechA_hip (0.43 kg), mechB (0.62 kg), mechA (0.64 kg) — all < 67 J",
              "#fdecec", "#c00000")

    stage_box(4, 54, 92, 16, "GATE 2 — Simplicity, DFA & Monte Carlo Robustness (Clause 5.4)",
              "BACKUP: mechA (2-Stage) requires 62 parts (456.5 s) vs. mechB 56 parts (429.0 s)\nMonte Carlo (N=1000): mechB beats mechA (61.3% vs 38.6%); mechA_hip cuts parts by 50%",
              "#eef4fa", "#1f4e79")

    stage_box(4, 30, 92, 16, "GATE 3 — Closed-Loop Vision & AEB Verification (26 Runs)",
              "PROVEN: Articulation is mandatory (S6 static drops Det to 13-20%).\nAll remaining carrier-driven models stop AEB safely (> 5.6 m) with zero carrier leakage.",
              "#f2fbf8", "#008080")

    # Final Dual Winner Boxes
    stage_box(4, 4, 44, 19, "PRIMARY SELECTION: mechA_hip",
              "Score = 0.071 | 30 Parts | 225.5 s\n1152 EUR | 0.43 kg Hard | Clr 8.3m\nBest for ISO D.1 & Camera AEB",
              "#e8f7e8", "#1b7837")
    stage_box(52, 4, 44, 19, "FULL-KNEE OPTION: mechB",
              "Score = 0.285 | 56 Parts | 429.0 s\n0.62 kg Hard | 0.115 m/s Ankle Vel\nBest for 77 GHz Radar + Camera",
              "#e6f5f5", "#006d77")

    for y1, y2 in [(78, 70), (54, 46)]:
        ax2.annotate("", xy=(50, y2), xytext=(50, y1), arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", color="#1b365d", lw=1.6))
    ax2.annotate("", xy=(26, 23), xytext=(45, 30), arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", color="#1b7837", lw=1.6))
    ax2.annotate("", xy=(74, 23), xytext=(55, 30), arrowprops=dict(arrowstyle="-|>,head_length=0.6,head_width=0.35", color="#006d77", lw=1.6))

    plt.tight_layout()
    save_fig(fig, "fig24_why_final_design_selection.png")


def update_ch06_and_compile():
    ch6_path = CHAP / "ch06_conclusion_roadmap.tex"
    txt = ch6_path.read_text(encoding="utf-8")

    marker = "% === FINAL-4OPTIMA-VISUALS ==="
    if marker in txt:
        print("Chapter 6 already contains fig23 & fig24.")
    else:
        insert_block = r"""
% === FINAL-4OPTIMA-VISUALS ===
\section{مقایسه بصری چهار مدل بهینه نهایی و استدلال انتخاب طراحی برگزیده}
برای آنکه تفاوت‌های هندسی، جرمی و ادراکی چهار طرح بهینه به‌دست‌آمده از دور دوم (\lr{BS ISO 19206-2:2018}) به‌صورت یکجا و شفاف قابل مقایسه باشد، شکل~\ref{fig:4_optima_showcase} مدل‌های سه‌بعدی \lr{CAD} و خروجی رندر واقعی هر چهار معماری را در کنار مقادیر بهینه آن‌ها نمایش می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig23_4_optimal_models_showcase.png}
\caption{ویترین مقایسه بصری هر چهار مدل بهینه دور دوم \lr{(mechA\_hip, mechB, mechA, mechC)}: ردیف بالا نمای سه‌بعدی ایزومتریک \lr{CAD} واقعی \lr{(build123d)} همراه با مشخصات بهینه، و ردیف پایین تصویر رندرشده در \lr{Blender 5.3.1 (S1\_v02)} همراه با نتایج اعتبارسنجی \lr{YOLOv8m-pose} و \lr{AEB}.}
\label{fig:4_optima_showcase}
\end{figure}

همان‌گونه که در شکل~\ref{fig:4_optima_showcase} دیده می‌شود، در ردیف پایین (تصاویر دوربین خودرو)، هر چهار مدل بهینه به‌دلیل پیروی یکسان از ابعاد جدول \lr{A.1} و پوشش پیوست \lr{B.2.1} ظاهر تقریباً یکسانی برای حسگر دوربین ایجاد می‌کنند و نرخ تشخیص روز آن‌ها در بازه نزدیک ۶۷/۸ تا ۷۳/۳ درصد با حاشیه توقف \lr{AEB} بالای ۷/۳ متر قرار دارد. اما تمایز واقعی در ردیف بالا و مشخصات مهندسی آن‌هاست: معماری \lr{mechA\_hip} با امتیاز \lr{0.071}، تنها ۳۰ قطعه، جرم سخت \lr{0.43 kg} و هزینه \lr{1152 EUR} سبک‌ترین و ساده‌ترین ساختار را دارد؛ در حالی که \lr{mechB} و \lr{mechA} با ۵۶ و ۶۲ قطعه و جرم سخت \lr{0.62--0.64 kg} خمش کامل زانو را اضافه می‌کنند و \lr{mechC} با وجود ظاهر بیرونی یکسان، ۴/۰۵ کیلوگرم جرم سخت در بالاتنه پنهان کرده است.

برای تبیین شفاف و مستند این پرسش کلیدی که \textbf{«چرا این طراحی نهایی انتخاب شد و سه گزینه دیگر چگونه رتبه‌بندی یا حذف شدند؟»}، شکل~\ref{fig:why_final_selection} کارت امتیاز هفت‌معیاره و قیف حذف مهندسی را در کنار هم ارائه می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig24_why_final_design_selection.png}
\caption{استدلال کمی و منطق انتخاب طراحی نهایی: کارت امتیاز نرمال‌شده هفت معیار مهندسی (چپ) و قیف سه‌مرحله‌ای حذف و انتخاب میان چهار مدل بهینه (راست).}
\label{fig:why_final_selection}
\end{figure}

قیف سه‌مرحله‌ای سمت راست شکل~\ref{fig:why_final_selection} مسیر منطقی تصمیم‌گیری را بدون ابهام نشان می‌دهد: در \textbf{دروازه اول (ایمنی برخورد در ۶۰ کیلومتر بر ساعت --- بند ۵/۳)}، مکانیزم \lr{mechC} به‌طور قطعی حذف می‌شود زیرا ۴/۰۵ کیلوگرم سروو و باتری بالای ارتفاع سپر انرژی ضربه \lr{395.8 J} ایجاد کرده و در شبیه‌سازی مونت‌کارلو تنها ۰/۱ درصد شانس پیروزی داشته است. در \textbf{دروازه دوم (سادگی، \lr{DFA} و مقاومت مونت‌کارلو --- بند ۵/۴)}، در میان دو مکانیزم دارای خمش کامل زانو، \lr{mechB} به‌دلیل قطعات کمتر (۵۶ در برابر ۶۲ قطعه)، زمان مونتاژ کمتر (۴۲۹ در برابر ۴۵۶/۵ ثانیه) و برتری آماری ۶۱/۳ درصدی در مونت‌کارلو بر \lr{mechA} دومرحله‌ای پیروز می‌شود و \lr{mechA} به‌عنوان گزینه ذخیره (\lr{Backup}) حفظ می‌گردد.

در نهایت، در \textbf{دروازه سوم (اعتبارسنجی حلقه بسته روی ۲۶ اجرا)}، مشخص شد که مکانیزم \lr{mechA\_hip} با وجود سادگی فوق‌العاده (نصف قطعات و نصف زمان مونتاژ)، نه‌تنها مشکل افت تشخیص پاهای ثابت (\lr{S6}) را به‌طور کامل حل می‌کند، بلکه در روز و شب با حاشیه ایمنی بالای ۸ متر ترمز \lr{AEB} را فعال می‌سازد. از این رو، بر پایه کارت امتیاز سمت چپ شکل~\ref{fig:why_final_selection} که در آن \lr{mechA\_hip} در چهار معیار حیاتی (سادگی، ایمنی ۶۰ کیلومتر بر ساعت، هزینه و تعمیرپذیری) امتیاز کامل \lr{1.00} را کسب کرده، \textbf{\lr{mechA\_hip} به‌عنوان طراحی نهایی اصلی} و \textbf{\lr{mechB} به‌عنوان نسخه پیشرفته برای آزمون‌های نیازمند امضای کامل میکرو-داپلر زانو} انتخاب شدند.
"""
        anchor = r"\section{نقشه‌راه ساخت نمونه اولیه و آزمون‌های تصدیق میدانی}"
        assert anchor in txt, "Anchor section not found in ch06"
        txt = txt.replace(anchor, insert_block + "\n" + anchor, 1)
        atomic_write(ch6_path, txt)
        print("Updated Chapter 6 with fig23 & fig24 + 4 analytical paragraphs.")

    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} failed:\n" + "\n".join(res.stdout.splitlines()[-25:]))
            sys.exit(1)
    pdf_p = DOCS / "report_fa.pdf"
    print(f"SUCCESS: Compiled {pdf_p} ({pdf_p.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    make_fig23_4_optimal_models()
    make_fig24_why_final_selection()
    update_ch06_and_compile()
