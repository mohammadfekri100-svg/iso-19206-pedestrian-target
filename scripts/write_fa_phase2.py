#!/usr/bin/env python3
"""
Phase 1.5 + Phase 2:
- Generate closed-loop co-design flowchart (fig00_closed_loop_architecture.png) & insert into Chapter 1.
- Author complete Chapter 3 (Mechanical CAD Design, 4 CAD Blueprints + fig05/fig12/fig16,
  2 analytical paragraphs under every figure, dynamic BOM tables, and tipping stability).
- Compile docs/report_fa.pdf with 2 passes of XeLaTeX.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
CHAP = DOCS / "fa_chapters"
AI_TABS = ROOT / "data" / "ai_export" / "tables"


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def tex_esc(s: str) -> str:
    return str(s).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")


def make_closed_loop_diagram():
    fig, ax = plt.subplots(figsize=(13.6, 6.4))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    # Background group containers
    inner_bg = patches.FancyBboxPatch((2.0, 29.0), 96.0, 24.5, boxstyle="round,pad=0.6",
                                      facecolor="#f0f5fa", edgecolor="#1b365d", lw=1.6, ls="-")
    outer_bg = patches.FancyBboxPatch((2.0, 3.0), 96.0, 22.0, boxstyle="round,pad=0.6",
                                      facecolor="#f2fbf8", edgecolor="#006d77", lw=1.6, ls="-")
    ax.add_patch(inner_bg)
    ax.add_patch(outer_bg)

    ax.text(4.0, 51.3, "INNER LOOP — Synthesis, NSGA-II Optimization & Parametric CAD (Apple Silicon macOS)",
            fontsize=9.6, fontweight="bold", color="#1b365d")
    ax.text(4.0, 22.8, "OUTER LOOP — Photorealistic Rendering, Cloud GPU CV/AEB Validation & Feedback (Blender 5.3.1 + GitHub + Colab T4)",
            fontsize=9.6, fontweight="bold", color="#006d77")

    def box(x, y, w, h, title, body, fc, ec, tc="#111"):
        p = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.45", facecolor=fc, edgecolor=ec, lw=1.35)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h * 0.69, title, ha="center", va="center", fontsize=8.4, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=7.3, color=tc)

    def arrow(x1, y1, x2, y2, col="#1b365d", lbl="", lx=None, ly=None, rad=0.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.65,head_width=0.38",
                                    color=col, lw=1.6, connectionstyle=f"arc3,rad={rad}"))
        if lbl:
            mx = lx if lx is not None else 0.5 * (x1 + x2)
            my = ly if ly is not None else 0.5 * (y1 + y2)
            ax.text(mx, my, lbl, ha="center", va="center", fontsize=7.3, fontweight="bold", color=col,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1.2, alpha=0.92))

    # Inner loop nodes
    box(4.5, 34.5, 19.5, 13.0, "1. ISO 19206-2:2018 Specs",
        "Table A.1 (1800/923 mm, 5 deg)\nClause 5.3 (60 km/h) | Annex B\nAnnex D (Hip-Only / Corridor)",
        "white", "#1b365d")
    box(28.5, 34.5, 21.5, 13.0, "2. NSGA-II Optimizer",
        "3,024 Evals (Pop=48, Gen=40)\nSimplicity-First (0.50/0.30/0.20)\n4 Mechs: A_hip, A, B, C",
        "white", "#1b365d")
    box(54.5, 34.5, 18.5, 13.0, "3. SQLite + CSV DB",
        "experiments.db\nPareto Front & Selected JSON\nMonte Carlo (N=1,000)",
        "#fff9e6", "#9a6700")
    box(77.5, 34.5, 18.0, 13.0, "4. build123d CAD",
        "Hollow Shell Carrier & Dummy\nSTEP + 17 STLs + Mass/CoM\nHard Mass z > 0.55 m",
        "white", "#1b365d")

    # Outer loop nodes (Right -> Left flow)
    box(75.5, 6.5, 20.0, 13.0, "5. Blender 5.3.1 (EEVEE)",
        "Scenarios S1-S6 (90 frames)\n720p MP4 + Ground-Truth CSV\n(Depth, Knee Angle, BBox)",
        "white", "#006d77")
    box(50.5, 6.5, 20.5, 13.0, "6. GitHub Job Queue",
        "jobs/pending -> running.lock\nAtomic Multi-Account Worker\nSync -> jobs/done/",
        "white", "#006d77")
    box(25.5, 6.5, 20.5, 13.0, "7. Colab T4 GPU (CV/AEB)",
        "YOLOv8m-pose (imgsz=1280)\n26 Runs + v8n/s/m/l Benchmark\nDet%, MAE, Leakage, AEB Clr",
        "white", "#006d77")
    box(4.5, 6.5, 16.5, 13.0, "8. CV Feedback Loop",
        "cv_feedback_iter2_clean.json\n(S6 Control Excluded)\nUpdates Constraints -> Iter 2",
        "#fdecec", "#b22222")

    # Inner arrows
    arrow(24.0, 41.0, 28.5, 41.0, "#1b365d")
    arrow(50.0, 41.0, 54.5, 41.0, "#1b365d")
    arrow(73.0, 41.0, 77.5, 41.0, "#1b365d")

    # Bridge Inner -> Outer
    arrow(86.5, 34.5, 86.5, 19.5, "#006d77", "STL + JSON", lx=91.5, ly=27.0)

    # Outer arrows (Right -> Left)
    arrow(75.5, 13.0, 71.0, 13.0, "#006d77")
    arrow(50.5, 13.0, 46.0, 13.0, "#006d77")
    arrow(25.5, 13.0, 21.0, 13.0, "#b22222")

    # Feedback bridge Outer -> Inner (Loop Closure)
    arrow(12.7, 19.5, 36.0, 34.5, "#b22222", "Closed-Loop CV Penalty & Iter 2 Upgrade", lx=21.5, ly=27.2, rad=-0.16)
    # Also log CV results back to SQLite DB
    arrow(36.0, 19.5, 61.0, 34.5, "#9a6700", "26 CV Metrics -> DB", lx=52.5, ly=27.0, rad=0.10)

    plt.tight_layout()
    dst = FIGS / "fig00_closed_loop_architecture.png"
    tmp = FIGS / ".tmp_fig00_closed_loop_architecture.png"
    fig.savefig(tmp, dpi=210, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    os.replace(tmp, dst)
    print(f"Generated: {dst}")


def patch_ch01_with_flowchart():
    ch1_path = CHAP / "ch01_intro_standard.tex"
    txt = ch1_path.read_text(encoding="utf-8")
    if "fig00_closed_loop_architecture.png" in txt:
        print("Chapter 1 already contains closed-loop flowchart.")
        return

    addition = r"""
