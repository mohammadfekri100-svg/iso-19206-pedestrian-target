#!/usr/bin/env python3
r"""
Phase 5 (Final):
- Add structured 4-part figure analysis macro (\figanalysis) to docs/report_fa.tex.
- Append v01 vs. v03 fabrication CAD comparison (cad_dwg05, cad_dwg06) with 4-part analysis to Chapter 3.
- Create new Chapter 6 (Electrical Design, PCB, ESP32-S3 Firmware & Iran Market Cost/Repair Model)
  with fig25, fig26, fig27, full Iranian Toman tables, and 4-part analysis under each figure.
- Wire new chapter into report_fa.tex before Conclusion (now Chapter 7), sanitize bidi parens,
  and compile docs/report_fa.pdf with 3 passes of XeLaTeX.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHAP = DOCS / "fa_chapters"
AI_TABS = ROOT / "data" / "ai_export" / "tables"


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def tex_esc(s: str) -> str:
    return str(s).replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")


def fix_bidi(path: Path):
    if not path.exists():
        return
    txt = path.read_text(encoding="utf-8")
    txt = re.sub(r"\(\\lr\{([^{}]+)\}\)", r"\\lr{(\1)}", txt)
    txt = re.sub(r"\((\$[^$]+\$)\)", r"\\lr{(\1)}", txt)
    txt = re.sub(r"\\text\{([A-Za-z0-9_.\-\s/%]+)\}", r"\\mathrm{\1}", txt)
    atomic_write(path, txt)


def patch_main_tex():
    tex_p = DOCS / "report_fa.tex"
    txt = tex_p.read_text(encoding="utf-8")

    macro = r"""\newcommand{\figanalysis}[4]{%
  \par\smallskip\noindent
  \begin{itemize}
    \setlength{\itemsep}{2pt}\setlength{\parskip}{0pt}
    \item \textbf{\color{navy} چرایی حضور شکل:} #1
    \item \textbf{\color{navy} تشریح اجزای بصری:} #2
    \item \textbf{\color{navy} قرائت داده‌ها و روندها:} #3
    \item \textbf{\color{tealeng} نتیجه‌گیری مهندسی:} #4
  \end{itemize}\par\medskip
}"""

    if r"\newcommand{\figanalysis}" not in txt:
        txt = txt.replace(r"\begin{document}", macro + "\n\n" + r"\begin{document}", 1)

    if r"\input{fa_chapters/ch05b_electrical_iran_cost}" not in txt:
        txt = txt.replace(
            r"\input{fa_chapters/ch06_conclusion_roadmap}",
            r"\input{fa_chapters/ch05b_electrical_iran_cost}" + "\n" + r"\input{fa_chapters/ch06_conclusion_roadmap}",
            1,
        )

    atomic_write(tex_p, txt)
    print("Patched docs/report_fa.tex with \\figanalysis macro and Chapter 6 (Electrical & Iran Economics).")


def append_v03_to_ch03():
    ch3_p = CHAP / "ch03_cad_mechanical.tex"
    txt = ch3_p.read_text(encoding="utf-8")
    marker = "% === PHASE4-V01-VS-V03 ==="
    if marker in txt:
        print("Chapter 3 already contains v01 vs v03 blueprints.")
        return

    sec_v03 = r"""
