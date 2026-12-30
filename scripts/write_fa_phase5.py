#!/usr/bin/env python3
r"""
Phase 5 (Final):
- Author complete Chapter 6 (Final Decision Matrix, Prototyping & Field Verification Roadmap,
  Limitations/Future Work, References, and Repository Appendix).
- Sanitize bidi parens, compile final docs/report_fa.pdf with 2 XeLaTeX passes.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHAP = DOCS / "fa_chapters"


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def fix_bidi(path: Path):
    if not path.exists():
        return
    txt = path.read_text(encoding="utf-8")
    txt = re.sub(r"\(\\lr\{([^{}]+)\}\)", r"\\lr{(\1)}", txt)
    txt = re.sub(r"\((\$[^$]+\$)\)", r"\\lr{(\1)}", txt)
    txt = re.sub(r"\\text\{([A-Za-z0-9_.\-\s/%]+)\}", r"\\mathrm{\1}", txt)
    atomic_write(path, txt)


def build_ch06():
    ch06 = r"""\chapter{جمع‌بندی، انتخاب نهایی مفهوم طراحی و نقشه‌راه ساخت نمونه اولیه}

\section{جمع‌بندی یافته‌های کلیدی پروژه}
در این گزارش، فرآیند کامل طراحی مهندسی، مدل‌سازی پارامتریک سه‌بعدی \lr{(build123d)}، بهینه‌سازی چندهدفه سادگی‌محور \lr{(NSGA-II)} و اعتبارسنجی حلقه بسته بینایی ماشین \lr{(Blender 5.3.1 + YOLOv8-pose)} برای یک آدمک عابر پیاده بزرگسال مفصل‌دار همراه با ارابه کم‌ارتفاع مطابق استاندارد رسمی \lr{BS ISO 19206-2:2018} اجرا و مستندسازی شد. مهم‌ترین دستاوردهای کمی پروژه عبارت‌اند از:

\begin{enumerate}
  \item \textbf{اثبات قاطع برتری انتقال محرک به داخل ارابه:} در ۳۰۲۴ ارزیابی بهینه‌سازی و ۱۰۰۰ تکرار تحلیل عدم قطعیت مونت‌کارلو با اغتشاش $\pm 25\%$ روی وزن‌ها و هزینه‌ها، معماری‌های دارای موتور در ارابه (\lr{mechB}، \lr{mechA} و \lr{mechA\_hip}) در \textbf{۹۹/۹ درصد} حالات بر نصب سرووموتور در مفاصل (\lr{mechC}) پیروز شدند. در سرعت رسمی برخورد ۶۰ کیلومتر بر ساعت (بند ۵/۳)، جرم سخت بالای ارتفاع سپر ($z>0.55\,\mathrm{m}$) از \lr{4.05 kg} در \lr{mechC} (با انرژی برخورد خطرناک \lr{395.8 J}) به \lr{0.43--0.64 kg} (انرژی ایمن \lr{<67 J}) کاهش یافت.
  \item \textbf{اثبات تجربی ضرورت پاهای مفصل‌دار:} در آزمایش‌های کنترل‌شده \lr{YOLOv8m-pose (imgsz=1280)}، حذف حرکت پاها در سناریوی شاهد \lr{S6} نرخ تشخیص را از ۷۳/۳--۷۴/۴ درصد به ۱۳/۳--۲۰/۰ درصد و اطمینان را از \lr{0.77} به \lr{0.34} سقوط داد؛ در حالی که فعال‌سازی حرکت پاها در تمامی سناریوهای استاندارد روز و شب منجر به توقف ایمن ترمز \lr{AEB} با حاشیه بیش از ۵/۶ متر شد.
  \item \textbf{اثر چشمگیر انطباق کامل با پیوست‌های \lr{A} و \lr{B} در دور دوم \lr{(v02)}:} اعمال انحنای ۵ درجه تنه، پیراهن آستین‌بلند مشکی، کلاهک مو و اصلاح کنتراست کفش، خطای تخمین عمق تک‌دوربینی در شب (\lr{S5}) را بین \textbf{۵۸ تا ۷۰ درصد} کاهش داد (از \lr{2.1 m} به \lr{0.62--0.90 m}) و نشت کادر ارابه در تمام ۲۶ آزمایش منفی (صفر تداخل ارابه) باقی ماند.
  \item \textbf{تأیید تجربی توصیه بند \lr{D.1} استاندارد برای مکانیزم فقط ران \lr{(mechA\_hip)}:} حذف مفصل فعال زانو تعداد قطعات را به نصف (\lr{30} قطعه) و زمان مونتاژ میدانی را به ۲۲۵/۵ ثانیه رساند و همچنان نرخ تشخیص ۶۷/۸ درصد در روز و ۵۳/۳ درصد در شب با حاشیه توقف \lr{AEB} برابر ۸/۰۰ تا ۸/۳۳ متر را حفظ کرد.