شکل~\ref{fig:closed_loop_arch} نمودار بلوکی کامل این معماری دوحلقه‌ای و جریان تبادل داده بین ابزارهای طراحی محلی روی مک و پردازش ابری \lr{GPU} را نمایش می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig00_closed_loop_architecture.png}
\caption{نمودار بلوکی معماری طراحی حلقه بسته دوحلقه‌ای پروژه: حلقه داخلی (استخراج الزامات \lr{ISO 19206-2}، بهینه‌سازی \lr{NSGA-II}، پایگاه داده \lr{SQLite} و \lr{CAD} پارامتریک \lr{build123d}) و حلقه بیرونی (رندر \lr{Blender 5.3.1}، صف کار گیت‌هاب، ارزیابی \lr{YOLOv8m-pose/AEB} روی \lr{Colab T4} و بازخورد به دور دوم).}
\label{fig:closed_loop_arch}
\end{figure}

همان‌گونه که در شکل~\ref{fig:closed_loop_arch} دیده می‌شود، تفکیک هوشمندانه محاسبات میان حلقه داخلی و حلقه بیرونی دو مزیت عملی تعیین‌کننده ایجاد کرده است. در حلقه داخلی (بخش بالایی نمودار)، تمامی محاسبات سبک و تکرارشونده شامل ۳۰۲۴ ارزیابی بهینه‌سازی، ذخیره‌سازی ساختاریافته در \lr{experiments.db} و ساخت هندسه واقعی \lr{STEP/STL} در کمتر از یک دقیقه روی پردازنده \lr{Apple Silicon} اجرا می‌شوند؛ در نتیجه هرگونه تغییر در ابعاد استاندارد یا قیود مکانیکی بلافاصله در مدل سه‌بعدی بازتاب می‌یابد. از سوی دیگر، در حلقه بیرونی (بخش پایینی نمودار)، رندرهای \lr{720p} موتور \lr{Blender 5.3.1} از طریق مکانیزم قفل اتمی (\lr{running.lock}) روی مخزن گیت‌هاب به صف پردازش ابری \lr{Google Colab T4 GPU} ارسال می‌شوند تا محدودیت منابع گرافیکی لپ‌تاپ مانع ارزیابی ۲۶ سناریوی سنگین بینایی ماشین در رزولوشن \lr{imgsz=1280} نشود.

