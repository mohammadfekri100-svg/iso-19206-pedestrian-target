#!/usr/bin/env python3
"""Insert Annex F breakaway engineering table, exploded render (fig36), and design window (fig37) into Ch 3."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHAP = DOCS / "fa_chapters" / "ch03_cad_mechanical.tex"

if not CHAP.exists():
    sys.exit(f"ERROR: {CHAP} not found.")

START = "% === ANNEX-F-BREAKAWAY-ANALYSIS-FIG36-37 ==="
END = "% === END-ANNEX-F-BREAKAWAY-ANALYSIS ==="

SECTION = r"""
% === ANNEX-F-BREAKAWAY-ANALYSIS-FIG36-37 ===
\section{تحلیل مهندسی و جانمایی انفجاری مکانیزم جدایش مغناطیسی (پیوست \lr{F})}
برای تضمین پایداری آدمک در شتاب‌گیری عادی ارابه ($a_{\max} = 2.5\,\mathrm{m/s^2}$ با ضریب اطمینان $SF = 1.5$) و هم‌زمان جدایش ایمن در لحظه برخورد، مکانیزم سوکت مغناطیسی تحت سه مد بارگذاری (کشش محوری با مدل تصاویر صفحه فولادی، برش روی پین‌های مخروطی $35^\circ$ و گشتاور واژگونی حول لبه فلنج $R_{\mathrm{pivot}} = 65\,\mathrm{mm}$) تحلیل و بهینه‌سازی شد. جدول~\ref{tab:breakaway_eng} و شکل‌های~\ref{fig:breakaway_exploded} و~\ref{fig:breakaway_window} نتایج نهایی طراحی با ۶ عدد آهنربای نئودیمیوم \lr{N52} به ابعاد $\varnothing20\times8\,\mathrm{mm}$ را نشان می‌دهند.

\begin{table}[H]
\centering
\caption{خلاصه محاسبات مهندسی و ارزیابی پنجره طراحی امن مکانیزم جدایش مغناطیسی (\lr{PT-Breakaway-Simulator})}
\label{tab:breakaway_eng}
\begin{tabular}{@{}lcc@{}}
\toprule
\textbf{پارامتر مهندسی} & \textbf{مقدار محاسبه‌شده} & \textbf{وضعیت / معیار} \\
\midrule
نیروی کشش محوری کل ($g = 0.25\,\mathrm{mm}$) & $459.76\,\mathrm{N}$ & ۶ عدد \lr{N52} ($\varnothing20\times8\,\mathrm{mm}$) \\
نیروی برش جدایش روی پین مخروطی $35^\circ$ & $529.57\,\mathrm{N}$ & جلوگیری از قفل مکانیکی (\lr{Jamming}) \\
گشتاور آستانه واژگونی ($R_{\mathrm{pivot}} = 65\,\mathrm{mm}$) & $29.88\,\mathrm{N\cdot m}$ & $\ge 20.25\,\mathrm{N\cdot m}$ (\lr{PASS}) \\
نیروی جانبی جدایش در ارتفاع مرکز جرم ($0.90\,\mathrm{m}$) & $33.20\,\mathrm{N}$ & $\le 80.0\,\mathrm{N}$ (\lr{PASS}) \\
\bottomrule
\end{tabular}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.82\textwidth]{figures/fig36_breakaway_socket_exploded.png}
\caption{نمای انفجاری سه‌بعدی مکانیزم جدایش مغناطیسی پیوست \lr{F} (خروجی \lr{Blender 5.3.1}) شامل فلنج پایه، ۶ آهنربای \lr{N52}، دو پین مخروطی برنجی $35^\circ$، سنسور اثر هال (\lr{GPIO6})، لایه تفلون $0.25\,\mathrm{mm}$، صفحه تماس فولادی و فلنج دکل کربنی.}
\label{fig:breakaway_exploded}
\end{figure}

\begin{figure}[H]
\centering
\includegraphics[width=0.96\textwidth]{figures/fig37_breakaway_design_window.png}
\caption{حساسیت نیروی کشش مغناطیسی به فاصله هوایی (چپ) و پنجره طراحی امن مکانیزم جدایش بر حسب شعاع فلنج تکیه‌گاه و نیروی کشش کل (راست)؛ نقطه طراحی نهایی دقیقاً در مرکز ناحیه امن قرار دارد.}
\label{fig:breakaway_window}
\end{figure}
% === END-ANNEX-F-BREAKAWAY-ANALYSIS ===
"""

txt = CHAP.read_text(encoding="utf-8")
if START in txt and END in txt:
    txt = re.sub(
        re.escape(START) + r".*?" + re.escape(END),
        lambda _: SECTION.strip(),
        txt,
        flags=re.DOTALL,
    )
else:
    txt = txt.rstrip() + "\n\n" + SECTION.strip() + "\n"

tmp = CHAP.with_name(f".tmp_{CHAP.name}")
tmp.write_text(txt, encoding="utf-8")
os.replace(tmp, CHAP)
print(f"Updated {CHAP.relative_to(ROOT)}")

xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
for p in (1, 2):
    r = subprocess.run(
        [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
        cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    if r.returncode != 0:
        print(f"XeLaTeX pass {p} FAILED:\n" + "\n".join(r.stdout.splitlines()[-20:]))
        sys.exit(1)

pdf = DOCS / "report_fa.pdf"
print(f"SUCCESS: Recompiled {pdf.relative_to(ROOT)} ({pdf.stat().st_size / (1024*1024):.2f} MB)")