\end{enumerate}

\section{ماتریس تصمیم نهایی و توصیه دوگزینه‌ای}
بر اساس تجمیع نتایج مکانیکی، ایمنی برخورد ۶۰ کیلومتر بر ساعت، سادگی مونتاژ و اعتبارسنجی بینایی ماشین، جدول~\ref{tab:final_decision} ماتریس تصمیم نهایی چهار معماری را خلاصه می‌کند.

\begin{table}[H]
\centering
\scriptsize
\caption{ماتریس تصمیم نهایی مقایسه چهار معماری طراحی در تراز استاندارد \lr{BS ISO 19206-2:2018 (60 km/h)}}
\label{tab:final_decision}
\begin{latin}
\begin{tabular}{lcccc}
\toprule
Decision Criterion & \texttt{mechA\_hip} & \texttt{mechB} & \texttt{mechA} (2-stg) & \texttt{mechC} \\
\midrule
Simplicity-First Score (Iter 2) & \textbf{0.071} (Rank 1) & 0.285 (Rank 3) & 0.260 (Rank 2) & 0.557 (Rank 4) \\
Part Count / DFA Time & \textbf{30} / \textbf{225.5 s} & 56 / 429.0 s & 62 / 456.5 s & 42 / 525.0 s \\
Hard Mass $z>0.55$m (CAD v02) & \textbf{0.43 kg} & 0.62 kg & 0.64 kg & 4.05 kg (Fail) \\
Direct BOM Cost (Est.) & \textbf{1715 EUR} & 2146 EUR & 2130 EUR & 2166 EUR \\
S1 Day Det [\%] / MAE [m] & 67.8\% / 1.04 m & 71.1\% / 0.86 m & 71.1\% / \textbf{0.73 m} & 73.3\% / 1.06 m \\
S5 Night Det [\%] / MAE [m] & 53.3\% / \textbf{0.62 m} & 57.8\% / 0.90 m & \textbf{63.3\%} / 0.78 m & 61.1\% / 0.66 m \\
AEB Clearance (S1 / S5) & 8.33 / 8.00 m & 8.33 / 5.67 m & 7.33 / \textbf{11.00 m} & 9.00 / 6.00 m \\
Full Knee Micro-Doppler & Partial (D.1) & \textbf{Full (0.115 m/s)} & Full (0.288 m/s) & Full (0.040 m/s) \\
\midrule
\textbf{Final Verdict} & \textbf{Primary Rec.} & \textbf{Full-Knee Rec.} & Viable Backup & \textbf{Rejected} \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}

بر مبنای جدول~\ref{tab:final_decision}، انتخاب مهندسی نهایی به‌صورت دوگزینه‌ای شفاف پیشنهاد می‌شود:
\begin{itemize}
  \item \textbf{گزینه اول (پیشنهاد اصلی برای آزمون‌های دوربین‌محور، بودجه محدود و تعمیر سریع): \lr{mechA\_hip}.} این معماری با پیروی مستقیم از ترجیح بند \lr{D.1} استاندارد، کمترین تعداد قطعه (۳۰ قطعه)، کمترین زمان تعمیر میدانی (کمتر از ۴ دقیقه بدون ابزار)، کمترین هزینه مستقیم (\lr{$\approx 146$} میلیون تومان) و کمترین جرم خطر بالای سپر (\lr{0.43 kg}) را ارائه می‌دهد و در آزمون‌های روز و شب \lr{AEB} حاشیه توقف بالای ۸ متر دارد.
  \item \textbf{گزینه دوم (پیشنهاد برای آزمون‌های هم‌زمان دوربین و رادار \lr{77 GHz} با نیاز به خمش واقعی زانو): \lr{mechB}.} اگر برنامه آزمون مستلزم بازتولید دقیق طیف میکرو-داپلر زانو و مچ پا باشد، \lr{mechB} با انتقال قدرت تسمه‌ای/کابلی از ارابه، بهترین توازن را میان دقت سرعتی (\lr{0.115 m/s})، جرم سخت بسیار پایین (\lr{0.62 kg}) و سادگی مونتاژ نسبت به لینک دومرحله‌ای \lr{mechA} برقرار می‌کند.
\end{itemize}