نکته کلیدی این معماری، بسته شدن واقعی حلقه از بلوک ۸ به بلوک ۲ است: خروجی‌های کمی بینایی ماشین (نرخ تشخیص، اطمینان، خطای فاصله تک‌دوربینی و نشت کادر روی ارابه) پس از استثنا کردن سناریوی کنترل منفی \lr{S6} (پاهای ثابت)، در قالب فایل \lr{cv\_feedback\_iter2\_clean.json} و همراه با داده‌های رسمی استخراج‌شده از استاندارد \lr{BS ISO 19206-2:2018} به دور دوم بهینه‌سازی بازگردانده شدند. همین چرخه بازخوردی بود که دو ضعف پنهان دور اول --- یعنی برآورد بیش‌ازحد جرم به‌خاطر توپر مدل‌شدن پوسته ارابه در \lr{CAD} و بریدگی ۱۱/۸ پیکسلی پایین کادر تشخیص به‌دلیل کفش‌های کاملاً مشکی --- را آشکار کرد و منجر به کاهش ۵۸ تا ۷۰ درصدی خطای فاصله شبانه در دور دوم شد.
"""
    txt = txt.rstrip() + "\n" + addition
    atomic_write(ch1_path, txt)
    print("Updated Chapter 1 with fig00_closed_loop_architecture and 2-paragraph analysis.")


def build_ch03():
    # Read actual BOM CSV for mechB so table is 100% faithful to data/ai_export/tables/bom_mechB.csv
    bom_b = pd.read_csv(AI_TABS / "bom_mechB.csv")
    bom_b_rows = []
    for _, r in bom_b.iterrows():
        bom_b_rows.append(
            f"{int(r['bom_id'])} & {tex_esc(r['subsystem'])} & {tex_esc(r['material'])} & "
            f"{int(r['qty'])} & {r['unit_mass_kg']:.2f} & {r['total_mass_kg']:.2f} & "
            f"{r['cost_eur']:.0f} & {r['cost_mtoman_est']:.1f} \\\\"
        )
    bom_b_rows.append(
        f"\\midrule\n\\textbf{{Total}} & \\textbf{{Mech B Complete System (Hollow Carrier + Dummy)}} & --- & "
        f"\\textbf{{{int(bom_b['qty'].sum())}}} & --- & \\textbf{{{bom_b['total_mass_kg'].sum():.2f}}} & "
        f"\\textbf{{{bom_b['cost_eur'].sum():.0f}}} & \\textbf{{{bom_b['cost_mtoman_est'].sum():.1f}}} \\\\"
    )
    bom_b_tex = "\n".join(bom_b_rows)

    ch03 = r"""\chapter{طراحی مکانیکی پارامتریک، نقشه‌های مهندسی \lr{CAD} و لیست قطعات (\lr{BOM})}

\section{روش‌شناسی مدل‌سازی سه‌بعدی پارامتریک در \lr{build123d}}
برخلاف رویکردهای رایج در شبیه‌سازی بینایی ماشین که آدمک را صرفاً به‌صورت یک مش گرافیکی بدون جرم و ضخامت طراحی می‌کنند، در این پروژه تمامی قطعات مکانیکی شامل پوسته ارابه، چرخ‌ها، دکل پشتی، اسکلت لوله‌ای فایبرگلاس، بلوک‌های فوم \lr{EPP}، پولی‌ها یا لینک‌های انتقال قدرت، براکت‌های آلومینیومی و کلاهک مو به‌صورت \textbf{اجسام سالید دقیق (\lr{B-Rep Solids})} در محیط \lr{build123d} مدل‌سازی شدند. هر مدل پس از تولید به‌طور هم‌زمان به دو قالب خروجی می‌گیرد: مجموعه کامل \lr{assembly.step} برای بررسی در نرم‌افزارهای مهندسی نظیر \lr{SolidWorks/FreeCAD} و ۱۷ قطعه مجزای \lr{STL} برای انتقال مستقیم به موتور رندر و سینماتیک \lr{Blender 5.3.1}.

نکته مهندسی بسیار مهم در تکامل مدل \lr{CAD} از دور اول (\lr{v01}) به دور دوم (\lr{v02})، \textbf{تصحیح پوسته توخالی (\lr{Hollow Shell Refinement})} و \textbf{مرجع ارتفاع جاده‌ای (\lr{Road-Referenced Height Datum})} بود. در دور اول، پوسته ارابه و براکت لگن \lr{mechA} به‌صورت حجم توپر مدل شده بودند که باعث شد جرم کل سالید به ۳۰/۴ تا ۳۸/۷ کیلوگرم و جرم سخت بالای سپر \lr{mechA} به ۳/۹۵ کیلوگرم برسد. با حفر حفره داخلی در ارابه (ضخامت دیواره ۵ میلی‌متر کامپوزیت \lr{FRP/ABS}) و ورق‌کاری براکت‌های آلومینیومی با ضخامت ۴ تا ۵ میلی‌متر در دور دوم، جرم واقعی \lr{CAD} برای \lr{mechA\_hip}، \lr{mechA} و \lr{mechB} به ترتیب به ۶/۳۶، ۶/۷۱ و ۷/۰۶ کیلوگرم (فقط آدمک) و جرم سخت بالای ارتفاع ۰/۵۵ متر به تنها ۰/۴۳ تا ۰/۶۴ کیلوگرم کاهش یافت.

