#!/usr/bin/env python3
"""
Copy real KiCad vector PDFs (schematic + red/blue PCB), render 3D PCB view via kicad-cli,
update Chapter 6 in docs/fa_chapters/ch05b_electrical_iran_cost.tex, and recompile docs/report_fa.pdf.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FIGS = DOCS / "figures"
CHAP = DOCS / "fa_chapters" / "ch05b_electrical_iran_cost.tex"
KICAD_OUT = ROOT / "outputs" / "kicad_real"
PCB_FILE = ROOT / "electrical" / "kicad" / "pt_carrier_ctrl.kicad_pcb"

FIGS.mkdir(parents=True, exist_ok=True)

sch_src = KICAD_OUT / "schematic_real.pdf"
pcb_src = KICAD_OUT / "pcb_layers_real.pdf"
if not sch_src.exists() or not pcb_src.exists():
    sys.exit("ERROR: Run scripts/build_clean_kicad10_project.py first so schematic_real.pdf and pcb_layers_real.pdf exist.")

sch_dst = FIGS / "fig33_kicad_schematic_real.pdf"
pcb_dst = FIGS / "fig34_kicad_pcb_redblue_real.pdf"
shutil.copy2(sch_src, sch_dst)
shutil.copy2(pcb_src, pcb_dst)
print(f"Copied vector PDFs -> {sch_dst.name}, {pcb_dst.name}")

# Render 3D realistic PCB view via KiCad 10 CLI
pcb_3d = FIGS / "fig35_kicad_pcb_3d_real.png"
cli = shutil.which("kicad-cli") or "/opt/homebrew/bin/kicad-cli"
if Path(cli).exists() and PCB_FILE.exists():
    r = subprocess.run([
        cli, "pcb", "render",
        "--side", "top",
        "--perspective",
        "--width", "1600",
        "--height", "1100",
        "--quality", "high",
        "-o", str(pcb_3d),
        str(PCB_FILE),
    ], capture_output=True, text=True)
    if r.returncode == 0 and pcb_3d.exists():
        print(f"Rendered 3D PCB -> {pcb_3d.name}")
    else:
        print("Note: kicad-cli pcb render returned non-zero:", r.stderr.strip()[:200])

# Also detect any existing realistic PCB/IC render in docs/figures/ (e.g. from earlier chapters)
existing_real_pcb = sorted(
    p.name for p in FIGS.glob("*.png")
    if ("pcb" in p.name.lower() or "board" in p.name.lower())
    and p.name not in {"fig33_kicad_sch_and_pcb_layers.png", "fig35_kicad_pcb_3d_real.png"}
)
print("Existing realistic PCB figures found:", existing_real_pcb)

# Build clean LaTeX section
fig_3d_block = ""
if pcb_3d.exists():
    fig_3d_block = r"""