% === PHASE4-V01-VS-V03 ===
\section{تکامل مدل \lr{CAD} از طرح اولیه \lr{(v01)} به نسخه نهایی آماده ساخت \lr{(v03)}}
برای آنکه مدل سه‌بعدی پروژه صرفاً یک نمونه نمایشی نباشد و مستقیماً قابلیت ساخت کارگاهی \lr{(Fabrication-Ready)} داشته باشد، در دور سوم \lr{(cad\_gen/build\_pt\_cad\_v3.py)} تمامی قطعات واقعی شامل پوسته ۵ میلی‌متری ارابه با ۴ ریب تقویتی، ۴ چرخ با بلبرینگ \lr{608ZZ} و محور فولادی، پک ۸ سلولی \lr{LiFePO4 32700}، برد اختصاصی \lr{PCB (100$\times$70 mm)}، موتور \lr{24V BLDC}، درایور \lr{FOC}، کلید \lr{E-Stop} و سوکت مغناطیسی ۶ آهنربایی پیوست \lr{F} با ۲ پین هم‌محوری مدل‌سازی شدند. شکل~\ref{fig:dwg05_v01_v03} و شکل~\ref{fig:dwg06_v03_detail} تفاوت دقیق طرح اولیه و نهایی را نمایش می‌دهند.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg05_v01_vs_v03_overall.png}
\caption{نقشه مهندسی \lr{ISO-PT-005}: مقایسه مستقیم طرح مفهومی اولیه \lr{(v01)} در برابر مدل نهایی آماده ساخت \lr{(v03)} به همراه جدول خلاصه ۹ تغییر ساختاری و جرمی.}
\label{fig:dwg05_v01_v03}
\end{figure}

\figanalysis
{این نقشه برای مستندسازی شفاف روند تکامل طراحی مهندسی و پاسخ به این پرسش آمده است که مدل نهایی آماده ساخت دقیقاً چه تفاوت‌های هندسی، جرمی و استانداردسازی‌شده‌ای نسبت به نمونه اولیه دارد.}
{پنل سمت چپ نمای جانبی مدل اولیه \lr{v01} (با حاشیه‌نویسی قرمز برای ضعف‌ها)، پنل میانی نمای جانبی مدل نهایی \lr{v03} (با حاشیه‌نویسی سبز برای اصلاحات و خط تراز سپر $z=550\,\mathrm{mm}$) و پنل سمت راست جدول مقایسه‌ای ۹ شاخص کلیدی را نشان می‌دهد.}
{در انتقال از \lr{v01} به \lr{v03}، جرم کل سامانه از \lr{34.5 kg} به \lr{22.54 kg} (شامل \lr{16.39 kg} ارابه واقعی و \lr{6.15 kg} آدمک)، جرم سخت بالای ارتفاع سپر از \lr{3.95 kg} به \lr{0.71 kg} (کاهش ۸۲ درصدی)، زاویه تنه از $0^\circ$ عمودی به $5^\circ$ رو به جلو، و عرض شانه از \lr{430 mm} به مقدار دقیق استاندارد \lr{500 mm} اصلاح شده است.}
{مدل \lr{v03} هم‌زمان با حفظ مرکز ثقل بسیار پایین ($z_{\mathrm{CoM}}=0.224\,\mathrm{m}$)، هم به الزامات ایمنی \lr{60 km/h} استاندارد \lr{BS ISO 19206-2:2018} دست یافته و هم تمامی قطعات واقعی ساخت و مونتاژ را در خود جای داده است.}

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/cad_dwg06_v03_carrier_fabrication_detail.png}
\caption{نقشه مهندسی \lr{ISO-PT-006}: چیدمان داخلی آماده ساخت ارابه \lr{v03} (چپ) و بزرگ‌نمایی \lr{2:1} سوکت رهاسازی مغناطیسی ۶ آهنربایی پیوست \lr{F} با پین‌های هم‌محوری و سنسور هال (راست).}
\label{fig:dwg06_v03_detail}
\end{figure}