\section{نقشه‌راه ساخت نمونه اولیه و آزمون‌های تصدیق میدانی}
برای انتقال این طراحی از محیط شبیه‌سازی به یک نمونه اولیه عملیاتی در پیست آزمون، پنج گام اجرایی متوالی تعریف می‌شود:
\begin{enumerate}
  \item \textbf{تأمین مواد و ساخت اسکلت و فوم:} تهیه بلوک‌های فوم پلی‌پروپیلن منبسط‌شده (\lr{EPP}) با چگالی \lr{28--32 kg/m$^3$} و ضخامت مؤثر \lr{60--70 mm}، لوله‌های فایبرگلاس توخالی با قطر خارجی \lr{16--20 mm} (ضخامت جداره \lr{2 mm}) و برش \lr{CNC} سیم‌داغ برای شکل‌دهی سگمنت‌های بدن مطابق فایل‌های \lr{STEP/STL} تولیدشده.
  \item \textbf{ساخت ارابه توخالی قابل عبور خودرو:} قالب‌گیری پوسته ذوزنقه‌ای ۵ میلی‌متری از کامپوزیت شیشه-اپوکسی با رمپ جانبی $18^\circ$، نصب موتور \lr{BLDC} و باتری \lr{LiFePO4} زیر ارتفاع ۵۲ میلی‌متر و آزمایش استاتیکی عبور تایر خودروی سواری از روی ارابه برای اطمینان از عدم تغییرشکل ماندگار.
  \item \textbf{مونتاژ و کالیبراسیون قفل مغناطیسی پیوست \lr{F}:} نصب ۶ اتصال نئودیمیوم-ولکرو و سنجش گشتاور رهاسازی (\lr{Breakaway Torque $\approx 18$ N$\cdot$m}) به‌همراه آزمون کشش در باد جانبی برای تعیین آستانه استفاده از سیم‌های پایدارکننده (به‌ویژه در باد بالای \lr{6 m/s} مطابق نمودار پایداری فصل ۳).
  \item \textbf{تأیید خواص بصری و مادون قرمز نزدیک (پیوست \lr{B} و \lr{C}):} انتخاب پارچه تی‌شرت آستین‌بلند مشکی و شلوار جین آبی مات بدون چروک مسطح و سنجش بازتابش \lr{NIR} در طول‌موج \lr{850--910 nm} (بازه هدف ۴۰ تا ۶۰ درصد) در زوایای $45^\circ$ و $90^\circ$.
  \item \textbf{آزمون تصدیق میدانی (پیوست \lr{E}):} بررسی تکرارپذیری پوسچر پاها در نقطه مرجع (\lr{RP}) با دوربین پرسرعت، ارزیابی سطح مقطع راداری (\lr{RCS}) در باند \lr{76--81 GHz} و اجرای برخوردهای کنترلی پله‌ای در سرعت‌های ۲۰، ۴۰ و ۶۰ کیلومتر بر ساعت.
\end{enumerate}

\section{محدودیت‌ها و پیشنهادها برای کارهای آتی}
\begin{itemize}
  \item \textbf{شبیه‌سازی الکترومغناطیسی رادار و لیدار:} در این پروژه اعتبارسنجی حلقه بسته روی حسگر دوربین (\lr{RGB / YOLOv8-pose}) متمرکز بود. افزودن مدل بازتابش راداری (\lr{77 GHz RCS \& Micro-Doppler}) و ابرنقاط لیدار \lr{905 nm} می‌تواند تکمیل‌کننده حلقه بیرونی باشد.
  \item \textbf{تحلیل المان محدود صریح (\lr{Explicit FEM}) برخورد:} برای محاسبه دقیق تنش موضعی روی سپر و کاپوت خودرو در \lr{60 km/h}، اجرای شبیه‌سازی برخورد با نرم‌افزارهایی نظیر \lr{LS-DYNA} یا \lr{Abaqus} روی فایل \lr{assembly.step} تولیدشده توصیه می‌شود.
  \item \textbf{توسعه مدل آدمک کودک در حال دویدن:} با توجه به استخراج کامل ابعاد آدمک کودک از جدول \lr{A.1} استاندارد (قد \lr{1154 mm}، نقطه \lr{H} برابر \lr{607 mm} و انحنای ۱۲ درجه)، ساختار پارامتریک \lr{build123d} این پروژه به‌سادگی قابلیت تولید نسخه کودک را نیز دارد.
\end{itemize}

\begin{thebibliography}{9}
\begin{latin}
\bibitem{iso19206}
BSI / ISO, \textit{BS ISO 19206-2:2018 — Road vehicles — Test devices for target vehicles, vulnerable road users and other objects, for assessment of active safety functions — Part 2: Requirements for pedestrian targets}, British Standards Institution, 2018.

\bibitem{euroncap}
Euro NCAP, \textit{Test Protocol — AEB VRU Systems (Pedestrian & Cyclist)}, European New Car Assessment Programme, Version 4.x, 2023--2025.