\begin{figure}[H]
\centering
\includegraphics[width=0.88\textwidth]{figures/fig35_kicad_pcb_3d_real.png}
\caption{نمای سه‌بعدی واقعی برد \lr{PT-CTRL-REV1} (خروجی مستقیم \lr{kicad-cli pcb render}) با نمایش پدها، سوراخ‌های نصب \lr{M3} و چیدمان قطعات روی برد $100\times70\,\mathrm{mm}$.}
\label{fig:kicad_pcb_3d_real}
\end{figure}
"""

new_section = r"""
% === KICAD-SCH-AND-REDBLUE-PCB-FIG33 ===
\section{شماتیک واقعی \lr{KiCad}، نقشه لایه‌های مسی قرمز/آبی و نمای سه‌بعدی برد \lr{PCB}}
شکل‌های~\ref{fig:kicad_sch_real} و~\ref{fig:kicad_pcb_redblue_real} خروجی برداری مستقیم \lr{KiCad 10.0.9} از شماتیک الکتریکی و جانمایی دو لایه برد \lr{PT-CTRL-REV1} (تراز شده در مرکز برگه \lr{A4} با مسیرکشی \lr{Manhattan} بدون اتصال کوتاه و بررسی خودکار \lr{DRC}) را نمایش می‌دهند.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig33_kicad_schematic_real.pdf}
\caption{شماتیک الکتریکی واقعی برد \lr{PT-CTRL-REV1} (خروجی برداری مستقیم \lr{KiCad 10.0.9}) شامل مسیر توان ۲۴ ولت، فیوز، رله قطع اضطراری، مبدل باک، میکروکنترلر \lr{ESP32-S3} و سنسورهای ایمنی.}
\label{fig:kicad_sch_real}
\end{figure}

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig34_kicad_pcb_redblue_real.pdf}
\caption{نقشه لایه‌های مسی قرمز (\lr{F.Cu}) و آبی (\lr{B.Cu}) برد \lr{PT-CTRL-REV1} در ابعاد $100\times70\,\mathrm{mm}$ (خروجی برداری مستقیم \lr{KiCad 10.0.9}) با تفکیک کانال‌های افقی و عمودی و اتصال توسط ویا.}
\label{fig:kicad_pcb_redblue_real}
\end{figure}
""" + fig_3d_block + r"""
\figanalysis
{این مجموعه شکل‌ها برای مستندسازی خروجی واقعی \lr{KiCad} شامل شماتیک، لایه‌بندی مسی قرمز/آبی و نمای سه‌بعدی برد پیش از ساخت درج شده‌اند.}
{در شماتیک، تمام اتصالات توان و سیگنال با برچسب نت استاندارد تعریف شده‌اند و در برد دو لایه، مسیرهای افقی روی \lr{F.Cu} (قرمز) و انشعاب‌های عمودی روی \lr{B.Cu} (آبی) بدون تقاطع هم‌لایه چیده شده‌اند.}
{برد دقیقاً در مرکز صفحه \lr{A4} قرار گرفته و پس از اجرای خودکار \lr{DRC} برای تولید فایل‌های \lr{Gerber} و مونتاژ آزمایشگاهی آماده است.}
{استفاده از خروجی برداری مستقیم \lr{KiCad} خوانایی کامل برچسب پایه‌ها و مسیرها را در گزارش نهایی تضمین می‌کند.}
% === END-KICAD-SCH-AND-REDBLUE-PCB ===
"""

txt = CHAP.read_text(encoding="utf-8")
start_marker = "% === KICAD-SCH-AND-REDBLUE-PCB-FIG33 ==="
end_marker = "% === END-KICAD-SCH-AND-REDBLUE-PCB ==="
anchor = r"\section{مدل‌سازی دقیق اقتصادی و هزینه تعمیرات در بازار ایران"

if start_marker in txt and end_marker in txt:
    txt = re.sub(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        lambda _: new_section.strip(),
        txt,
        flags=re.DOTALL,
    )
elif start_marker in txt and anchor in txt:
    txt = re.sub(
        re.escape(start_marker) + r".*?(?=" + re.escape(anchor) + r")",
        lambda _: new_section.strip() + "\n\n",
        txt,
        flags=re.DOTALL,
    )
elif anchor in txt:
    txt = txt.replace(anchor, new_section.strip() + "\n\n" + anchor, 1)
else:
    txt = txt.rstrip() + "\n\n" + new_section.strip() + "\n"

tmp = CHAP.with_name(f".tmp_{CHAP.name}")
tmp.write_text(txt, encoding="utf-8")
os.replace(tmp, CHAP)
print(f"Updated {CHAP.relative_to(ROOT)}")

# Compile docs/report_fa.pdf (2 passes XeLaTeX)
xe = shutil.which("xelatex") or "/Library/TeX/texbin/xelatex"
for p in (1, 2):
    r = subprocess.run(
        [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
        cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    if r.returncode != 0:
        print(f"XeLaTeX pass {p} FAILED:\n" + "\n".join(r.stdout.splitlines()[-25:]))
        sys.exit(1)

pdf = DOCS / "report_fa.pdf"
print(f"SUCCESS: Recompiled {pdf.relative_to(ROOT)} ({pdf.stat().st_size / (1024*1024):.2f} MB)")