\figanalysis
{این نقشه جهت اثبات امکان‌پذیری فیزیکی جانمایی تمامی تجهیزات برقی، باتری و مکانیکی درون ارتفاع محدود \lr{65 mm} ارابه و نمایش جزئیات ساخت سوکت جداشونده پیوست \lr{F} ارائه شده است.}
{در پنل چپ، پوسته \lr{760$\times$520 mm}، چهار ریب تقویتی خاکستری، بانک ۸ سلولی سبز رنگ \lr{32700 LiFePO4}، برد سبز \lr{PCB (100$\times$70 mm)}، موتور \lr{BLDC} (آبی)، درایور \lr{FOC} (نارنجی) و کلید قرمز \lr{E-Stop} دیده می‌شوند؛ در پنل راست نیز صفحه سوکت \lr{D=84 mm} با ۶ آهنربای قرمز \lr{N52}، دو پین هم‌محوری سبز و سنسور هال نارنجی نمایش داده شده است.}
{تمامی تجهیزات سنگین زیر ارتفاع \lr{52 mm} با فاصله حرارتی و ایمنی مناسب نسبت به چرخ‌ها و محورهای فولادی جاگذاری شده‌اند و دو پین هم‌محوری فولادی (\lr{D=6 mm}) تکرارپذیری زاویه پوسچر آدمک را پس از هر بار مونتاژ مجدد در محدوده $\pm 0.2^\circ$ تضمین می‌کنند.}
{جانمایی نهایی \lr{v03} بدون هیچ‌گونه تداخل فیزیکی آماده برش \lr{CNC} و قالب‌گیری کامپوزیت است و ترکیب ۶ آهنربای \lr{N52} با سنسور هال، رهاسازی بدون ابزار و قطع موتور زیر ۱ میلی‌ثانیه را هم‌زمان محقق می‌سازد.}
"""
    atomic_write(ch3_p, txt.rstrip() + "\n" + sec_v03)
    print("Appended v01 vs v03 blueprints with 4-part analysis to Chapter 3.")


def build_ch05b_electrical_and_iran_cost():
    ebom = pd.read_csv(AI_TABS / "fig26_electrical_bom_iran.csv")
    ebom_rows = []
    for _, r in ebom.iterrows():
        ebom_rows.append(
            f"{tex_esc(r['ref'])} & {tex_esc(r['component'])} & {tex_esc(r['spec'])} & "
            f"{int(r['qty'])} & {r['unit_toman']/1e6:.2f} & {r['total_toman']/1e6:.2f} \\\\"
        )
    ebom_rows.append(
        f"\\midrule\n\\textbf{{Total}} & \\textbf{{Complete Carrier Electrical Package}} & --- & "
        f"\\textbf{{{int(ebom['qty'].sum())}}} & --- & \\textbf{{{ebom['total_toman'].sum()/1e6:.2f}}} \\\\"
    )
    ebom_tex = "\n".join(ebom_rows)

    iran_df = pd.read_csv(AI_TABS / "fig25_iran_lifecycle_25hits.csv")
    iran_rows = []
    for _, r in iran_df.iterrows():
        iran_rows.append(
            f"{tex_esc(r['mechanism'])} & {r['init_mech_mtoman']:.2f} & {r['init_elec_mtoman']:.2f} & "
            f"{r['init_total_mtoman']:.2f} & {r['repair_spare_25hits_mtoman']:.2f} & "
            f"{r['repair_labor_25hits_mtoman']:.2f} & {r['labor_share_of_repair_pct']:.2f}\\% & "
            f"\\textbf{{{r['lifecycle_25hits_mtoman']:.2f}}} \\\\"
        )
    iran_tex = "\n".join(iran_rows)

    ch_elec = r"""\chapter{طراحی سیستم الکتریکال، برد \lr{PCB}، فریم‌ور کنترل و تحلیل اقتصادی بازار ایران}