\section{نقشه چیدمان عمومی و انطباق ابعادی با جدول \lr{A.1} استاندارد}
شکل~\ref{fig:cad_dwg01} نقشه فنی سه‌نمای کامل (\lr{DWG ISO-PT-001}) آدمک بزرگسال \lr{mechA\_hip} در نسخه رسمی دور دوم را همراه با تمامی خط‌اندازه‌ها، تلرانس‌های الزامی جدول \lr{A.1} استاندارد \lr{BS ISO 19206-2:2018}، زاویه انحنای ۵ درجه تنه و خط تراز خطر سپر نمایش می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg01_iso_general_arrangement.png}
\caption{نقشه فنی چیدمان عمومی (\lr{ISO-PT-001}): نمای جانبی (\lr{X-Z})، نمای روبرو (\lr{Y-Z}) و نمای بالا (\lr{X-Y}) از مدل \lr{build123d} نسخه دور دوم همراه با خط‌اندازه‌ها و تلرانس‌های جدول \lr{A.1} استاندارد \lr{BS ISO 19206-2:2018}.}
\label{fig:cad_dwg01}
\end{figure}

در نمای جانبی (\lr{Side Elevation}) شکل~\ref{fig:cad_dwg01}، دو الزام حیاتی استاندارد به‌صورت دقیق محقق شده است: نخست آنکه تمامی ارتفاع‌های مرجع نسبت به سطح آسفالت ($z=0$) تنظیم شده‌اند؛ به‌طوری‌که ارتفاع کل آدمک با کفش دقیقاً \lr{1800 mm} (در بازه مجاز \lr{$1800 \pm 20$ mm}) و ارتفاع مرکز مفصل ران (\lr{H-Point}) دقیقاً \lr{923 mm} (تلرانس \lr{$\pm 20$ mm}) است. دوم آنکه خط مرکزی تنه با زاویه ۵ درجه رو به جلو ($85^\circ \pm 2^\circ$ نسبت به افق مطابق بند ۵/۶/۱) مایل شده و عمق تنه \lr{235 mm} است؛ این خمیدگی جزئی که در دور اول وجود نداشت، پروفیل جانبی آدمک را برای شبکه‌های تشخیص عابر پیاده به‌طرز محسوسی طبیعی‌تر می‌کند.

در نمای روبرو (\lr{Front Elevation}) و نمای بالا (\lr{Top Plan})، عرض شانه دقیقاً روی \lr{500 mm} (به‌جای \lr{430 mm} در دور اول)، ارتفاع شانه روی \lr{1500 mm}، عرض سر روی \lr{170 mm} و فاصله جانبی مفاصل ران روی \lr{182 mm} تنظیم شده است تا با فاصله پاشنه‌به‌پاشنه \lr{147 mm} در جدول \lr{A.1} هماهنگ باشد. همچنین در بخش زیرین نمای جانبی، خط‌چین قرمز در ارتفاع $z=550\,\text{mm}$ مرز بالایی سپر خودروهای سواری را مشخص می‌کند؛ طراحی به‌گونه‌ای انجام شده که ارابه با ارتفاع تنها \lr{65 mm} و ابعاد \lr{760$\times$520 mm} بیش از ۷۰ درصد جرم کل سامانه را نزدیک سطح زمین نگه می‌دارد و مرکز ثقل کل سامانه در ارتفاع بسیار پایین $z_{\text{CoM}} = 0.211\,\text{m}$ قرار می‌گیرد.

\section{طراحی ارابه کم‌ارتفاع قابل عبور خودرو و رابط مغناطیسی پیوست \lr{F}}
یکی از بخش‌های تعیین‌کننده در دوام میدانی و عدم تداخل با حسگرها، طراحی ارابه حامل (\lr{Low-Profile Target Carrier}) و نحوه اتصال آن به بدنه آدمک است. شکل~\ref{fig:cad_dwg02} نقشه برش عرضی (\lr{Section A-A}) و پلان بالایی این زیرسیستم (\lr{DWG ISO-PT-002}) را با جزئیات کامل داخلی نشان می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg02_carrier_interface_section.png}
\caption{نقشه برش عرضی \lr{A-A} (چپ) و پلان بالایی (راست) ارابه کم‌ارتفاع قابل عبور خودرو (\lr{ISO-PT-002}) همراه با محفظه محافظت‌شده موتور و باتری ($z<52\,\text{mm}$)، رمپ $18^\circ$ عبور چرخ، قفل مغناطیسی پیوست \lr{F} و کانال‌های آزادی حرکت پاها.}
\label{fig:cad_dwg02}
\end{figure}

