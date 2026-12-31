#!/usr/bin/env python3
r"""
Phase 3 & 4 (Final Corporate Release):
1. Detect Thuluth (ثلث) or Moalla calligraphic Persian font on macOS for the cover page.
2. Redesign the cover page in docs/report_fa.tex as a corporate engineering deliverable:
   - University/Faculty double logo (docs/assets/logo_uni_double.png) at top
   - Fekri logo (docs/assets/logo_fekri.jpg) separated at bottom-left
   - Corporate Document Control Block (Doc ID, Rev 3.0, Status, Author)
3. Insert fig29_electrical_in_mechanical_cad.png with 4-part \figanalysis into Chapter 6.
4. Fix all remaining XeLaTeX warnings (missing U+2022 bullet, headheight), compile 3 passes.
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
TEX = DOCS / "report_fa.tex"


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def pick_cover_font() -> str:
    if not shutil.which("fc-list"):
        return "Amiri"
    out = subprocess.run(["fc-list", ":lang=fa", "family"], capture_output=True, text=True).stdout
    fams = sorted({line.split(",")[0].strip() for line in out.splitlines() if line.strip()})
    # Priority: explicit Thuluth/Sols -> Moalla (closest prestigious Persian calligraphic title font) -> MRT_Diwani -> Amiri
    for kw in ("thuluth", "sols", "moalla", "mrt_diwani normal", "amiri"):
        for f in fams:
            if kw in f.lower():
                return f
    return "Amiri"


def update_cover_and_fix_warnings(cover_font: str):
    txt = TEX.read_text(encoding="utf-8")

    # 1. Define \coverfont in preamble (idempotent)
    font_def = f"\\defpersianfont\\coverfont[Scale=1.15,AutoFakeBold=1.8]{{{cover_font}}}"
    if r"\defpersianfont\coverfont" in txt:
        txt = re.sub(r"\\defpersianfont\\coverfont\[[^\]]*\]\{[^}]*\}", font_def, txt)
    else:
        txt = txt.replace(r"\begin{document}", font_def + "\n\n" + r"\begin{document}", 1)

    # 2. Ensure headheight >= 26pt to remove fancyhdr warnings
    txt = re.sub(r"\\setlength\{\\headheight\}\{[^}]+\}", r"\\setlength{\\headheight}{26pt}", txt)

    # 3. Replace titlepage block with Corporate Cover Page (separated logos + Thuluth/Moalla typography + Document Control)
    new_cover = r"""\begin{titlepage}
\thispagestyle{empty}
\begin{tikzpicture}[remember picture, overlay]
  % Outer & inner corporate frame
  \draw[line width=2.2pt, navy]
    ([xshift=1.2cm,yshift=-1.2cm]current page.north west) rectangle
    ([xshift=-1.2cm,yshift=1.2cm]current page.south east);
  \draw[line width=0.6pt, tealeng]
    ([xshift=1.42cm,yshift=-1.42cm]current page.north west) rectangle
    ([xshift=-1.42cm,yshift=1.42cm]current page.south east);
  % Top accent bar
  \fill[navy] ([xshift=1.42cm,yshift=-1.42cm]current page.north west) rectangle
    ([xshift=-1.42cm,yshift=-1.78cm]current page.north east);
\end{tikzpicture}

\vspace*{0.4cm}

% TOP: University & Faculty Double Logo (Separated from Fekri Logo)
\begin{center}
  \includegraphics[height=2.55cm]{assets/logo_uni_double.png}
\end{center}

\vspace{0.35cm}
\begin{center}
  {\coverfont\Large\color{tealeng} گزارش جامع طراحی مهندسی، ساخت و اعتبارسنجی صنعتی}\\[0.55cm]
  {\coverfont\Huge\bfseries\color{navy} طراحی و بهینه‌سازی آدمک عابر پیاده مفصل‌دار\\[0.30cm]
  و ارابه کم‌ارتفاع آزمون \lr{AEB VRU}}\\[0.45cm]
  {\coverfont\large\color{slate} منطبق بر استاندارد \lr{BS ISO 19206-2:2018} --- نسخه آماده ساخت \lr{(v03 Fabrication-Ready)}}\\[0.35cm]
  \rule{0.78\textwidth}{1.2pt}