\section{معماری الکتریکال، شماتیک توان و بودجه انرژی}
زیرسیستم الکتریکال ارابه مسئول تأمین نیروی حرکت یکنواخت در سرعت‌های \lr{5 km/h} و \lr{8 km/h} (با تلرانس $\pm 10\%$ مطابق بند \lr{D.2})، همگام‌سازی شروع حرکت با خودروی آزمون و قطع اضطراری فوری موتور در لحظه برخورد یا واژگونی است. کل این زیرسیستم درون حفره محافظت‌شده ارابه ($z<52\,\mathrm{mm}$) نصب می‌شود تا در برخوردهای \lr{60 km/h} مصون بماند. شکل~\ref{fig:elec_schematic} شماتیک کامل مسیر توان و سیگنال را نمایش می‌دهد و جدول~\ref{tab:elec_bom_iran} لیست قطعات برقی آن را با قیمت‌های واقعی بازار ایران (سال ۱۴۰۵) خلاصه می‌کند.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig26_electrical_schematic_and_power.png}
\caption{شماتیک معماری الکتریکال، مسیر توان \lr{24V}، ریل‌های تغذیه ایزوله، حسگرهای ایمنی و بودجه انرژی سامانه کنترل ارابه \lr{(PT-CTRL-REV1)}.}
\label{fig:elec_schematic}
\end{figure}

\figanalysis
{این شماتیک برای نمایش دقیق ساختار توزیع توان، نحوه ایزوله‌سازی مدار منطق از نویز موتور براشلس و مسیر سخت‌افزاری قطع اضطراری در لحظه برخورد طراحی شده است.}
{ردیف بالایی (قرمز و آبی) مسیر جریان بالای \lr{24V} از پک ۸ سلولی \lr{LiFePO4}، برد \lr{BMS 40A}، رله قطع اضطراری \lr{E-Stop} و درایور \lr{FOC} به موتور \lr{BLDC} را نشان می‌دهد؛ ردیف میانی رگولاتورهای \lr{Buck (12V/5V/3.3V)} و میکروکنترلر \lr{ESP32-S3-N16R8}، و ردیف پایینی چهار ورودی حسگر (انکودر چرخ، سنسور هال پیوست \lr{F}، \lr{IMU} و لینک رادیویی) را نمایش می‌دهد.}
{انرژی کل پک باتری \lr{25.6V / 6Ah} برابر \lr{153.6 Wh} است؛ با توجه به توان کروز \lr{42 W} در سرعت \lr{5 km/h} و توان منطق \lr{4 W}، سامانه بیش از \lr{3.2} ساعت کارکرد مداوم (معادل بیش از ۱۲۰ اجرای استاندارد ۳ ثانیه‌ای) را با یک بار شارژ پشتیبانی می‌کند و هزینه کل بسته برقی \lr{30.2} میلیون تومان است.}
{استفاده از رله \lr{24V 40A} سری‌شده با کلید \lr{E-Stop} سخت‌افزاری و وقفه سنسور هال، ایمنی عملکردی سامانه را حتی در صورت قفل‌شدن نرم‌افزار تضمین کرده و انتخاب شیمی \lr{LiFePO4} خطر آتش‌سوزی باتری در برابر ضربه یا دمای انبارش $+80^\circ\text{C}$ (بند ۵/۵) را به حداقل می‌رساند.}

