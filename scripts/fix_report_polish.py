#!/usr/bin/env python3
r"""
Fix all 5 layout & typography issues in docs/report_fa.tex:
1. Switch entire report (body + cover) to XB Zar from ~/Desktop/latex (copied to docs/fonts/).
2. Fix missing-glyph square boxes in TOC frontmatter page numbers (\pagenumbering{harfi}).
3. Tighten cover page spacing so it fits strictly on 1 page.
4. Change version cell to just "نسخه ۳" (nothing after it).
5. Fix fancyhdr left/right header overlap with compact \footnotesize headers + short chapter running titles.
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
FONTS_DIR = DOCS / "fonts"
TEX = DOCS / "report_fa.tex"
FONTS_DIR.mkdir(parents=True, exist_ok=True)


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def find_and_copy_xb_zar() -> dict:
    """Locate XB Zar font files in ~/Desktop (especially latex folder) and copy to docs/fonts/."""
    desktop = Path.home() / "Desktop"
    candidates = []
    # Prioritize folders named *latex* on Desktop
    for d in sorted(desktop.glob("*")):
        if d.is_dir() and "latex" in d.name.lower():
            candidates.extend(d.rglob("*.ttf"))
            candidates.extend(d.rglob("*.otf"))
    if not candidates:
        candidates.extend(desktop.rglob("*zar*.ttf"))
        candidates.extend(desktop.rglob("*Zar*.ttf"))

    zar_files = [p for p in candidates if "zar" in p.name.lower()]
    if not zar_files:
        print("WARNING: XB Zar not found in ~/Desktop/latex; falling back to system font name 'XB Zar'.")
        return {"mode": "system", "name": "XB Zar"}

    copied = {}
    for p in zar_files:
        dst = FONTS_DIR / p.name
        shutil.copy2(p, dst)
        low = p.name.lower()
        if "bd" in low or "bold" in low:
            if "it" in low or "ob" in low:
                copied["bolditalic"] = p.name
            else:
                copied["bold"] = p.name
        elif "it" in low or "ob" in low:
            copied["italic"] = p.name
        else:
            copied["regular"] = p.name

    # Fallback if regular wasn't matched cleanly
    if "regular" not in copied:
        copied["regular"] = zar_files[0].name
    print(f"Found & copied XB Zar fonts to docs/fonts/: {copied}")
    return {"mode": "path", **copied}


def build_font_opts(finfo: dict, scale: str = "1.05") -> tuple[str, str]:
    if finfo["mode"] == "system":
        return f"[Scale={scale}]", "XB Zar"
    opts = [f"Path=fonts/", f"Scale={scale}"]
    if "bold" in finfo:
        opts.append(f"BoldFont={finfo['bold']}")
    else:
        opts.append("AutoFakeBold=1.8")
    if "italic" in finfo:
        opts.append(f"ItalicFont={finfo['italic']}")
    else:
        opts.append("AutoFakeSlant=0.15")
    if "bolditalic" in finfo:
        opts.append(f"BoldItalicFont={finfo['bolditalic']}")
    return "[" + ",".join(opts) + "]", finfo["regular"]


def patch_report_tex(finfo: dict):
    txt = TEX.read_text(encoding="utf-8")

    # 1. Switch \settextfont and \coverfont to XB Zar
    body_opts, body_font = build_font_opts(finfo, scale="1.05")
    cov_opts, cov_font = build_font_opts(finfo, scale="1.10")

    txt = re.sub(
        r"\\settextfont(?:\[[^\]]*\])?\{[^}]+\}",
        lambda _: f"\\settextfont{body_opts}{{{body_font}}}",
        txt,
    )
    if r"\defpersianfont\coverfont" in txt:
        txt = re.sub(
            r"\\defpersianfont\\coverfont(?:\[[^\]]*\])?\{[^}]+\}",
            lambda _: f"\\defpersianfont\\coverfont{cov_opts}{{{cov_font}}}",
            txt,
        )
    else:
        txt = txt.replace(r"\begin{document}", f"\\defpersianfont\\coverfont{cov_opts}{{{cov_font}}}\n\n" + r"\begin{document}", 1)

    # 2. Fix square boxes in TOC frontmatter page numbers: roman -> harfi (الف، ب، ج)
    txt = txt.replace(r"\pagenumbering{roman}", r"\pagenumbering{harfi}")

    # 3. Fix fancyhdr left/right overlap (use compact \footnotesize headers)
    txt = re.sub(
        r"\\fancyhead\[R\]\{[^\n]*\}",
        r"\\fancyhead[R]{\\footnotesize\\color{navy} طراحی آدمک عابر پیاده (\\lr{BS ISO 19206-2})}",
        txt,
    )
    txt = re.sub(
        r"\\fancyhead\[L\]\{[^\n]*\}",
        r"\\fancyhead[L]{\\footnotesize\\color{slate}\\leftmark}",
        txt,
    )
    txt = re.sub(
        r"\\fancyhead\[RO,LE\]\{[^\n]*\}",
        r"\\fancyhead[RO,LE]{\\footnotesize\\color{navy} طراحی آدمک عابر پیاده (\\lr{BS ISO 19206-2})}",
        txt,
    )
    txt = re.sub(
        r"\\fancyhead\[LO,RE\]\{[^\n]*\}",
        r"\\fancyhead[LO,RE]{\\footnotesize\\color{slate}\\leftmark}",
        txt,
    )

    # 4. Compact 1-page cover with XB Zar + "نسخه ۳" only
    compact_cover = r"""\begin{titlepage}