\end{center}

\vspace{0.45cm}
\begin{center}
  {\coverfont\normalsize\color{navy}
  شامل طراحی مکانیکی پارامتریک \lr{(build123d)}، بهینه‌سازی چندهدفه \lr{(NSGA-II)}،\\[0.18cm]
  اعتبارسنجی حلقه بسته بینایی ماشین \lr{(Blender + YOLOv8-pose)}، طراحی برد \lr{PCB (KiCad 10)}،\\[0.18cm]
  فریم‌ور کنترل \lr{(ESP32-S3)} و مدل اقتصادی تعمیرات بازار ایران}
\end{center}

\vspace{0.75cm}

% Corporate Document Control Block
\begin{center}
\renewcommand{\arraystretch}{1.38}
\begin{tabular}{|>{\columncolor{softbg}\bfseries\color{navy}}p{3.6cm}|p{9.2cm}|}
\hline
کد سند مهندسی & \lr{DOC-PT-ISO19206-2026-R03} \\ \hline
نسخه و وضعیت سند & نسخه \lr{3.0} --- نهایی و آماده ساخت کارگاهی \lr{(Release for Fabrication)} \\ \hline
طراح و نگارنده & محمدرضا فکری \\ \hline
مرجع استاندارد & \lr{BS ISO 19206-2:2018} و پروتکل \lr{Euro NCAP AEB VRU} \\ \hline
تاریخ انتشار & دی‌ماه ۱۴۰۵ (\lr{December 2026}) \\ \hline
\end{tabular}
\end{center}

\vfill

% BOTTOM: Fekri Logo separated at bottom-left + Engineering Seal text at bottom-right
\noindent
\begin{minipage}[b]{0.58\textwidth}
  \raggedleft
  {\coverfont\large\color{navy} واحد تحقیق، توسعه و مهندسی کنترل}\\[0.12cm]
  {\small\color{slate} مخزن کد، نقشه‌های \lr{CAD/PCB} و داده‌های بازتولیدپذیر:}\\
  {\footnotesize\lr{\texttt{github.com/mohammadfekri100-svg/iso-19206-pedestrian-target}}}
\end{minipage}\hfill
\begin{minipage}[b]{0.36\textwidth}
  \raggedright
  \includegraphics[height=2.15cm]{assets/logo_fekri.jpg}
\end{minipage}
\vspace{0.35cm}
\end{titlepage}"""

    # Make sure tikz is loaded in preamble
    if r"\usepackage{tikz}" not in txt:
        txt = txt.replace(r"\usepackage{graphicx}", r"\usepackage{graphicx}" + "\n" + r"\usepackage{tikz}", 1)

    new_txt, n = re.subn(r"\\begin\{titlepage\}[\s\S]*?\\end\{titlepage\}", lambda _: new_cover, txt, count=1)
    assert n == 1, "Could not find existing titlepage block in docs/report_fa.tex"
    atomic_write(TEX, new_txt)
    print(f"Updated corporate cover page in docs/report_fa.tex using font: {cover_font}")


def insert_fig29_into_ch05b():
    ch_p = CHAP / "ch05b_electrical_iran_cost.tex"
    txt = ch_p.read_text(encoding="utf-8")
    marker = "% === BLENDER-ELEC-IN-MECH-FIG29 ==="
    if marker in txt:
        print("Chapter 6 already contains fig29.")
        return

    blk = r"""
