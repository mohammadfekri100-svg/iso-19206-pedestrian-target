#!/usr/bin/env python3
"""Phase 1: Create Persian engineering report skeleton (report_fa.tex) + Chapter 1 & Chapter 2, then compile."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHAP = DOCS / "fa_chapters"
CHAP.mkdir(parents=True, exist_ok=True)


def pick_fonts():
    fams = set()
    if shutil.which("fc-list"):
        out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            for part in line.split(","):
                if part.strip():
                    fams.add(part.strip())
    fa_main = next((f for f in ["XB Niloofar", "B Nazanin", "Vazirmatn", "Amiri", "Geeza Pro", "Arial"] if f in fams), "Amiri")
    fa_sans = next((f for f in ["A Iranian Sans", "Vazirmatn", "Geeza Pro", "Arial"] if f in fams), fa_main)
    en_main = next((f for f in ["Times New Roman", "DejaVu Serif", "Georgia", "Arial"] if f in fams), "Arial")
    en_mono = next((f for f in ["Courier New", "Menlo", "DejaVu Sans Mono"] if f in fams), "Courier New")
    return fa_main, fa_sans, en_main, en_mono


def atomic_write(path: Path, text: str):
    tmp = path.with_name(f".tmp_{path.name}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def build_phase1():
    fa_main, fa_sans, en_main, en_mono = pick_fonts()
    print(f"Selected Fonts -> FA body: {fa_main} | FA sans: {fa_sans} | EN: {en_main} | Mono: {en_mono}")

    # Create stub files for Chapters 3-6 so report_fa.tex compiles cleanly at every phase
    stubs = {
        "ch03_cad_mechanical.tex": r"\chapter{طراحی مکانیکی پارامتریک، نقشه‌های مهندسی CAD و لیست قطعات (BOM)}" + "\n\\textit{(این فصل در فاز ۲ تکمیل می‌شود.)}\n",
        "ch04_optimization_dynamics.tex": r"\chapter{بهینه‌سازی چندهدفه سادگی‌محور، تحلیل عدم قطعیت و دینامیک برخورد}" + "\n\\textit{(این فصل در فاز ۳ تکمیل می‌شود.)}\n",
        "ch05_cv_validation.tex": r"\chapter{شبیه‌سازی گرافیکی بلندر و اعتبارسنجی حلقه بسته بینایی ماشین و AEB}" + "\n\\textit{(این فصل در فاز ۴ تکمیل می‌شود.)}\n",
        "ch06_conclusion_roadmap.tex": r"\chapter{جمع‌بندی، انتخاب نهایی مفهوم طراحی و نقشه‌راه ساخت نمونه اولیه}" + "\n\\textit{(این فصل در فاز ۵ تکمیل می‌شود.)}\n",
    }
    for fname, body in stubs.items():
        fpath = CHAP / fname
        if not fpath.exists():
            atomic_write(fpath, body)

    main_tex = rf"""\documentclass[11pt,a4paper,oneside]{{report}}

\usepackage[top=2.4cm,bottom=2.4cm,left=2.2cm,right=2.5cm]{{geometry}}
\usepackage{{amsmath,amssymb}}
\usepackage{{graphicx}}
\usepackage{{booktabs,array,multirow,longtable}}
\usepackage{{float}}
\usepackage{{xcolor}}
\usepackage{{fancyhdr}}
\usepackage{{caption}}
\usepackage{{setspace}}
\usepackage{{titlesec}}
\usepackage[hidelinks]{{hyperref}}

% xepersian MUST be loaded last
\usepackage{{xepersian}}
\settextfont[Scale=1.08]{{{fa_main}}}
\setdigitfont[Scale=1.08]{{{fa_main}}}
\defpersianfont\headfont[Scale=1.0]{{{fa_sans}}}
\setlatintextfont[Scale=0.96]{{{en_main}}}
\setlatinmonofont[Scale=0.88]{{{en_mono}}}

\definecolor{{navy}}{{HTML}}{{1B365D}}
\definecolor{{tealeng}}{{HTML}}{{006D77}}
\definecolor{{softbg}}{{HTML}}{{F4F7FB}}
\definecolor{{bordercol}}{{HTML}}{{C5D4E6}}

\onehalfspacing
\setlength{{\parindent}}{{0.6cm}}
\setlength{{\parskip}}{{0.25em}}

\captionsetup{{
  font=small,
  labelfont={{bf,color=navy}},
  margin=0.6cm
}}

\titleformat{{\chapter}}[display]
  {{\normalfont\headfont\bfseries\color{{navy}}}}
  {{\Large فصل \thechapter}}{{8pt}}{{\LARGE}}
\titlespacing*{{\chapter}}{{0pt}}{{-12pt}}{{18pt}}

\titleformat{{\section}}
  {{\normalfont\headfont\large\bfseries\color{{navy}}}}
  {{\thesection}}{{0.7em}}{{}}
\titleformat{{\subsection}}
  {{\normalfont\headfont\normalsize\bfseries\color{{tealeng}}}}
  {{\thesubsection}}{{0.6em}}{{}}

\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[R]{{\footnotesize\color{{navy}} طراحی و اعتبارسنجی آدمک استاندارد عابر پیاده (\lr{{BS ISO 19206-2:2018}})}}
\fancyhead[L]{{\footnotesize\color{{gray}} \leftmark}}
\fancyfoot[C]{{\small\thepage}}
\renewcommand{{\headrulewidth}}{{0.5pt}}

