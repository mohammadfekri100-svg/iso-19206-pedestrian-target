#!/usr/bin/env python3
"""
Atomically inject the Two-Tier Closed-Loop Design Optimization & Multi-Account Colab
architecture section (with TikZ diagram, comparison table, and pgfplots Pareto chart)
into docs/report.tex, then compile to docs/report.pdf with a progress bar.
"""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
REPORT = DOCS / "report.tex"
BACKUP = DOCS / "report.tex.pre_loop.bak"

BEGIN_MARK = "% --- BEGIN CLOSED LOOP OPT SECTION ---"
END_MARK = "% --- END CLOSED LOOP OPT SECTION ---"

SECTION_TEX = r"""% --- BEGIN CLOSED LOOP OPT SECTION ---
\section{معماری حلقه بسته بهینه‌سازی طراحی و پردازش توزیع‌شده}

به‌منظور دستیابی سیستماتیک به مدل سه‌بعدی (\lr{CAD}) بهینه پیش از ساخت فیزیکی، فرآیند طراحی در قالب یک \textbf{حلقه بسته دوسطحی (\lr{Two-Tier Design-in-the-Loop})} سازمان‌دهی شده است. در این معماری، سه کانسپت مکانیکی پایه (چهارمیله‌ای، تسمه‌ای/کابلی و سرووهای مستقل) به‌صورت هم‌زمان وارد چرخه بهینه‌سازی می‌شوند تا بهترین مصالحه میان کمینه آسیب برخورد ($J_1$)، سادگی مونتاژ ($J_2$)، کمینه هزینه ($J_3$) و قابلیت تشخیص توسط سیستم بینایی ماشین حاصل گردد.

\subsection{مقایسه سه معماری پایه در ورود به حلقه بهینه‌سازی}
جدول~\ref{tab:mech_concepts} ویژگی‌های اولیه، نقاط قوت و چالش‌های هر سه مکانیزم کاندیدا را پیش از شروع تکرارهای بهینه‌سازی مقایسه می‌کند.

\begin{table}[h!]
\centering
\caption{مقایسه سه معماری پایه آدمک عابر پیاده در حلقه بهینه‌سازی طراحی}
\label{tab:mech_concepts}
\renewcommand{\arraystretch}{1.4}
\begin{tabular}{|p{3.0cm}|p{3.2cm}|p{3.2cm}|p{4.8cm}|}
\hline
\textbf{معماری مکانیزم} & \textbf{محل نصب محرک} & \textbf{نقاط قوت کلیدی} & \textbf{چالش اصلی در حلقه اعتبارسنجی} \\ \hline
\textbf{مکانیزم \lr{A}:} چهارمیله‌ای (\lr{4-Bar}) & پایین، روی \lr{Target Carrier} ($z_m \approx 0$) & کمترین هزینه ($J_3$)، کمترین آسیب به خودرو ($J_1$)، ساختار ساده & انحراف احتمالی مسیر زانو از منحنی پیوست \lr{D} و اثر آن بر \lr{YOLOv8-Pose} \\ \hline
\textbf{مکانیزم \lr{B}:} انتقال تسمه‌ای/کابلی & پایین، روی \lr{Target Carrier} ($z_m \approx 0$) & توازن عالی بین ایمنی برخورد ($J_1$) و دقت سینماتیک پیوست \lr{D} & افزایش تعداد قطعات، نیاز به تنظیم کشش و زمان مونتاژ بالاتر ($J_2$) \\ \hline
\textbf{مکانیزم \lr{C}:} سرووهای مستقل در مفاصل & داخل مفاصل ران و زانو ($z_m \approx 0.5\text{--}0.9\,\text{m}$) & تطابق نزدیک به $100\%$ با پیوست \lr{D} و کنترل نرم‌افزاری ساده & جریمه سنگین جرم صلب در ارتفاع بالا در تابع آسیب برخورد ($J_1$) و هزینه بالاتر \\ \hline
\end{tabular}
\end{table}

\subsection{الگوریتم حلقه بسته دوسطحی و مدیریت چنداکانته \lr{Google Colab}}
اجرای مستقیم الگوریتم ژنتیک روی رندرینگ سه‌بعدی و شبکه‌های عصبی از نظر زمانی پرهزینه است. همچنین محدودیت سهمیه پردازنده گرافیکی (\lr{GPU Quota}) در نسخه رایگان \lr{Google Colab} نیازمند یک ساختار توزیع‌شده و بدون وابستگی به یک اکانت واحد است. بدین منظور، معماری زیر پیاده‌سازی شده است:
\begin{enumerate}
    \item \textbf{حلقه داخلی سریع (روی سیستم محلی):} الگوریتم ژنتیک چندهدفه \lr{NSGA-II} طی چند ثانیه روی مدل‌های تحلیلی $J_1, J_2, J_3$ اجرا شده و $3$ تا $5$ کاندیدای برتر جبهه پارتو را برای هر مکانیزم انتخاب می‌کند.
    \item \textbf{تولید پارامتریک و صف کار (\lr{Job Queue}):} اسکریپت \lr{Blender} هندسه و سینماتیک هر کاندیدا را از فایل \lr{design\_params.json} خوانده، ویدیو و فایل حقیقت زمینه را تولید می‌کند و بلیط کار را در پوشه اشتراکی درایو (\lr{jobs/pending/}) قرار می‌دهد.
    \item \textbf{چرخش بدون تداخل میان چند اکانت \lr{Colab}:} پوشه مشترک درایو به‌صورت میان‌بر (\lr{Shortcut}) در ریشه \lr{MyDrive} تمامی اکانت‌ها قرار می‌گیرد. هر اکانت کولب پس از اجرا، اولین بلیط آزاد را با ایجاد فایل قفل (\lr{jobs/running/*.lock}) رزرو کرده، \lr{YOLOv8m-Pose} را اجرا می‌کند و خروجی را در \lr{jobs/done/} ثبت می‌نماید. در صورت اتمام سهمیه \lr{GPU} یک اکانت، اکانت بعدی بدون انجام کار تکراری ادامه صف را پردازش می‌کند.
    \item \textbf{بازخورد، ثبت در \lr{GitHub} و همگرایی:} سیستم محلی نتایج تکمیل‌شده را دریافت، در مخزن \lr{GitHub} ثبت کرده و در صورت نقض قید بینایی ماشین ($\overline{\text{Conf}} < 0.70$ یا $\text{RMSE}_\theta > 5^\circ$)، جریمه لازم را برای دور بعدی \lr{NSGA-II} اعمال می‌کند.
\end{enumerate}

شکل~\ref{fig:closed_loop_arch} جریان کامل داده میان سیستم محلی، مخزن گیت‌هاب، درایو اشتراکی و کارگران چنداکانته کولب را نشان می‌دهد.

\begin{figure}[h!]
\centering
\begin{tikzpicture}[
    node distance=0.85cm and 0.7cm,
    mac/.style={rectangle, draw=blue!65!black, fill=blue!6, thick, text width=3.7cm, minimum height=1.15cm, align=center, rounded corners=3pt, font=\footnotesize},
    cloud/.style={rectangle, draw=teal!65!black, fill=teal!6, thick, text width=3.7cm, minimum height=1.15cm, align=center, rounded corners=3pt, font=\footnotesize},
    worker/.style={rectangle, draw=orange!75!black, fill=orange!10, thick, text width=3.7cm, minimum height=1.15cm, align=center, rounded corners=3pt, font=\footnotesize},
    dec/.style={diamond, aspect=2.1, draw=purple!70!black, fill=purple!8, thick, text width=2.8cm, align=center, font=\footnotesize, inner sep=1pt},
    arrow/.style={-{Stealth[scale=1.05]}, thick, draw=black!75}
]

% ردیف اول: حلقه داخلی و تولید روی مک
\node[mac] (nsga) {\rl{حلقه داخلی (\lr{NSGA-II})}\\ \rl{تولید کاندیداهای مکانیزم \lr{A, B, C}}};
\node[mac, left=of nsga] (blender) {\rl{رندر پارامتریک \lr{Blender}}\\ \rl{تولید ویدیو و \lr{ground\_truth}}};
\node[cloud, left=of blender] (queue) {\rl{صف کار درایو اشتراکی}\\ \rl{(\lr{jobs/pending} + \lr{GitHub})}};

% ردیف دوم: کارگران چنداکانته کولب و بازخورد
\node[worker, below=1.15cm of queue] (colab) {\rl{اکانت‌های متوالی \lr{Colab GPU}}\\ \rl{قفل اتمیک و اجرای \lr{YOLOv8-Pose}}};
\node[cloud, right=of colab] (done) {\rl{نتایج تکمیل‌شده (\lr{jobs/done})}\\ \rl{ثبت در \lr{GitHub} و \lr{EXPERIMENTS}}};
\node[dec, right=of done] (check) {\rl{ارضاء قیود \lr{CV}}\\ \rl{و همگرایی؟}};

% خروجی نهایی
\node[mac, below=1.0cm of check, draw=green!55!black, fill=green!8] (final) {\rl{انتخاب نقطه زانو (\lr{Knee Point})}\\ \rl{خروجی \lr{CAD} نهایی بهینه}};

% اتصالات
\draw[arrow] (nsga) -- (blender);
\draw[arrow] (blender) -- node[above, font=\scriptsize] {\rl{\lr{rclone}}} (queue);
\draw[arrow] (queue) -- node[right, font=\scriptsize, xshift=2pt] {\rl{اکانت ۱، ۲، ...}} (colab);
\draw[arrow] (colab) -- (done);
\draw[arrow] (done) -- (check);
\draw[arrow] (check) -- node[right, font=\scriptsize, xshift=2pt] {\rl{خیر (اعمال جریمه و دور بعد)}} (nsga);
\draw[arrow] (check) -- node[right, font=\scriptsize, xshift=2pt] {\rl{بله}} (final);

\end{tikzpicture}
\caption{معماری حلقه بسته دوسطحی بهینه‌سازی طراحی با صف کار اشتراکی برای چرخش میان چند اکانت \lr{Google Colab}}
\label{fig:closed_loop_arch}
\end{figure}

\subsection{تحلیل جبهه پارتو و انتخاب نقطه زانو (\lr{Knee Point})}
در پایان اجرای حلقه بهینه‌سازی، مجموعه پاسخ‌های نامغلوب (\lr{Non-dominated Solutions}) هر سه مکانیزم در فضای اهداف $J_1$ (شاخص بی‌بعد آسیب برخورد)، $J_2$ (زمان مونتاژ) و $J_3$ (هزینه کل) رسم می‌شود. شکل~\ref{fig:pareto_concepts} نمای تحلیلی جبهه پارتوی مورد انتظار در صفحه دوهدفه‌ی «آسیب برخورد در برابر هزینه کل» را نشان می‌دهد که در آن مکانیزم \lr{B} (انتقال تسمه‌ای با موتور پایینی) بهترین توازن را در ناحیه نقطه زانو ایجاد می‌کند و مکانیزم \lr{C} به‌دلیل جرم صلب در ارتفاع بالا در ناحیه آسیب بالاتر قرار می‌گیرد.

\begin{figure}[h!]
\centering
\begin{tikzpicture}
\begin{axis}[
    width=0.86\textwidth,
    height=6.4cm,
    xlabel={\rl{شاخص بی‌بعد آسیب برخورد به خودرو ($J_1$) — مقدار کمتر بهتر است}},
    ylabel={\rl{هزینه کل چرخه آزمون ($J_3$) [میلیون تومان]}},
    xmin=0.1, xmax=1.05,
    ymin=10, ymax=65,
    grid=both,
    grid style={dashed, gray!30},
    legend pos=north east,
    legend style={font=\footnotesize, cells={anchor=east}},
    tick label style={font=\footnotesize},
    label style={font=\small}
]

% کاندیداهای مکانیزم A (چهارمیله‌ای)
\addplot[only marks, mark=square*, mark size=2.8pt, color=blue!75!black] coordinates {
    (0.24, 18) (0.28, 16) (0.33, 14.5) (0.39, 13.5)
};
\addlegendentry{\rl{مکانیزم \lr{A} (چهارمیله‌ای — موتور پایینی)}}

% کاندیداهای مکانیزم B (تسمه‌ای/کابلی)
\addplot[only marks, mark=*, mark size=3.0pt, color=teal!75!black] coordinates {
    (0.21, 29) (0.25, 24.5) (0.31, 21.5) (0.38, 19.5)
};
\addlegendentry{\rl{مکانیزم \lr{B} (تسمه‌ای/کابلی — موتور پایینی)}}

% کاندیداهای مکانیزم C (سروو در مفصل)
\addplot[only marks, mark=triangle*, mark size=3.5pt, color=red!75!black] coordinates {
    (0.68, 56) (0.74, 49) (0.81, 44) (0.89, 41)
};
\addlegendentry{\rl{مکانیزم \lr{C} (سروو مستقل در مفاصل)}}

% منحنی جبهه پارتو ترکیبی (پاسخ‌های نامغلوب)
\addplot[color=black!75, thick, dashed, smooth] coordinates {
    (0.21, 29) (0.25, 24.5) (0.28, 16) (0.33, 14.5) (0.39, 13.5)
};
\addlegendentry{\rl{جبهه پارتو (\lr{Pareto Front})}}

% برجسته‌سازی نقطه زانو (Knee Point)
\addplot[only marks, mark=o, mark size=6.5pt, very thick, color=orange!85!black] coordinates {
    (0.25, 24.5)
};
\node[fill=white, draw=orange!80!black, rounded corners=2pt, font=\scriptsize, anchor=west] at (axis cs:0.28, 28) {\rl{نقطه زانو (\lr{Knee Point}): توازن بهینه $J_1, J_3$ و دقت \lr{CV}}};
\draw[-{Stealth[scale=0.9]}, orange!85!black, thick] (axis cs:0.28, 27.2) -- (axis cs:0.258, 25.1);

% ناحیه غیرمجاز CV (مثال جریمه روی مکانیزم A خیلی ساده)
\node[fill=red!6, draw=red!50!black, dashed, rounded corners=2pt, font=\scriptsize, align=center] at (axis cs:0.78, 28) {\rl{ناحیه جریمه برخورد}\\ \rl{(موتور در ارتفاع بالا)}};

\end{axis}
\end{tikzpicture}
\caption{نمای تحلیلی جبهه پارتو میان سه معماری پایه و موقعیت انتخاب نقطه زانو (\lr{Knee Point}) پس از اعمال قیود بینایی ماشین}
\label{fig:pareto_concepts}
\end{figure}
% --- END CLOSED LOOP OPT SECTION ---
"""