\begin{table}[H]
\centering
\scriptsize
\caption{لیست قطعات برقی (\lr{Electrical BOM}) ارابه بر اساس قیمت‌های واقعی بازار ایران (میلیون تومان، سال ۱۴۰۵)}
\label{tab:elec_bom_iran}
\begin{latin}
\begin{tabular}{llp{2.9cm}ccc}
\toprule
Ref & Component & Specification & Qty & Unit [M.T] & Total [M.T] \\
\midrule
""" + ebom_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\section{طراحی برد \lr{PCB} دو لایه و فریم‌ور کنترل بلادرنگ \lr{ESP32-S3}}
فایل‌های پروژه برد اختصاصی \lr{(electrical/kicad/pt\_carrier\_ctrl.kicad\_pro)} و کد کامل فریم‌ور \lr{C++ / PlatformIO (electrical/firmware/main.cpp)} برای میکروکنترلر \lr{ESP32-S3-N16R8} پیاده‌سازی شده‌اند. شکل~\ref{fig:pcb_fsm} چیدمان فیزیکی برد دو لایه و نمودار ماشین حالت ایمنی فریم‌ور را نشان می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig27_pcb_layout_and_firmware_fsm.png}
\caption{چیدمان برد مدار چاپی دو لایه \lr{PT-CTRL-REV1} به ابعاد \lr{100$\times$70 mm} با تفکیک ناحیه قدرت و منطق (چپ) و ماشین حالت ایمنی \lr{(FSM)} و حلقه کنترل \lr{PID} یک کیلوهرتزی در فریم‌ور \lr{ESP32-S3} (راست).}
\label{fig:pcb_fsm}
\end{figure}

\figanalysis
{این شکل برای پیوند دادن طراحی سخت‌افزار الکترونیک (\lr{PCB}) با منطق نرم‌افزاری کنترل سرعت و ایمنی برخورد (\lr{Firmware}) در یک نمای واحد آورده شده است.}
{در پنل چپ، برد سبز \lr{FR4} با مس \lr{2 oz} توسط خط‌چین طلایی به دو ناحیه مجزا تقسیم شده است: سمت چپ برای جریان بالا (\lr{XT60}، فیوز \lr{35A}، رله \lr{40A} و مبدل‌های \lr{Buck}) و سمت راست برای \lr{ESP32-S3}، ماژول رادیویی، \lr{MPU6050} و کانکتورهای \lr{JST-XH}. در پنل راست نیز ۵ حالت اجرایی فریم‌ور (\lr{IDLE}، \lr{ARMED}، \lr{RUNNING}، \lr{IMPACT\_STOP} و \lr{FAULT}) و شرایط گذار بین آن‌ها نمایش داده شده است.}
{حلقه کنترل بسته \lr{PID} با نرخ قطعی \lr{1 kHz} (\lr{dt = 1 ms}) از طریق انکودر \lr{1024 CPR} روی چرخ، سرعت خطی ارابه را تنظیم و فاز گام‌برداری $u=(x/L_{\mathrm{stride}})\bmod 1$ را همگام نگه می‌دارد؛ هم‌زمان، وقفه‌های سخت‌افزاری \lr{IRAM\_ATTR} روی پایه‌های \lr{GPIO 6} (سنسور هال) و \lr{GPIO 7} (\lr{E-Stop}) در کمتر از ۱ میلی‌ثانیه رله قدرت را قطع می‌کنند.}
{جداسازی فیزیکی مسیر جریان بالا از میکروکنترلر از ریست‌شدن ناخواسته \lr{ESP32-S3} هنگام شتاب‌گیری موتور جلوگیری می‌کند و ماشین حالت قفل‌شونده (\lr{Latched Fault}) مانع حرکت مجدد ارابه پس از برخورد یا واژگونی (زاویه بیش از $25^\circ$) پیش از بررسی اپراتور می‌شود.}

\section{مدل‌سازی دقیق اقتصادی و هزینه تعمیرات در بازار ایران \lr{(25-Hit Lifecycle)}}
در مدل اولیه (فصل ۴)، هزینه‌ها بر مبنای تقریب یورویی اروپا محاسبه شده بود. برای بومی‌سازی دقیق تحلیل اقتصادی مطابق شرایط واقعی ایران، اسکریپت \lr{pt\_core/iran\_cost\_model.py} با قیمت‌های واقعی فروشگاه‌های ایرانی (ترب، پارتینه، نورونتو و بازار فوم) و با فرض حقوق ماهانه \textbf{۲۵ میلیون تومان} برای تکنسین فنی (معادل \lr{142,045} تومان در ساعت یا \lr{2,367} تومان در دقیقه برای ۱۷۶ ساعت کار مفید) توسعه داده شد. جدول~\ref{tab:iran_lifecycle} و شکل~\ref{fig:iran_cost_model} نتایج مقایسه هر چهار معماری را در یک کمپین آزمون ۲۵ برخوردی در سرعت \lr{60 km/h} نشان می‌دهند.

\begin{table}[H]
\centering
\scriptsize
\caption{مقایسه هزینه ساخت اولیه و هزینه چرخه عمر ۲۵ برخورد در سرعت \lr{60 km/h} بر اساس قیمت‌های بازار ایران (میلیون تومان | دستمزد تکنسین: ۲۵ میلیون تومان/ماه)}
\label{tab:iran_lifecycle}
\begin{latin}
\begin{tabular}{lccccccc}
\toprule
Mechanism & Init Mech & Init Elec & Init Total & Spare (25h) & Labor (25h) & Labor Share & \textbf{Total 25h [M.T]} \\
\midrule
""" + iran_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig25_iran_cost_and_repair_model.png}
\caption{تحلیل اقتصادی بازار ایران (سال ۱۴۰۵): تفکیک هزینه ساخت اولیه مکانیک و الکتریکال (چپ)، سهم ناچیز دستمزد تکنسین در برابر قطعات یدکی در ۲۵ برخورد (وسط) و رشد تجمعی هزینه تا ۵۰ برخورد \lr{60 km/h} (راست).}
\label{fig:iran_cost_model}
\end{figure}