همان‌گونه که در برش عرضی سمت چپ شکل~\ref{fig:cad_dwg02} دیده می‌شود، بدنه ارابه به‌صورت یک پوسته ذوزنقه‌ای توخالی از کامپوزیت \lr{FRP/ABS} با ضخامت دیواره ۵ میلی‌متر و زاویه شیب جانبی $18^\circ$ طراحی شده است تا در صورت عدم ترمزگیری خودروی آزمون، تایر خودرو بدون گیرکردن یا آسیب‌دیدن از روی ارابه عبور کند (\lr{Over-runnable}). تمامی اجزای سنگین و گران‌قیمت شامل موتور براشلس (\lr{BLDC})، گیربکس، درایور (\lr{ESC}) و بسته باتری \lr{LiFePO4} در حفره مرکزی با ارتفاع زیر ۵۲ میلی‌متر مهار شده‌اند تا هیچ تماسی با سپر یا زیربندی خودرو نداشته باشند.

در نقطه اتصال دکل پشتی فایبرگلاس توخالی (\lr{OD=24 mm, t=2 mm}) به سطح بالایی ارابه، یک \textbf{پایه قفل مغناطیسی بدون ابزار (\lr{Annex F Magnetic Locking Base})} با گشتاور نگهداری \lr{18 N$\cdot$m} تعبیه شده که همراه با سیم‌های پایدارکننده جانبی، آدمک را در برابر شتاب‌گیری عادی ثابت نگه می‌دارد اما در لحظه برخورد تا ۶۰ کیلومتر بر ساعت به‌سرعت رها می‌شود تا انرژی ضربه به بدنه خودرو منتقل نگردد. در پلان سمت راست شکل~\ref{fig:cad_dwg02} نیز دو کانال سبز رنگ در مختصات جانبی $y=\pm 91\,\text{mm}$ (هر یک به ابعاد \lr{280$\times$96 mm}) مشخص شده‌اند که مسیر نوسان آزاد کفش‌ها را با فاصله ایمن از سطح ارابه تضمین کرده و مانع برخورد فیزیکی پاها با بدنه حامل می‌شوند.

\section{مقایسه معماری داخلی و توزیع جرم سخت چهار مکانیزم در \lr{CAD}}
برای روشن‌شدن تفاوت فیزیکی میان چهار معماری کاندیدا در لحظه برخورد، شکل~\ref{fig:cad_dwg03} (\lr{DWG ISO-PT-003}) نمای شفاف جانبی هر چهار مدل \lr{CAD} را در کنار یکدیگر و نسبت به خط خطر سپر ($z=550\,\text{mm}$) به تصویر می‌کشد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg03_mechanisms_internal_blueprint.png}
\caption{نقشه مقایسه معماری داخلی محرک و توزیع جرم صلب چهار مکانیزم (\lr{ISO-PT-003}): انتقال موتور به داخل ارابه در \lr{mechA\_hip}، \lr{mechA} و \lr{mechB} (سبز: ایمن) در برابر تمرکز ۴ سرووموتور و باتری بالای خط خطر $z=550\,\text{mm}$ در \lr{mechC} (قرمز: خطرناک).}
\label{fig:cad_dwg03}
\end{figure}

مقایسه بصری چهار پنل در شکل~\ref{fig:cad_dwg03} علت اصلی پیروزی قاطع معماری‌های با موتور پایینی را به‌وضوح نشان می‌دهد. در سه مکانیزم سمت چپ (\lr{mechA\_hip}، \lr{mechA} و \lr{mechB})، بلوک سبز رنگ موتور در ارتفاع زیر ۵۴ میلی‌متر درون ارابه نشسته است و تنها یک مسیر انتقال قدرت سبک (دکل پشتی، لنگ ران، میله رابط آلومینیومی نازک یا تسمه \lr{HTD} با پولی‌های پلیمری) به ناحیه بالای سپر وارد می‌شود. در نتیجه، جرم صلب موجود در ناحیه برخورد با کاپوت و شیشه جلو ($z>0.55\,\text{m}$) در \lr{mechA\_hip} تنها \lr{0.43 kg}، در \lr{mechB} برابر \lr{0.62 kg} و در \lr{mechA} برابر \lr{0.64 kg} است.

در نقطه مقابل، در پنل سمت راست (\lr{mechC})، نصب چهار سرووموتور مستقیم در مفاصل ران و زانو به‌علاوه بسته باتری و برد کنترل داخل تنه (بلوک‌های قرمز و نارنجی) باعث تجمع \lr{4.05 kg} جرم سخت فلزی و الکترونیکی در ارتفاع \lr{0.55} تا \lr{1.20 m} می‌شود؛ یعنی بیش از ۶/۵ تا ۹/۴ برابر سنگین‌تر از سه گزینه دیگر. این تفاوت جرم نه‌تنها شیشه جلو خودرو را در برخورد ۶۰ کیلومتر بر ساعت تهدید می‌کند، بلکه گشتاور اینرسی مفاصل را به‌قدری بالا می‌برد که اتصال مغناطیسی \lr{18 N$\cdot$m} قادر به نگه‌داشتن پاها نبوده و طراح ناچار به استفاده از پین برشی (\lr{shear\_pin}) می‌شود.