def progress_bar(step, total, label):
    pct = (step / total) * 100.0
    filled = int(28 * step // total)
    bar = "#" * filled + "-" * (28 - filled)
    sys.stdout.write(f"\r[{bar}] {pct:5.1f}% | {label:<42}")
    sys.stdout.flush()
    if step == total:
        sys.stdout.write("\n")


def ensure_preamble_packages(text: str) -> str:
    anchor = r"\usepackage{xepersian}"
    additions = []
    if r"\usepackage{tikz}" not in text:
        additions.append(r"\usepackage{tikz}")
    if "shapes.geometric" not in text:
        additions.append(r"\usetikzlibrary{shapes.geometric, arrows.meta, positioning}")
    if r"\usepackage{pgfplots}" not in text:
        additions.append(r"\usepackage{pgfplots}" + "\n" + r"\pgfplotsset{compat=1.18}")
    if r"\usepackage{amsmath}" not in text:
        additions.append(r"\usepackage{amsmath}")

    if additions and anchor in text:
        block = "\n".join(additions) + "\n"
        text = text.replace(anchor, block + anchor, 1)
    return text


def main():
    if not REPORT.exists():
        sys.exit(f"Error: {REPORT} not found.")

    total_steps = 4
    progress_bar(1, total_steps, "Backing up and updating docs/report.tex...")
    shutil.copy2(REPORT, BACKUP)
    text = REPORT.read_text(encoding="utf-8")
    text = ensure_preamble_packages(text)

    if BEGIN_MARK in text and END_MARK in text:
        pre = text.split(BEGIN_MARK)[0]
        post = text.split(END_MARK)[1]
        new_text = pre + SECTION_TEX.strip() + post
    elif r"\end{document}" in text:
        idx = text.rfind(r"\end{document}")
        new_text = text[:idx].rstrip() + "\n\n" + SECTION_TEX.strip() + "\n\n" + text[idx:]
    else:
        new_text = text.rstrip() + "\n\n" + SECTION_TEX.strip() + "\n"

    tmp = REPORT.with_name(".tmp_report_loop.tex")
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, REPORT)

    xelatex = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    if not Path(xelatex).exists():
        progress_bar(total_steps, total_steps, "Updated .tex (xelatex not found in PATH)")
        print("Compile docs/report.tex inside TeXstudio with XeLaTeX to view the PDF.")
        return

    for run_i in (1, 2):
        progress_bar(1 + run_i, total_steps, f"Compiling PDF with XeLaTeX (pass {run_i}/2)...")
        res = subprocess.run(
            [xelatex, "-interaction=nonstopmode", "report.tex"],
            cwd=DOCS,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if res.returncode != 0:
            sys.stdout.write("\n")
            print("XeLaTeX reported an error (last 25 lines of log):")
            print("\n".join(res.stdout.splitlines()[-25:]))
            sys.exit(res.returncode)

    progress_bar(4, total_steps, "PDF compiled successfully: docs/report.pdf")


if __name__ == "__main__":
    main()