\newenvironment{{engbox}}[1]{{%
  \par\medskip\noindent
  \fcolorbox{{navy}}{{softbg}}{{\begin{{minipage}}{{\dimexpr\textwidth-2\fboxsep-2\fboxrule\relax}}
  \vspace{{3pt}}\noindent{{\headfont\bfseries\color{{navy}} #1}}\par\smallskip
}}{{%
  \vspace{{2pt}}\end{{minipage}}}}\par\medskip
}}

\begin{{document}}

% ==================== صفحه جلد ====================
\begin{{titlepage}}
\centering
\vspace*{{1.2cm}}
{{\headfont\large\color{{navy}} گزارش جامع طراحی مهندسی و اعتبارسنجی سامانه آزمون خودروهای خودران و \lr{{ADAS}}}}\par
\vspace{{0.8cm}}
\rule{{\textwidth}}{{1.4pt}}\par
\vspace{{0.6cm}}
{{\headfont\LARGE\bfseries\color{{navy}} طراحی، مدل‌سازی پارامتریک \lr{{CAD}}، بهینه‌سازی چندهدفه سادگی‌محور و اعتبارسنجی حلقه بسته آدمک عابر پیاده مفصل‌دار همراه با ارابه کم‌ارتفاع}}\par
\vspace{{0.4cm}}
{{\large\color{{tealeng}} منطبق بر استاندارد بین‌المللی \lr{{BS ISO 19206-2:2018}} و پروتکل‌های \lr{{Euro NCAP AEB VRU}}}}\par
\vspace{{0.6cm}}
\rule{{\textwidth}}{{1.4pt}}\par

\vspace{{1.5cm}}
\begin{{engbox}}{{خلاصه دستاوردهای کمی پروژه}}
\begin{{itemize}}
  \item \textbf{{پایگاه داده طراحی و بهینه‌سازی:}} \lr{{3024}} ارزیابی الگوریتم ژنتیک چندهدفه \lr{{NSGA-II}} در دو دور طراحی (\lr{{40 km/h}} و \lr{{60 km/h}}) روی چهار معماری مکانیزم (\lr{{mechA\_hip}}، \lr{{mechA}}، \lr{{mechB}} و \lr{{mechC}}) همراه با تحلیل عدم قطعیت مونت‌کارلو (\lr{{N=1000}}).
  \item \textbf{{مدل‌سازی مهندسی \lr{{CAD}} واقعی:}} تولید مدل‌های سالید و پوسته توخالی با \lr{{build123d}} در قالب \lr{{STEP/STL}}، استخراج دقیق جرم و مرکز ثقل، لیست قطعات (\lr{{BOM}}) و ۴ نقشه مهندسی کامل با خط‌اندازه.
  \item \textbf{{اعتبارسنجی حلقه بسته بینایی ماشین و \lr{{AEB}}:}} شبیه‌سازی فوتورئالیستیک با \lr{{Blender 5.3.1}} در ۶ سناریوی استاندارد (\lr{{S1}} تا \lr{{S6}}) و اجرای ۲۶ آزمایش کامل با \lr{{YOLOv8m-pose (imgsz=1280)}} به‌علاوه بنچمارک ۴ مقیاس شبکه عصبی (\lr{{n/s/m/l}}).
\end{{itemize}}
\end{{engbox}}

\vfill
{{\large\bfseries تدوین و طراحی مهندسی:}}\par
\vspace{{0.25cm}}
{{\Large\headfont\bfseries محمدرضا فکری}}\par
\vspace{{0.4cm}}
{{\normalsize\color{{gray}} کد منبع، پایگاه داده آزمایش‌ها و نقشه‌های \lr{{CAD}}: \lr{{github.com/mohammadfekri100-svg/iso-19206-pedestrian-target}}}}\par
\vspace{{0.6cm}}
{{\normalsize نسخه گزارش: دور دوم رسمی (\lr{{ISO 19206-2:2018 Compliant}}) --- دی‌ماه ۱۴۰۵ / دسامبر ۲۰۲۶}}
\end{{titlepage}}

\pagenumbering{{roman}}

% ==================== چکیده فارسی ====================
\chapter*{{چکیده}}
\addcontentsline{{toc}}{{chapter}}{{چکیده}}
ارزیابی ایمنی سامانه‌های ترمز اضطراری خودکار برای کاربران آسیب‌پذیر جاده (\lr{{AEB VRU}}) مستلزم استفاده از آدمک‌های هدف عابر پیاده (\lr{{Pedestrian Target, PT}}) است که از یک سو برای حسگرهای بینایی ماشین، رادار و لیدار کاملاً شبیه انسان واقعی به نظر برسند و از سوی دیگر در برخوردهای مکرر تا سرعت نسبی ۶۰ کیلومتر بر ساعت (\lr{{60 km/h}}) هیچ آسیبی فراتر از خط‌وخش سطحی به خودروی آزمون وارد نکنند. در این گزارش، فرآیند کامل طراحی مهندسی، مدل‌سازی سه‌بعدی پارامتریک (\lr{{build123d}})، بهینه‌سازی چندهدفه سادگی‌محور (\lr{{NSGA-II}}) و اعتبارسنجی حلقه بسته بینایی ماشین برای یک آدمک بزرگسال مفصل‌دار همراه با ارابه کم‌ارتفاع قابل عبور خودرو (\lr{{Over-runnable Low-Profile Carrier}}) مطابق استاندارد رسمی \lr{{BS ISO 19206-2:2018}} ارائه می‌شود.

چهار معماری مکانیزم حرکت پا شامل مکانیزم لینک تک‌مفصلی فقط ران مطابق ترجیح صریح بند \lr{{D.1}} استاندارد (\lr{{mechA\_hip}})، مکانیزم لینک دومرحله‌ای ران و زانو (\lr{{mechA}})، انتقال قدرت تسمه‌ای/کابلی با موتور داخل ارابه (\lr{{mechB}}) و سرووموتور مستقیم داخل مفاصل (\lr{{mechC}}) تحت سه هدف متعارض ایمنی برخورد ($J_1$، وزن ۰/۳۰)، سادگی مونتاژ و تعمیرپذیری میدانی ($J_2$، وزن ۰/۵۰) و هزینه چرخه عمر ($J_3$، وزن ۰/۲۰) بهینه‌سازی شدند. نتایج ۳۰۲۴ ارزیابی بهینه‌سازی و تحلیل عدم قطعیت مونت‌کارلو ($N=1000$) نشان داد که انتقال محرک به داخل ارابه در ۹۹/۹ درصد حالات بر نصب سروو در مفاصل برتری دارد؛ زیرا جرم سخت بالای ارتفاع سپر ($z>0.55\,\text{{m}}$) از ۴/۰۵ کیلوگرم در \lr{{mechC}} به ۰/۴۳ تا ۰/۶۴ کیلوگرم در \lr{{mechA\_hip/mechB/mechA}} کاهش می‌یابد و انرژی برخورد با شیشه جلو را در ۶۰ کیلومتر بر ساعت از ۳۹۵/۸ ژول به زیر ۶۷ ژول می‌آورد.

اعتبارسنجی حلقه بسته روی ۲۶ ویدیوی شبیه‌سازی‌شده در \lr{{Blender 5.3.1}} با شبکه \lr{{YOLOv8m-pose (imgsz=1280)}} در ۶ سناریوی استاندارد (\lr{{S1}} تا \lr{{S6}}) سه نتیجه کلیدی را اثبات کرد: اولاً، مقایسه \lr{{S1}} با سناریوی کنترل پاهای ثابت (\lr{{S6}}) نشان داد حذف حرکت پاها نرخ تشخیص را از ۷۴/۴ درصد به ۱۳/۳ تا ۲۰/۰ درصد سقوط می‌دهد. ثانیاً، در نسخه رسمی دور دوم (\lr{{v02}}) با اعمال انحنای ۵ درجه تنه، پیراهن آستین‌بلند مشکی، کلاهک مو و اصلاح کنتراست کفش، خطای تخمین فاصله تک‌دوربینی در شب (\lr{{S5}}) بین ۵۸ تا ۷۰ درصد کاهش یافت (از ۲/۱ متر به ۰/۶۲ تا ۰/۹۰ متر) و در تمامی سناریوها ترمز \lr{{AEB}} با حاشیه ایمنی بالای ۵/۶ متر خودرو را متوقف کرد. ثالثاً، مکانیزم \lr{{mechA\_hip}} با نصف تعداد قطعات (۳۰ قطعه)، زمان مونتاژ ۲۲۵/۵ ثانیه و نرخ تشخیص ۶۷/۸ درصد (فاصله توقف ۸/۳۳ متر)، ساده‌ترین و اقتصادی‌ترین گزینه منطبق بر بند \lr{{D.1}} و مکانیزم \lr{{mechB}} (۵۶ قطعه، ۰/۶۲ کیلوگرم جرم سخت) بهترین گزینه برای کاربردهای نیازمند خم‌شدن کامل زانو شناسایی شدند.

\medskip\noindent\textbf{{واژگان کلیدی:}} آدمک عابر پیاده، \lr{{BS ISO 19206-2:2018}}، ترمز اضطراری خودکار (\lr{{AEB}})، بهینه‌سازی چندهدفه \lr{{NSGA-II}}، طراحی برای مونتاژ (\lr{{DFA}})، مدل‌سازی \lr{{build123d}}، بینایی ماشین \lr{{YOLOv8-pose}}.

% ==================== چکیده انگلیسی ====================
\begin{{latin}}
\chapter*{{Abstract}}
\addcontentsline{{toc}}{{chapter}}{{Abstract}}
Active safety evaluation of Autonomous Emergency Braking for Vulnerable Road Users (AEB VRU) requires articulated Pedestrian Targets (PT) that reproduce human anthropometric, visual, and kinematic signatures while ensuring negligible vehicle damage during impacts up to 60~km/h. This report presents the end-to-end engineering design, parametric \texttt{{build123d}} CAD modeling, simplicity-first multi-objective NSGA-II optimization, and closed-loop computer-vision validation of an adult articulated PT mounted on a low-profile over-runnable carrier in compliance with BS~ISO~19206-2:2018.

Four actuation architectures---hip-only linkage per Clause~D.1 preference (\texttt{{mechA\_hip}}), two-stage hip--knee linkage (\texttt{{mechA}}), carrier-driven belt/cable pulleys (\texttt{{mechB}}), and direct joint servos (\texttt{{mechC}})---were optimized across 3,024 evaluations prioritizing assembly simplicity ($w_{{J2}}=0.50$), impact safety ($w_{{J1}}=0.30$), and lifecycle cost ($w_{{J3}}=0.20$). Moving actuation into the carrier cuts rigid hazard mass above bumper height ($z>0.55$~m) from 4.05~kg (\texttt{{mechC}}) to 0.43--0.64~kg, eliminating windshield fracture risk at 60~km/h and winning 99.9\% of 1,000 Monte Carlo robustness trials. Closed-loop \texttt{{YOLOv8m-pose}} (\texttt{{imgsz=1280}}) validation across 26 Blender~5.3.1 runs confirms that static legs (\texttt{{S6}}) collapse detection from 74\% to 13--20\%, whereas Iteration~2 ISO visual/posture upgrades cut nighttime monocular depth MAE by 58--70\% (down to 0.62--0.90~m) with collision-free AEB clearances exceeding 5.6~m across all mechanisms.
\end{{latin}}

\tableofcontents
\listoffigures
\listoftables

\clearpage
\pagenumbering{{arabic}}

\input{{fa_chapters/ch01_intro_standard}}
\input{{fa_chapters/ch02_concept_kinematics}}
\input{{fa_chapters/ch03_cad_mechanical}}
\input{{fa_chapters/ch04_optimization_dynamics}}
\input{{fa_chapters/ch05_cv_validation}}
\input{{fa_chapters/ch06_conclusion_roadmap}}

\end{{document}}
"""
    atomic_write(DOCS / "report_fa.tex", main_tex)

    # ==================== CHAPTER 1 ====================
    ch01 = r"""\chapter{بیان مسئله، الزامات استاندارد \lr{BS ISO 19206-2:2018} و روش‌شناسی طراحی}

\section{مقدمه و انگیزه مهندسی}
توسعه سریع سامانه‌های پیشرفته کمک‌راننده (\lr{ADAS}) و به‌ویژه ترمز اضطراری خودکار برای کاربران آسیب‌پذیر جاده (\lr{AEB VRU})، بخش بزرگی از آزمون‌های تصدیق ایمنی خودرو را به ارزیابی واکنش حسگرها در سناریوهای پیچیده عبور عابر پیاده منتقل کرده است. از آنجا که استفاده از انسان واقعی در مسیر خودروی در حال حرکت به سرعت‌های ۲۰ تا ۶۰ کیلومتر بر ساعت غیرممکن است، استاندارد بین‌المللی \lr{ISO 19206-2} مشخصات دقیق یک \textbf{آدمک هدف عابر پیاده (\lr{Pedestrian Target, PT})} و سامانه حامل آن (\lr{Target Carrier}) را تعریف می‌کند.

طراحی چنین سامانه آزمایشگاهی در عمل با یک تعارض بنیادی چندرشته‌ای روبه‌روست:
\begin{enumerate}
  \item \textbf{تعارض بین واقع‌گرایی ادراکی و ایمنی برخورد:} حسگرهای بینایی ماشین (دوربین‌های مونو و استریو)، رادارهای \lr{76--81 GHz} و لیدار برای تشخیص عابر پیاده به تناسبات دقیق اندام، کنتراست بصری لباس و حرکت هماهنگ پاها (\lr{Articulation}) وابسته‌اند. افزودن موتور، گیربکس و اسکلت صلب برای تحقق این حرکت، جرم سخت در ارتفاع کاپوت و شیشه جلو را افزایش داده و خطر خسارت به خودروی آزمون را بالا می‌برد.
  \item \textbf{تعارض بین پیچیدگی سینماتیکی و سادگی تعمیر در میدان آزمون:} در یک کمپین آزمون استاندارد، آدمک ده‌ها بار مورد برخورد قرار می‌گیرد. اگر مکانیزم داخلی پیچیده و پرقطعه باشد یا برای سرهم‌بندی مجدد نیاز به ابزار تخصصی داشته باشد، هزینه توقف پیست آزمون (\lr{Proving Ground Downtime}) به‌شدت افزایش می‌یابد.
  \item \textbf{تعارض میان ابعاد ارابه حامل و تداخل حسگرها:} ارابه متحرک باید پایداری واژگونی در برابر شتاب‌گیری و باد جانبی را تأمین کند، موتور محرک را در خود جای دهد و قابلیت عبور چرخ خودرو از روی خود (\lr{Over-runnable}) را داشته باشد، اما هم‌زمان نباید وارد کادر تشخیص دوربین (\lr{Bounding Box}) شده یا بازتاب راداری غیرواقعی ایجاد کند.
\end{enumerate}

هدف اصلی این پروژه، طراحی مهندسی و اعتبارسنجی یک آدمک عابر پیاده بزرگسال مفصل‌دار با \textbf{اولویت اول سادگی طراحی و مونتاژ (\lr{Simplicity-First})} در کنار حفظ کامل ایمنی برخورد در ۶۰ کیلومتر بر ساعت و دقت ادراکی در شبکه‌های بینایی ماشین است.

\section{الزامات استخراج‌شده از استاندارد رسمی \lr{BS ISO 19206-2:2018}}
به‌منظور جلوگیری از اتکا به فرضیات تقریبی، نسخه رسمی استاندارد \lr{BS ISO 19206-2:2018} به‌طور مستقیم تحلیل و الزامات کمی آن در چهار حوزه ایمنی، ابعاد آنتروپومتریک، خواص بصری و سینماتیک مفصلی استخراج شد.

\subsection{الزامات ایمنی برخورد، تعمیرپذیری و شرایط محیطی (بندهای ۵/۳ تا ۵/۵)}
\begin{itemize}
  \item \textbf{ایمنی برخورد تا ۶۰ کیلومتر بر ساعت (بند ۵/۳):} راننده خودروی آزمون (\lr{SV}) نباید در معرض هیچ ریسک آسیب جانی قرار گیرد و آدمک و اجزای آن هنگام برخورد در سرعت نسبی \lr{60 km/h} نباید آسیبی فراتر از خسارت سطحی و ظاهری (\lr{Cosmetic Damage}) به خودرو وارد کنند. این الزام مستقیماً سرعت طراحی ما را در دور دوم از ۴۰ به ۶۰ کیلومتر بر ساعت (معادل افزایش ۲/۲۵ برابری انرژی جنبشی) ارتقا داد.
  \item \textbf{تعمیرپذیری میدانی با ابزار دستی (بند ۵/۴):} آدمک باید پس از برخوردها تا سرعت ۶۰ کیلومتر بر ساعت به‌آسانی و با ابزارهای دستی ساده در محل آزمون سرهم‌بندی یا تعمیر شود. این بند پشتوانه مستقیم انتخاب وزن ۵۰ درصدی برای شاخص سادگی مونتاژ (\lr{DFA}) و استفاده از اتصالات مغناطیسی جداشونده بدون ابزار است.
  \item \textbf{بازه دمایی عملکرد و انبارش (بند ۵/۵):} سامانه باید تمام الزامات خود را در بازه دمایی $-5^\circ\text{C}$ تا $+40^\circ\text{C}$ حفظ کند و در انبارش بین $-20^\circ\text{C}$ تا $+80^\circ\text{C}$ دچار تخریب خواص مکانیکی (نظیر تردشدن فوم یا افت نیروی آهنربا) نشود.
\end{itemize}

\subsection{ابعاد مرجع و وضعیت بدنی عابر پیاده بزرگسال (بند ۵/۶/۱ و پیوست \lr{A})}
بر اساس بند ۵/۶/۱، وضعیت بدنی عابر پیاده بزرگسال در حالت راه‌رفتن باید دارای \textbf{خمیدگی طبیعی به میزان ۵ درجه رو به جلو} ($85^\circ \pm 2^\circ$ نسبت به افق) باشد. جدول~\ref{tab:iso_annex_a} تمامی ابعاد و تلرانس‌های الزامی استخراج‌شده از جدول \lr{A.1} استاندارد را که مستقیماً به مدل پارامتریک \lr{build123d} در دور دوم تزریق شده‌اند، خلاصه می‌کند.

\begin{table}[H]
\centering
\small
\caption{ابعاد و تلرانس‌های الزامی آدمک بزرگسال از جدول \lr{A.1} استاندارد \lr{BS ISO 19206-2:2018} و مقادیر پیاده‌سازی‌شده در مدل \lr{CAD} دور دوم}
\label{tab:iso_annex_a}
\begin{latin}
\begin{tabular}{lcccc}
\toprule
Segment / Parameter & Direction & ISO Nominal & Tolerance & CAD v02 Value \\
\midrule
Body height (inclusive shoes) & Vertical & 1800 mm & $\pm 20$ mm & 1800.0 mm \\
H-Point height (from road) & Vertical & 923 mm & $\pm 20$ mm & 923.0 mm \\
Shoulder height & Vertical & 1500 mm & $\pm 20$ mm & 1500.0 mm \\
Shoulder width & Lateral & 500 mm & $\pm 20$ mm & 500.0 mm \\
Head height & Vertical & 260 mm & $\pm 10$ mm & 260.0 mm \\
Head width & Lateral & 170 mm & $\pm 10$ mm & 170.0 mm \\
Torso depth & Longitudinal & 235 mm & $\pm 10$ mm & 235.0 mm \\
Heel-to-heel distance (static) & Long. / Lat. & 315 / 147 mm & $\pm 10$ mm & 315 / 147 mm \\
Torso angle (from horizontal) & Longitudinal & $85^\circ$ ($5^\circ$ lean) & $\pm 2^\circ$ & $85.0^\circ$ ($5^\circ$ lean) \\
Upper arm angles (R / L, static) & Longitudinal & $60^\circ$ / $110^\circ$ & $\pm 2^\circ$ & Articulated / $60^\circ$--$110^\circ$ \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\subsection{الزامات بصری، مادون قرمز نزدیک و رابط ارابه (پیوست‌های \lr{B}، \lr{D} و \lr{F})}
\begin{itemize}
  \item \textbf{خواص بصری و پوشاک (بند ۶/۲/۳ و پیوست \lr{B.2.1}):} هیچ قطعه براق یا بازتابنده مرئی نباید روی آدمک وجود داشته باشد. سطوح پوست (سر و دست‌ها) باید مات و هم‌رنگ پوست انسان باشند؛ موی سر با بافت یا کلاهک مشکی شبیه‌سازی شود و پوشش شامل \textbf{تی‌شرت آستین‌بلند مشکی} و \textbf{شلوار جین آبی مات} بدون چروک‌های مسطح و غیرطبیعی باشد. همچنین مطابق جدول \lr{B.1}، وزن سطحی پارچه کمتر از \lr{300 g/m$^2$}، مقاومت آبی بیش از \lr{600 mm}، استحکام پارگی بیش از \lr{159 kg} و بازتابش مادون قرمز نزدیک (\lr{850--910 nm}) در بازه ۴۰ تا ۶۰ درصد توصیه شده است.
  \item \textbf{مفصل‌بندی و راهرو سرعت (پیوست \lr{D}):} مطابق بند \lr{D.1}، حرکت پاها الزامی و حرکت دست‌ها اختیاری است و استاندارد به‌صراحت بیان می‌کند که \textit{«به‌منظور دستیابی به استحکام و مقرون‌به‌صرفه بودن، مفصل‌دار کردن فقط ران (\lr{Hip-Only}) ترجیح داده می‌شود.»} همچنین طبق بند \lr{D.2}، صفحه حرکت پاها باید با تلرانس $\pm 1^\circ$ موازی مسیر حرکت بوده، سرعت تنه و نقطه \lr{H} یکنواخت باشد و سرعت افقی زانو و مچ پا درون راهرو $\pm 3\sigma$ شکل \lr{D.1} قرار گیرد.
  \item \textbf{رابط ارابه حامل (پیوست \lr{F}):} رابط مرجع بین آدمک و ارابه باید دارای سطح مقطع راداری ناچیز، قابلیت رهاشدن در جهت برخورد، سیم‌های پایدارکننده (\lr{Stabilizing Wires}) و قفل مغناطیسی (\lr{Magnetic Locking Device}) باشد.
\end{itemize}

\section{روش‌شناسی طراحی حلقه بسته دوحلقه‌ای}
برای غلبه بر ضعف روش‌های طراحی سنتی که مکانیک و بینایی ماشین را جداگانه تحلیل می‌کنند، یک معماری طراحی \textbf{دوحلقه‌ای خودکار (\lr{Closed-Loop Co-Design})} در محیط پایتون پیاده‌سازی شد:
\begin{enumerate}
  \item \textbf{حلقه داخلی (سنتز، بهینه‌سازی و \lr{CAD} روی \lr{Apple Silicon macOS}):} الگوریتم ژنتیک چندهدفه \lr{NSGA-II} روی بردار ۶ متغیر طراحی (چگالی فوم، ضخامت فوم، قطر لوله اسکلت، نوع مفصل جداشونده، ارتفاع ارابه و تعداد مراحل لینک) اجرا شده و تمام ارزیابی‌ها در پایگاه داده رابطه‌ای \lr{SQLite} (\lr{data/experiments.db}) ذخیره می‌شوند. برای نقاط منتخب جبهه پارتو، هسته \lr{build123d} مدل سالید واقعی (\lr{STEP/STL}) را تولید و جرم، مرکز ثقل و جرم سخت بالای سپر ($z>0.55\,\text{m}$) را محاسبه می‌کند.
  \item \textbf{حلقه بیرونی (شبیه‌سازی گرافیکی و اعتبارسنجی \lr{YOLO/AEB} با پردازش ابری \lr{GPU}):} فایل‌های \lr{STL} مستقیم وارد موتور \lr{Blender 5.3.1 (EEVEE)} شده و در ۶ سناریوی \lr{Euro NCAP / ISO} (جدول~\ref{tab:scenarios_def}) رندر می‌شوند. ویدیوهای تولیدی از طریق یک صف خودکار مبتنی بر گیت‌هاب به کارگرهای \lr{Google Colab T4 GPU} ارسال شده و تحت شبکه \lr{YOLOv8m-pose (imgsz=1280)} نرخ تشخیص، اطمینان، خطای فاصله تک‌دوربینی، نشت کادر روی ارابه و زمان فعال‌سازی ترمز \lr{AEB} استخراج و به‌عنوان بازخورد به دور دوم بهینه‌سازی برگردانده می‌شوند.
\end{enumerate}

\begin{table}[H]
\centering
\small
\caption{تعریف ۶ سناریوی استاندارد پیاده‌سازی‌شده در محیط شبیه‌سازی \lr{Blender 5.3.1} (مدت هر سناریو ۳ ثانیه، ۹۰ فریم در \lr{1280$\times$720})}
\label{tab:scenarios_def}
\begin{latin}
\begin{tabular}{llccccp{4.3cm}}
\toprule
ID & Protocol & $v_{\text{ped}}$ & $v_{\text{car}}$ & $d_0$ & Mode & Verification Objective \\
\midrule
S1 & CPNA Day & 5 km/h & 36 km/h & 30 m & Crossing Day & Baseline near-side crossing \\
S2 & CPFA Fast & 8 km/h & 50 km/h & 40 m & Crossing Day & Fast gait \& high-speed AEB \\
S3 & CPNO Occl. & 5 km/h & 40 km/h & 32 m & Occluded Day & Emergence behind parked car \\
S4 & CPLA Long. & 5 km/h & 40 km/h & 30 m & Rear View & Longitudinal walking away \\
S5 & CPNA Night & 5 km/h & 36 km/h & 30 m & Headlights & Low-light headlight contrast \\
S6 & Control & 5 km/h & 36 km/h & 30 m & Static Legs & Negative control (articulation proof) \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}
"""
    atomic_write(CHAP / "ch01_intro_standard.tex", ch01)

    # ==================== CHAPTER 2 ====================
    ch02 = r"""\chapter{طراحی مفهومی چهار معماری مکانیزم و تحلیل سینماتیک گام‌برداری}

\section{معماری‌های کاندیدای حرکت مفصلی پا}
قلب طراحی مکانیکی آدمک عابر پیاده، نحوه تولید حرکت رفت‌وبرگشتی هماهنگ پاها و محل قرارگیری محرک (موتور و باتری) است. با تحلیل نمونه‌های تجاری و الزامات استاندارد \lr{BS ISO 19206-2:2018}، چهار مفهوم طراحی متمایز تعریف و مدل‌سازی شدند که تفاوت کلیدی آن‌ها در دو محور \textbf{تعداد مفاصل فعال} (فقط ران در برابر ران+زانو) و \textbf{موقعیت محرک} (داخل ارابه ایمن در ارتفاع زیر ۰/۰۶ متر در برابر داخل بدنه در ارتفاع بالای ۰/۵۵ متر) قرار دارد:

\begin{itemize}
  \item \textbf{مفهوم \lr{A0} (\lr{mechA\_hip} --- لینک تک‌مفصلی فقط ران، منطبق بر ترجیح بند \lr{D.1}):} در این معماری که در دور دوم پس از تحلیل متن رسمی پیوست \lr{D} اضافه شد، موتور محرک داخل حفره محافظت‌شده ارابه قرار دارد و از طریق یک لنگ و میله رابط سبک، فقط مفاصل ران را به‌صورت هم‌فاز مخالف ($\Delta\phi=180^\circ$) نوسان می‌دهد. زانوها با زاویه ارگونومیک ثابت $8^\circ$ شکل داده شده‌اند. نتیجه این تصمیم، کاهش شمار قطعات به تنها ۳۰ قطعه (۱۱ قطعه یکتا) و جرم سخت بالای سپر به ۰/۴۳ کیلوگرم است.
  \item \textbf{مفهوم \lr{A} (\lr{mechA} --- لینک میله‌ای مکانیکی ران و زانو با موتور در ارابه):} در نسخه تک‌مرحله‌ای، یک سازوکار چهارمیله‌ای ساده هم‌زمان ران و زانو را می‌راند (۴۴ قطعه)، اما به‌دلیل عدم تقارن منحنی خمش زانو در فاز استانس و سوئینگ، خطای ردیابی آن به $7.7^\circ$ می‌رسد و قید $5^\circ$ را رد می‌کند. از این رو، بهینه‌ساز به‌طور خودکار ساختار \textbf{دومرحله‌ای (\lr{2-Stage Geared Pushrod})} با ۶۲ قطعه را انتخاب می‌کند که خطای زانو را به $3.0^\circ$ کاهش می‌دهد.
  \item \textbf{مفهوم \lr{B} (\lr{mechB} --- انتقال قدرت تسمه تایمینگ و کابل از ارابه):} موتور و باتری همچنان درون ارابه کم‌ارتفاع باقی می‌مانند و حرکت از طریق پولی‌های آلومینیومی/پلیمری سبک (\lr{POM/Al})، تسمه‌های \lr{HTD} و کابل‌های داینیما (\lr{Dyneema}) به ران و زانو منتقل می‌شود. این معماری با ۵۶ قطعه، هم خطای سینماتیکی بسیار پایین ($1.5^\circ$) دارد و هم جرم سخت بالای سپر را در محدوده بسیار ایمن ۰/۶۲ کیلوگرم نگه می‌دارد.
  \item \textbf{مفهوم \lr{C} (\lr{mechC} --- سرووموتور مستقیم داخل مفاصل ران و زانو):} چهار سرووموتور پرگشتاور مستقیماً در مفاصل ران و زانو و بسته باتری/کنترلر داخل تنه نصب می‌شوند. این ساختار با ۴۲ قطعه بهترین دقت زاویه‌ای ($0.5^\circ$) و ساده‌ترین کنترل نرم‌افزاری را دارد، اما به‌دلیل تمرکز ۴/۰۵ کیلوگرم جرم صلب فلزی در ارتفاع بالای سپر ($z>0.55\,\text{m}$) و نیاز به پین برشی به‌جای قفل مغناطیسی، چالش جدی ایمنی برخورد و تعمیرپذیری ایجاد می‌کند.
\end{itemize}

جدول~\ref{tab:concept_matrix} مقایسه کیفی و ساختاری هر چهار معماری کاندیدا را پیش از ورود به مرحله بهینه‌سازی عددی نمایش می‌دهد.

\begin{table}[H]
\centering
\small
\caption{ماتریس مقایسه مفهومی و ساختاری چهار معماری کاندیدای حرکت پا در آدمک عابر پیاده}
\label{tab:concept_matrix}
\begin{latin}
\begin{tabular}{lcccc}
\toprule
Feature / Criterion & \texttt{mechA\_hip} & \texttt{mechA} (2-stg) & \texttt{mechB} & \texttt{mechC} \\
\midrule
Actuator Location & Carrier ($z<0.06$m) & Carrier ($z<0.06$m) & Carrier ($z<0.06$m) & In-Joint ($z>0.55$m) \\
Articulated Joints & Hip only (ISO D.1) & Hip + Knee & Hip + Knee & Hip + Knee \\
Nominal Part Count & 30 (11 unique) & 62 (21 unique) & 56 (22 unique) & 42 (14 unique) \\
Breakaway Compatibility & Magnetic (0 tool) & Magnetic (0 tool) & Magnetic (0 tool) & Shear Pin (1 tool) \\
Knee Angle RMSE [deg] & Fixed $8^\circ$ (D.1) & $3.0^\circ$ (Pass) & $1.5^\circ$ (Pass) & $0.5^\circ$ (Pass) \\
Ankle Vel. RMSE @ 5 km/h & 0.655 m/s & 0.288 m/s & 0.115 m/s & 0.040 m/s \\
Knee Vel. RMSE @ 5 km/h & 0.753 m/s & 0.067 m/s & 0.033 m/s & 0.013 m/s \\
Upper Hard Mass (CAD v02) & 0.43 kg & 0.64 kg & 0.62 kg & 4.05 kg \\
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\section{مدل‌سازی سینماتیک گام‌برداری و تحلیل تطابق با پیوست \lr{D}}
برای همگام‌سازی حرکت پاها با سرعت پیشروی آدمک ($v_{\text{ped}}$) مطابق بند \lr{D.2} استاندارد، فاز چرخه گام‌برداری $u \in [0, 1)$ بر اساس طول گام مرجع ($L_{\text{stride}} = 1.30\,\text{m}$ در سرعت \lr{5 km/h} و $1.65\,\text{m}$ در \lr{8 km/h}) تعریف می‌شود:
\begin{equation}
u_L(t) = \left(\frac{v_{\text{ped}}\,t}{L_{\text{stride}}}\right) \bmod 1, \qquad u_R(t) = \left(u_L(t) + 0.5\right) \bmod 1
\end{equation}
با معلوم‌بودن زوایای ران $\theta_h(u)$ و زانو $\theta_k(u)$ و طول مؤثر ران و ساق ($l_t = 0.430\,\text{m}$ و $l_s = 0.418\,\text{m}$)، موقعیت افقی زانو و مچ پا نسبت به نقطه \lr{H} و سرعت افقی مطلق آن‌ها (برای ارزیابی راهرو $\pm 3\sigma$ پیوست \lr{D} و امضای میکرو-داپلر رادار بند ۶/۳/۴) از روابط زیر به‌دست می‌آید:
\begin{equation}
x_{\text{knee}}(t) = l_t \sin\theta_h(t), \qquad x_{\text{ankle}}(t) = x_{\text{knee}}(t) + l_s \sin\!\big(\theta_h(t) - \theta_k(t)\big)
\end{equation}
\begin{equation}
v_{\text{knee}}(t) = v_{\text{ped}} + \frac{dx_{\text{knee}}}{dt}, \qquad v_{\text{ankle}}(t) = v_{\text{ped}} + \frac{dx_{\text{ankle}}}{dt}
\end{equation}

شکل~\ref{fig:gait_kinematics} مقایسه دقیق منحنی‌های ردیابی زاویه ران و زانو را در یک چرخه کامل گام‌برداری برای معماری‌های مختلف در برابر منحنی مرجع و باند تلرانس $\pm 5^\circ$ نشان می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.96\textwidth]{figures/fig01_gait_kinematics.png}
\caption{مقایسه ردیابی زوایای مفصل ران (چپ) و زانو (راست) در یک چرخه کامل گام‌برداری برای مکانیزم‌های \lr{mechA} (تک‌مرحله‌ای مردود و دومرحله‌ای قبول)، \lr{mechB} و \lr{mechC} در برابر منحنی مرجع و باند تلرانس $\pm 5^\circ$.}
\label{fig:gait_kinematics}
\end{figure}