به‌منظور مستندسازی شفاف روند تکامل مدل \lr{CAD}، شکل~\ref{fig:cad_mass_breakdown} و شکل~\ref{fig:cad_views_montage} توزیع جرم زیرسیستم‌ها و سه‌نمای هندسی دور اول (پیش از توخالی‌کردن پوسته) را نشان می‌دهند که مبنای کشف و اصلاح خطای مدل‌سازی سالید در دور دوم بودند.

\begin{figure}[H]
\centering
\includegraphics[width=0.96\textwidth]{figures/fig05_cad_mass_breakdown.png}
\caption{توزیع جرم زیرسیستم‌های مدل سالید \lr{build123d} در دور اول (چپ) و مقایسه جرم سخت بالای ارتفاع ۰/۵۵ متر پیش از اصلاح پوسته توخالی (راست).}
\label{fig:cad_mass_breakdown}
\end{figure}

نمودار میله‌ای افقی سمت چپ شکل~\ref{fig:cad_mass_breakdown} نشان می‌دهد که در مدل سالید اولیه، بخش خاکستری (ارابه توپر) به‌تنهایی بیش از ۲۳ تا ۲۶ کیلوگرم از کل جرم ۳۰/۴ تا ۳۸/۷ کیلوگرمی را به خود اختصاص داده بود و در نمودار سمت راست، بلوک توپر براکت لگن \lr{mechA} باعث جهش غیرواقعی جرم سخت بالای سپر به \lr{3.95 kg} (در مقایسه با \lr{1.17 kg} برای \lr{mechB} و \lr{6.14 kg} برای \lr{mechC}) شده بود. این ممیزی جرم مستقیم از هسته \lr{build123d} نشان داد که اتکا به احجام ساده توپر در مدل‌سازی \lr{CAD} می‌تواند رتبه‌بندی ایمنی برخورد میان مکانیزم‌ها را تحریف کند.

پس از اعمال حفره داخلی ارابه و تبدیل براکت‌های \lr{mechA} به دو ورق آلومینیومی جانبی ۴ میلی‌متری در دور دوم، جرم کل سامانه حدود ۷ تا ۱۲ کیلوگرم سبک‌تر شد و جرم سخت بالای سپر \lr{mechA} با ۸۴ درصد کاهش از \lr{3.95 kg} به \lr{0.64 kg} رسید (تقریباً هم‌تراز با \lr{0.62 kg} در \lr{mechB}). این مقایسه دقیق میان دور اول و دور دوم نشان‌دهنده ارزش مهندسی استخراج خودکار خواص جرمی از مدل \lr{CAD} در حلقه طراحی است.

\begin{figure}[H]
\centering
\includegraphics[width=0.88\textwidth]{figures/fig12_cad_views_montage.png}
\caption{مونتاژ سه‌نمایی مدل‌های پارامتریک \lr{CAD} تولیدشده با \lr{build123d} در دور اول برای سه مکانیزم \lr{mechA} (بالا)، \lr{mechB} (وسط) و \lr{mechC} (پایین).}
\label{fig:cad_views_montage}
\end{figure}

شکل~\ref{fig:cad_views_montage} هم‌ترازی هندسی و یکسان‌بودن سیلوئت خارجی (\lr{Outer Silhouette}) هر سه مکانیزم را در نماهای جانبی، روبرو و بالا تأیید می‌کند. همان‌طور که از تیترهای محاسبه‌شده در بالای هر ردیف پیداست، ارتفاع مرکز ثقل کل سامانه ($z_{\text{CoM}}$) از \lr{0.1845 m} در \lr{mechB} و \lr{0.2278 m} در \lr{mechA} به \lr{0.3000 m} در \lr{mechC} افزایش یافته است که نتیجه مستقیم بالا رفتن موتورها و باتری به داخل تنه در \lr{mechC} است.

با توجه به آنکه پوشش بیرونی فوم \lr{EPP} و لباس در هر سه مکانیزم دقیقاً از یک الگوی آنتروپومتریک پیروی می‌کند، از منظر دوربین‌های بینایی ماشین، هیچ تفاوت هندسی آشکاری میان بدنه این مکانیزم‌ها در حالت ایستاده وجود ندارد؛ بنابراین هرگونه اختلاف در عملکرد تشخیص آن‌ها در فصل ۵ صرفاً ناشی از تفاوت در سینماتیک حرکت پاها و انحنای تنه خواهد بود، نه تغییرات ناخواسته در هندسه خارجی.