\thispagestyle{empty}
\begin{tikzpicture}[remember picture, overlay]
  \draw[line width=2.0pt, navy]
    ([xshift=1.2cm,yshift=-1.2cm]current page.north west) rectangle
    ([xshift=-1.2cm,yshift=1.2cm]current page.south east);
  \draw[line width=0.6pt, tealeng]
    ([xshift=1.40cm,yshift=-1.40cm]current page.north west) rectangle
    ([xshift=-1.40cm,yshift=1.40cm]current page.south east);
  \fill[navy] ([xshift=1.40cm,yshift=-1.40cm]current page.north west) rectangle
    ([xshift=-1.40cm,yshift=-1.72cm]current page.north east);
\end{tikzpicture}

\vspace*{0.15cm}

% TOP: University & Faculty Double Logo
\begin{center}
  \includegraphics[height=2.15cm]{assets/logo_uni_double.png}
\end{center}

\vspace{0.20cm}
\begin{center}
  {\coverfont\large\color{tealeng} گزارش جامع طراحی مهندسی، ساخت و اعتبارسنجی صنعتی}\\[0.35cm]
  {\coverfont\LARGE\bfseries\color{navy} طراحی و بهینه‌سازی آدمک عابر پیاده مفصل‌دار\\[0.18cm]
  و ارابه کم‌ارتفاع آزمون \lr{AEB VRU}}\\[0.30cm]
  {\coverfont\normalsize\color{slate} منطبق بر استاندارد \lr{BS ISO 19206-2:2018}}\\[0.22cm]
  \rule{0.76\textwidth}{1.0pt}
\end{center}

\vspace{0.25cm}
\begin{center}
  {\coverfont\small\color{navy}
  شامل طراحی مکانیکی پارامتریک \lr{(build123d)}، بهینه‌سازی چندهدفه \lr{(NSGA-II)}،\\[0.12cm]
  اعتبارسنجی حلقه بسته بینایی ماشین \lr{(Blender + YOLOv8-pose)}، طراحی برد \lr{PCB (KiCad 10)}،\\[0.12cm]
  فریم‌ور کنترل \lr{(ESP32-S3)} و مدل اقتصادی تعمیرات بازار ایران}
\end{center}

\vspace{0.45cm}

% Corporate Document Control Block
\begin{center}
\renewcommand{\arraystretch}{1.28}
\begin{tabular}{|>{\columncolor{softbg}\bfseries\color{navy}}p{3.6cm}|p{9.0cm}|}
\hline
کد سند مهندسی & \lr{DOC-PT-ISO19206-2026-R03} \\ \hline
نسخه سند & نسخه ۳ \\ \hline
طراح و نگارنده & محمدرضا فکری \\ \hline
مرجع استاندارد & \lr{BS ISO 19206-2:2018} و پروتکل \lr{Euro NCAP AEB VRU} \\ \hline
تاریخ انتشار & دی‌ماه ۱۴۰۵ (\lr{December 2026}) \\ \hline
\end{tabular}
\end{center}

\vfill

% BOTTOM: Fekri Logo separated at bottom-left
\noindent
\begin{minipage}[b]{0.58\textwidth}
  \raggedleft
  {\coverfont\normalsize\bfseries\color{navy} واحد تحقیق، توسعه و مهندسی کنترل}\\[0.10cm]
  {\footnotesize\color{slate} مخزن کد، نقشه‌های \lr{CAD/PCB} و داده‌های بازتولیدپذیر:}\\
  {\scriptsize\lr{\texttt{github.com/mohammadfekri100-svg/iso-19206-pedestrian-target}}}
\end{minipage}\hfill
\begin{minipage}[b]{0.36\textwidth}
  \raggedright
  \includegraphics[height=1.85cm]{assets/logo_fekri.jpg}
\end{minipage}
\vspace{0.10cm}
\end{titlepage}"""

    txt, n = re.subn(r"\\begin\{titlepage\}[\s\S]*?\\end\{titlepage\}", lambda _: compact_cover, txt, count=1)
    assert n == 1, "titlepage block not found"
    atomic_write(TEX, txt)
    print("Patched docs/report_fa.tex (XB Zar, harfi numbering, 1-page cover, version=نسخه ۳, clean headers).")


def shorten_chapter_running_headers():
    """Add short [running title] to \chapter{...} so left/right headers never collide."""
    short_map = {
        "ch01_intro_standard.tex": "بیان مسئله و الزامات استاندارد",
        "ch02_concept_kinematics.tex": "طراحی مفهومی و سینماتیک",
        "ch03_cad_mechanical.tex": "طراحی مکانیکی و نقشه‌های CAD",
        "ch04_optimization_dynamics.tex": "بهینه‌سازی چندهدفه و دینامیک",
        "ch05_cv_validation.tex": "اعتبارسنجی بینایی ماشین و AEB",
        "ch05b_electrical_iran_cost.tex": "طراحی الکتریکال، PCB و تحلیل اقتصادی",
        "ch06_conclusion_roadmap.tex": "جمع‌بندی و نقشه‌راه ساخت",
    }
    for fname, short_t in short_map.items():
        p = CHAP / fname
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        # Replace \chapter{Long Title} with \chapter[Short Title]{Long Title} (only first chapter in file)
        new_t, n = re.subn(r"\\chapter(?:\[[^\]]*\])?\{", f"\\\\chapter[{short_t}]{{", t, count=1)
        if n == 1:
            atomic_write(p, new_t)
            print(f"Set short running header in {fname} -> [{short_t}]")


def compile_3_passes():
    xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
    for p in (1, 2, 3):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED!\n" + "\n".join(res.stdout.splitlines()[-28:]))
            sys.exit(1)
    pdf = DOCS / "report_fa.pdf"
    print(f"SUCCESS: Polished report compiled -> {pdf} ({pdf.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    finfo = find_and_copy_xb_zar()
    patch_report_tex(finfo)
    shorten_chapter_running_headers()
    compile_3_passes()