\bibitem{deb2002}
K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan, ``A fast and elitist multiobjective genetic algorithm: NSGA-II,'' \textit{IEEE Transactions on Evolutionary Computation}, vol. 6, no. 2, pp. 182--197, 2002.

\bibitem{boothroyd}
G. Boothroyd, P. Dewhurst, and W. A. Knight, \textit{Product Design for Manufacture and Assembly}, 3rd ed., CRC Press, 2010.

\bibitem{yolov8}
G. Jocher, A. Chaurasia, and J. Qiu, \textit{Ultralytics YOLOv8 Pose Estimation Framework}, GitHub Repository, 2023--2026.

\bibitem{build123d}
R. Gumyr et al., \textit{build123d: A Python CAD Programming Library built on OpenCascade}, Open-Source Documentation, 2024--2026.

\bibitem{blender}
Blender Foundation, \textit{Blender 5.3.1 Open-Source 3D Creation Suite (EEVEE Rendering Engine)}, 2026.
\end{latin}
\end{thebibliography}

\appendix
\chapter{نقشه فایل‌های کد، پایگاه داده و خروجی‌های عددی پروژه}
تمامی کدهای منبع، جداول عددی، ۲۷ شکل و نقشه مهندسی و خروجی‌های اعتبارسنجی این پروژه به‌صورت ساختاریافته و تکرارپذیر در مخزن گیت‌هاب پروژه (\lr{github.com/mohammadfekri100-svg/iso-19206-pedestrian-target}) سازمان‌دهی شده‌اند. جدول~\ref{tab:repo_map} راهنمای دسترسی سریع به هر دسته از فایل‌ها را نشان می‌دهد.

\begin{table}[H]
\centering
\scriptsize
\caption{نقشه ساختار پوشه‌ها و فایل‌های کلیدی پروژه برای بازتولید نتایج و استفاده در ابزارهای تحلیلی}
\label{tab:repo_map}
\begin{latin}
\begin{tabular}{llp{6.6cm}}
\toprule
Directory / File & Scope & Contents \\
\midrule
\texttt{pt\_core/specs.py} & Core Specs & Normative BS ISO 19206-2:2018 Table A.1, Clause D.1/D.2, 6 scenarios \\
\texttt{cad\_gen/build\_pt\_cad.py} & CAD Engine & Hollow-shell \texttt{build123d} generator (STEP + 17 STLs + mass/CoM JSON) \\
\texttt{optimization/optimize\_pt.py} & Optimizer & Simplicity-first NSGA-II (3,024 evaluations, 4 mechanisms @ 60 km/h) \\
\texttt{blender/render\_scenario.py} & Renderer & Headless Blender 5.3.1 EEVEE renderer + ground-truth BBox/depth CSV \\
\texttt{data/exports/} & DB Exports & \texttt{evaluations.csv}, \texttt{pareto\_front.csv}, \texttt{cv\_summary.csv} (26 runs) \\
\texttt{data/ai\_export/} & AI Bundle & \texttt{AI\_MASTER\_DATA\_BUNDLE.json}, \texttt{AI\_REPORT\_CONTEXT.md}, 25 CSV tables \\
\texttt{jobs/done/} & Cloud CV & Frame-by-frame \texttt{colab\_results.csv}, \texttt{metrics\_summary.json}, \texttt{plots.png} \\
\texttt{docs/figures/} & Visuals & 27 figures: \texttt{fig00}--\texttt{fig22} + 4 CAD blueprints (\texttt{cad\_dwg01}--\texttt{04}) \\
\texttt{docs/report\_fa.pdf} & Final Report & Compiled Persian engineering report (\texttt{XeLaTeX} + \texttt{xepersian}) \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}
"""
    atomic_write(CHAP / "ch06_conclusion_roadmap.tex", ch06)
    print("Wrote complete Chapter 6 + References + Appendix -> docs/fa_chapters/ch06_conclusion_roadmap.tex")


def compile_xelatex():
    xe = shutil.which("xelatex") or ("/Library/TeX/texbin/xelatex" if Path("/Library/TeX/texbin/xelatex").exists() else None)
    if not xe:
        sys.exit("ERROR: xelatex not found.")
    for p in (1, 2, 3):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED! Tail of log:\n" + "\n".join(res.stdout.splitlines()[-28:]))
            sys.exit(1)
    pdf_p = DOCS / "report_fa.pdf"
    print(f"SUCCESS: Final Phase 5 compiled -> {pdf_p} ({pdf_p.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    build_ch06()
    fix_bidi(CHAP / "ch06_conclusion_roadmap.tex")
    compile_xelatex()