\section{نقشه انفجاری، لیست قطعات (\lr{BOM}) و تحلیل پایداری واژگونی}
به‌منظور آماده‌سازی مستندات ساخت و مونتاژ، شکل~\ref{fig:cad_dwg04} نقشه انفجاری ایزومتریک (\lr{DWG ISO-PT-004}) مدل \lr{mechA\_hip} را همراه با شماره‌گذاری بالن‌های ۱ تا ۹ و جدول تفکیکی جرم زیرسیستم‌های محاسبه‌شده از هسته \lr{build123d} ارائه می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg04_exploded_bom_balloons.png}
\caption{نقشه انفجاری ایزومتریک (\lr{ISO-PT-004}) برای معماری \lr{mechA\_hip} نسخه دور دوم همراه با شماره‌گذاری بالن زیرسیستم‌ها (۱ تا ۹)، جنس مواد و جدول جرم دقیق استخراج‌شده از \lr{build123d}.}
\label{fig:cad_dwg04}
\end{figure}

در نقشه انفجاری شکل~\ref{fig:cad_dwg04}، ساختار ماژولار آدمک برای تعمیر سریع میدانی (بند ۵/۴ استاندارد) به ۹ زیرمجموعه مستقل تفکیک شده است: کلاهک مشکی مو (شماره ۱، مطابق پیوست \lr{B.2.1})، ماژول سر و گردن (شماره ۲)، پوسته تنه فوم \lr{EPP 29} با ستون فقرات فایبرگلاس و زاویه ۵ درجه (شماره ۳)، دست‌های آستین‌بلند با کف دست مجزای پوست‌رنگ (شماره ۴)، بلوک لگن با صفحه لنگ آلومینیومی ۴ میلی‌متری (شماره ۵)، ران‌های مفصلی (شماره ۶)، ساق‌های با زانوی ثابت $8^\circ$ (شماره ۷)، کفش‌های خاکستری مات با کنتراست کنترل‌شده (شماره ۸) و ارابه توخالی قابل عبور خودرو (شماره ۹).

تمامی اتصالات میان این زیرمجموعه‌ها از طریق ۶ اتصال مغناطیسی نئودیمیوم و چسب ولکرو (\lr{0 tools}) انجام می‌شود؛ بنابراین در صورت جداشدن سر، دست‌ها یا کل تنه از ارابه پس از برخورد در ۶۰ کیلومتر بر ساعت، اپراتور پیست آزمون می‌تواند بدون نیاز به آچار یا لحیم‌کاری و در کمتر از ۴ دقیقه (زمان \lr{DFA} معادل ۲۲۵/۵ ثانیه) آدمک را مجدداً روی ارابه مونتاژ و آماده آزمون بعدی کند.

جدول~\ref{tab:bom_mechb} لیست کامل قطعات (\lr{BOM})، تعداد، جرم واقعی پوسته توخالی و هزینه مستقیم برآوردشده (به یورو و میلیون تومان با نرخ مرجع ۸۵ هزار تومان به ازای هر یورو) را برای مکانیزم \lr{mechB} و جدول~\ref{tab:bom_compare} مقایسه کلان \lr{BOM} را برای مکانیزم‌های پروژه ارائه می‌دهد.