% === BLENDER-ELEC-IN-MECH-FIG29 ===
برای نمایش دقیق یکپارچه‌سازی فیزیکی میان طراحی مکانیکی (فصل ۳) و طراحی الکترونیک، شکل~\ref{fig:elec_in_mech_cad} رندر گرافیکی سه‌بعدی برش‌خورده (\lr{Cutaway}) از جایگذاری واقعی تمامی قطعات برقی درون شاسی توخالی \lr{v03} را در موتور \lr{Blender 5.3.1} نشان می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig29_electrical_in_mechanical_cad.png}
\caption{رندر گرافیکی سه‌بعدی در \lr{Blender 5.3.1} از جایگذاری قطعات الکتریکی درون شاسی مکانیکی \lr{v03}: نمای ایزومتریک برش‌خورده (چپ) و نمای داخلی از بالا شامل بانک ۸ سلولی \lr{LiFePO4}، برد \lr{PCB}، موتور \lr{BLDC}، درایور \lr{FOC}، کلید \lr{E-Stop} و سوکت ۶ آهنربایی پیوست \lr{F} (راست).}
\label{fig:elec_in_mech_cad}
\end{figure}

\figanalysis
{این تصویر گرافیکی برای تأیید چشمی عدم تداخل فیزیکی میان قطعات برقی و ریب‌های مکانیکی شاسی ارابه و همچنین ارائه یک نقشه راهنمای مونتاژ کارگاهی (\lr{Assembly Guide}) در گزارش شرکتی درج شده است.}
{در هر دو نمای ایزومتریک و بالایی، پوسته توخالی با چهار ریب تقویتی خاکستری، ۸ سلول استوانه‌ای سبز رنگ \lr{32700 LiFePO4} در سمت راست، برد سبز \lr{PT-CTRL-REV1} (همراه با شیلد \lr{ESP32-S3}، رله آبی و کانکتور زرد \lr{XT60}) در بالا-چپ، موتور آبی \lr{24V BLDC} و درایور نارنجی \lr{FOC} در پایین-چپ، کلید قرمز \lr{E-Stop} و سوکت آلومینیومی با ۶ آهنربای قرمز پیوست \lr{F} به‌وضوح تفکیک شده‌اند.}
{تمامی اجزای سنگین برقی درون ارتفاع مفید زیر \lr{52 mm} محصور شده و با کابل‌های کوتاه جریان بالا (مسیر قرمز و مشکی) به یکدیگر متصل هستند؛ ضمن آنکه محورهای فولادی چرخ‌ها با فاصله ایمن از باتری و برد عبور می‌کنند.}
{یکپارچه‌سازی مکانیک و الکتریکال در مدل نهایی \lr{v03} بدون هیچ برخورد هندسی نهایی شده و مرکز ثقل کل سامانه در ارتفاع \lr{0.224 m} تثبیت گردیده است که هم پایداری حرکتی ارابه و هم مصونیت الکترونیک در برخوردهای \lr{60 km/h} را تضمین می‌کند.}
"""
    anchor = r"\section{مدل‌سازی دقیق اقتصادی و هزینه تعمیرات در بازار ایران"
    assert anchor in txt, "Anchor not found in ch05b_electrical_iran_cost.tex"
    txt = txt.replace(anchor, blk + "\n" + anchor, 1)
    atomic_write(ch_p, txt)
    print("Inserted fig29 + 4-part analysis into ch05b_electrical_iran_cost.tex")


def sanitize_all_tex_files():
    for p in [TEX] + sorted(CHAP.glob("*.tex")):
        txt = p.read_text(encoding="utf-8")
        # Remove missing Unicode bullet U+2022 that triggers Amiri font warning
        if "•" in txt:
            txt = txt.replace("•", r"\textbullet ")
            atomic_write(p, txt)
            print(f"Replaced U+2022 bullet in {p.name}")


def compile_final_pdf():
    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2, 3):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED! Tail of log:\n" + "\n".join(res.stdout.splitlines()[-28:]))
            sys.exit(1)
    pdf = DOCS / "report_fa.pdf"
    print(f"SUCCESS: Final Corporate Report compiled (3 passes) -> {pdf} ({pdf.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    cfont = pick_cover_font()
    update_cover_and_fix_warnings(cfont)
    insert_fig29_into_ch05b()
    sanitize_all_tex_files()
    compile_final_pdf()