همان‌گونه که در نمودار سمت چپ شکل~\ref{fig:gait_kinematics} مشاهده می‌شود، حرکت مفصل ران ذاتاً رفتاری شبه‌سینوسی و متقارن (از حدود $-15^\circ$ بازشدن در انتهای فاز استانس تا $+31^\circ$ خم‌شدن در فاز سوئینگ) دارد؛ بنابراین تقریباً تمام مکانیزم‌ها حتی با یک سازوکار لنگ-لغزنده ساده می‌توانند زاویه ران را با خطای بسیار کم در باند مجاز دنبال کنند. اما نقطه تمایز اصلی در نمودار سمت راست (مفصل زانو) رخ می‌دهد: منحنی زانوی انسان دارای دو قله نامتقارن است (یک خمش کوچک $16^\circ$ برای جذب ضربه پاشنه در ۱۵ درصد چرخه و یک خمش عمیق $62^\circ$ برای عبور پنجه از زمین در ۶۰ درصد چرخه). یک لینک تک‌مرحله‌ای ساده (\lr{mechA 1-stage}، خط‌چین نارنجی) نمی‌تواند این دوهارمونیک نامتقارن را تولید کند و در بازه ۲۰ تا ۷۵ درصد چرخه با خطای ریشه میانگین مربعات $7.7^\circ$ از باند تلرانس $\pm 5^\circ$ خارج می‌شود.