\begin{table}[H]
\centering
\scriptsize
\caption{لیست کامل قطعات (\lr{BOM})، جرم پوسته توخالی و برآورد هزینه مستقیم ساخت برای سامانه \lr{mechB} (موتور در ارابه + انتقال تسمه‌ای)}
\label{tab:bom_mechb}
\begin{latin}
\begin{tabular}{clp{2.1cm}ccccc}
\toprule
\# & Subsystem / Component & Material & Qty & Unit [kg] & Mass [kg] & EUR & M.Toman \\
\midrule
""" + bom_b_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\begin{table}[H]
\centering
\small
\caption{مقایسه کلان لیست قطعات (\lr{BOM})، جرم پوسته توخالی واقعی و هزینه مستقیم و چرخه عمر برای چهار معماری طراحی}
\label{tab:bom_compare}
\begin{latin}
\begin{tabular}{lccccc}
\toprule
Mechanism & Total Parts & Hollow Sys. Mass [kg] & Dummy Mass [kg] & Direct BOM [EUR] & Est. [M.Toman] \\
\midrule
\texttt{mechA\_hip} (ISO D.1) & 30 & 16.20 & 6.36 & 1715 & 145.8 \\
\texttt{mechA} (2-Stage) & 63 & 18.50 & 6.71 & 2130 & 181.0 \\
\texttt{mechB} (Belt/Cable) & 56 & 17.84 & 7.06 & 2146 & 182.4 \\
\texttt{mechC} (Joint Servos) & 42 & 20.18 & 11.05 & 2166 & 184.1 \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}

به‌منظور ارزیابی ایمنی حرکتی ارابه در محیط باز پیست آزمون، ضریب اطمینان پایداری در برابر واژگونی (\lr{Tipping Safety Factor}) تحت ترکیب هم‌زمان شتاب‌گیری ارابه ($a_c \in [0.5, 6.0]\,\text{m/s}^2$) و باد جانبی ($v_w \in [0, 15]\,\text{m/s}$) از رابطه گشتاور تعادل حول لبه تماس ارابه با نیم‌عرض $b/2 = 0.24\,\text{m}$ محاسبه شد:
\begin{equation}
\text{SF}_{\text{tip}} = \frac{M_{\text{stab}}}{M_{\text{tip}}} = \frac{m_{\text{sys}}\,g\,(b/2)}{m_{\text{sys}}\,a_c\,z_{\text{CoM}} + \tfrac{1}{2}\rho_{\text{air}} C_d A_p v_w^2 \, z_{\text{cp}}}
\end{equation}
که در آن $m_{\text{sys}} = 17.84\,\text{kg}$، $z_{\text{CoM}} = 0.42\,\text{m}$ (حالت محافظه‌کارانه با پوسته سبک ارابه)، $C_d = 1.15$، سطح جانبی مؤثر آدمک $A_p = 0.62\,\text{m}^2$ و ارتفاع مرکز فشار باد $z_{\text{cp}} = 0.95\,\text{m}$ در نظر گرفته شده است. نتایج این تحلیل همراه با نمای انفجاری و مقایسه هزینه/جرم \lr{BOM} در شکل~\ref{fig:exploded_stability} نمایش داده شده است.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig16_exploded_cad_and_bom_stability.png}
\caption{نمای انفجاری سه‌بعدی \lr{mechB} (چپ)، کانتور پاکت پایداری واژگونی در برابر شتاب ارابه و سرعت باد جانبی (وسط) و مقایسه هزینه مستقیم \lr{BOM} در برابر جرم کل پوسته توخالی سه مکانیزم (راست).}
\label{fig:exploded_stability}
\end{figure}

نمودار کانتور میانی شکل~\ref{fig:exploded_stability} یک محدودیت عملیاتی بسیار مهم را برای بهره‌برداری میدانی آشکار می‌سازد: در هوای آرام (باد جانبی صفر)، ارابه آزاد حتی در شتاب‌گیری‌های شدید تا \lr{2.5 m/s$^2$} دارای ضریب اطمینان عالی $\text{SF} = 2.24$ و در شتاب \lr{4.5 m/s$^2$} همچنان پایدار ($\text{SF} = 1.25 > 1.0$) است. اما به‌محض وزش باد جانبی متوسط با سرعت \lr{8.2 m/s} (حدود ۳۰ کیلومتر بر ساعت)، گشتاور آیرودینامیکی ناشی از سطح بادگیر بالای آدمک باعث می‌شود ضریب اطمینان در شتاب \lr{0.5 m/s$^2$} به \lr{1.33} کاهش یابد و در شتاب \lr{2.5 m/s$^2$} به زیر مرز واژگونی ($\text{SF} = 0.90 < 1.0$) سقوط کند؛ در باد شدید \lr{13.6 m/s} نیز $\text{SF}$ به \lr{0.38--0.52} می‌رسد.

این نتیجه کمی به‌صورت مستقیم ضرورت دو تصمیم مهندسی در طراحی نهایی را توجیه می‌کند: اولاً، استفاده از ریل راهنما یا مکانیزم کشش تسمه‌ای-کف‌جاده همراه با سیم‌های پایدارکننده پیوست \lr{F} در پیست‌های روباز دارای باد بالای \lr{6 m/s} الزامی است. ثانیاً، همان‌گونه که در پنل سمت راست شکل~\ref{fig:exploded_stability} دیده می‌شود، در حالی که هزینه مستقیم \lr{BOM} هر سه مکانیزم \lr{mechA}، \lr{mechB} و \lr{mechC} بسیار نزدیک به هم (\lr{2130} تا \lr{2166 EUR}) است، جرم سامانه \lr{mechB} (\lr{17.84 kg}) سبک‌ترین و جرم \lr{mechC} (\lr{20.18 kg}) سنگین‌ترین گزینه بوده و کاهش جرم در \lr{mechA\_hip} (جدول~\ref{tab:bom_compare}) هزینه مستقیم ساخت را تا حدود \lr{1715 EUR} (کاهش ۲۰ درصدی) پایین می‌آورد.
"""
    atomic_write(CHAP / "ch03_cad_mechanical.tex", ch03)
    print("Wrote complete Chapter 3 -> docs/fa_chapters/ch03_cad_mechanical.tex")


def compile_xelatex():
    xe = shutil.which("xelatex") or ("/Library/TeX/texbin/xelatex" if Path("/Library/TeX/texbin/xelatex").exists() else None)
    if not xe:
        sys.exit("ERROR: xelatex not found.")
    for p in (1, 2):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED! Tail of log:\n" + "\n".join(res.stdout.splitlines()[-28:]))
            sys.exit(1)
    print(f"SUCCESS: Phase 2 compiled -> {DOCS / 'report_fa.pdf'}")


if __name__ == "__main__":
    make_closed_loop_diagram()
    patch_ch01_with_flowchart()
    build_ch03()
    compile_xelatex()