\figanalysis
{این نمودار برای بررسی این فرضیه کلیدی طراحی شده است که در اقتصاد ایران (با نرخ نیروی کار پایین نسبت به تجهیزات وارداتی)، هزینه تعمیرات میدانی تا چه اندازه تابع زمان کار تکنسین و تا چه اندازه تابع شکستن قطعات است.}
{پنل چپ ستون‌های هزینه ساخت اولیه را به دو بخش مکانیکی (آبی) و الکتریکال/محرک‌ها (نارنجی) تفکیک می‌کند؛ پنل وسط هزینه تعمیرات ۲۵ برخورد را به قطعات یدکی (قرمز) و دستمزد تکنسین (سبز) می‌شکند؛ و پنل راست منحنی تجمعی هزینه کل هر چهار مکانیزم را از صفر تا ۵۰ برخورد رسم می‌کند.}
{در هر چهار مکانیزم، سهم دستمزد تکنسین از کل هزینه تعمیرات تنها \textbf{۰/۸۹ تا ۱/۴۸ درصد} (\lr{0.36} تا \lr{1.66} میلیون تومان در کل ۲۵ برخورد) است و بیش از \textbf{۹۸/۵ درصد} هزینه تعمیرات ناشی از جایگزینی قطعات آسیب‌دیده است. هزینه کل ۲۵ برخورد برای \lr{mechA\_hip} برابر \lr{105.58} میلیون تومان، برای \lr{mechB} برابر \lr{128.03}، برای \lr{mechA} برابر \lr{130.63} و برای \lr{mechC} به دلیل شکستن سرووموتورهای بالای سپر برابر \lr{273.08} میلیون تومان به دست آمد.}
{در شرایط اقتصادی ایران، صرفه‌جویی در تعداد قطعات گران و محافظت از محرک‌ها درون ارابه بسیار حیاتی‌تر از کاهش صرفاً زمانی مونتاژ است؛ مدل بازار ایران برتری \lr{mechA\_hip} (صرفه‌جویی ۱۶۷/۵ میلیون تومانی نسبت به \lr{mechC} در یک کمپین ۲۵ برخوردی) را با شکافی بسیار عمیق‌تر از مدل یورویی تأیید می‌کند.}
"""
    atomic_write(CHAP / "ch05b_electrical_iran_cost.tex", ch_elec)
    print("Wrote new Chapter 6 (Electrical, PCB, Firmware & Iran Economics) -> ch05b_electrical_iran_cost.tex")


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
    print(f"SUCCESS: Final 7-Chapter Report compiled -> {pdf_p} ({pdf_p.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    patch_main_tex()
    append_v03_to_ch03()
    build_ch05b_electrical_and_iran_cost()
    fix_bidi(CHAP / "ch03_cad_mechanical.tex")
    fix_bidi(CHAP / "ch05b_electrical_iran_cost.tex")
    compile_xelatex()