اضافه‌کردن مرحله دوم انتقال حرکت در \lr{mechA (2-stage)} خطای زانو را به $3.0^\circ$ کاهش می‌دهد و آن را کاملاً درون باند مجاز قرار می‌دهد، اما بهای آن افزایش تعداد قطعات از ۴۴ به ۶۲ قطعه است. در مقابل، سیستم تسمه/کابل \lr{mechB} با خطای $1.5^\circ$ و سرووی مستقیم \lr{mechC} با خطای $0.5^\circ$ ردیابی بسیار دقیق‌تری ارائه می‌دهند. از منظر معیار سرعت پیوست \lr{D} در سرعت \lr{5 km/h} (جدول~\ref{tab:concept_matrix})، خطای سرعت مچ پا برای \lr{mechC}، \lr{mechB} و \lr{mechA} دومرحله‌ای به‌ترتیب تنها \lr{0.040}، \lr{0.115} و \lr{0.288 m/s} است؛ در حالی که مکانیزم ساده‌شده \lr{mechA\_hip} با وجود زانوی ثابت $8^\circ$ توانسته است سرعت بیشینه مچ پا را به \lr{3.963 m/s} (بسیار نزدیک به مقدار واقعی \lr{4.16--4.44 m/s}) و خطای سرعت مچ پا را به \lr{0.655 m/s} برساند. این تحلیل سینماتیکی نشان می‌دهد که انتخاب نهایی میان \lr{mechA\_hip} و \lr{mechB/mechA} صرفاً یک تصمیم هندسی نیست، بلکه باید از طریق آزمون تجربی بینایی ماشین (فصل ۵) بررسی شود که آیا دوربین و شبکه عصبی تفاوت میان خمش واقعی زانو و حرکت فقط ران را تشخیص می‌دهند یا خیر.
"""
    atomic_write(CHAP / "ch02_concept_kinematics.tex", ch02)


def compile_xelatex():
    xe = shutil.which("xelatex") or ("/Library/TeX/texbin/xelatex" if Path("/Library/TeX/texbin/xelatex").exists() else None)
    if not xe:
        sys.exit("ERROR: xelatex not found. Install MacTeX or add /Library/TeX/texbin to PATH.")
    for p in (1, 2):
        res = subprocess.run(
            [xe, "-interaction=nonstopmode", "-halt-on-error", "report_fa.tex"],
            cwd=DOCS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if res.returncode != 0:
            print(f"XeLaTeX pass {p} FAILED! Tail of log:\n" + "\n".join(res.stdout.splitlines()[-28:]))
            sys.exit(1)
    print(f"SUCCESS: Phase 1 compiled -> {DOCS / 'report_fa.pdf'}")


if __name__ == "__main__":
    build_phase1()
    compile_xelatex()
