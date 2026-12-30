#!/usr/bin/env python3
r"""
Phase 4:
- Author complete Chapter 5 (Blender 5.3.1 Rendering, 26-Run Closed-Loop YOLOv8/AEB Validation,
  Resolution & Model-Scale Benchmark, and v01 vs. v02 ISO Upgrade) with 8 figures and
  2 analytical Persian paragraphs below every figure.
- Sanitize bidi parentheses in Chapters 4 & 5, then compile docs/report_fa.pdf.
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


def build_ch05():
    cv = pd.read_csv(ROOT / "data" / "exports" / "cv_summary.csv")
    cv["ver"] = cv["run_id"].str.extract(r"_(v\d+)_")
    cv = cv.sort_values(["ver", "scenario", "mechanism"])

    v1_rows = []
    for _, r in cv[cv["ver"] == "v01"].iterrows():
        t_aeb = f"{r['aeb_trigger_time_s']:.2f}" if pd.notna(r["aeb_trigger_time_s"]) else "--"
        clr = f"{r['final_clearance_m']:.2f}" if pd.notna(r["final_clearance_m"]) else "--"
        leak = f"{r['carrier_bbox_leakage_px']:.1f}" if pd.notna(r["carrier_bbox_leakage_px"]) else "--"
        kr = f"{r['pose_knee_rmse_deg']:.1f}" if pd.notna(r["pose_knee_rmse_deg"]) else "--"
        v1_rows.append(
            f"{r['scenario']} & {tex_esc(r['mechanism'])} & {r['detection_rate_pct']:.1f} & "
            f"{r['mean_confidence']:.3f} & {r['depth_mae_m']:.2f} & {kr} & {t_aeb} & {clr} & {leak} \\\\"
        )
    v1_tex = "\n".join(v1_rows)

    v2_rows = []
    for _, r in cv[cv["ver"] == "v02"].iterrows():
        t_aeb = f"{r['aeb_trigger_time_s']:.2f}" if pd.notna(r["aeb_trigger_time_s"]) else "--"
        clr = f"{r['final_clearance_m']:.2f}" if pd.notna(r["final_clearance_m"]) else "--"
        leak = f"{r['carrier_bbox_leakage_px']:.1f}" if pd.notna(r["carrier_bbox_leakage_px"]) else "--"
        kr = f"{r['pose_knee_rmse_deg']:.1f}" if pd.notna(r["pose_knee_rmse_deg"]) else "--"
        v2_rows.append(
            f"{r['scenario']} & {tex_esc(r['mechanism'])} & {r['detection_rate_pct']:.1f} & "
            f"{r['mean_confidence']:.3f} & {r['depth_mae_m']:.2f} & {kr} & {t_aeb} & {clr} & {leak} \\\\"
        )
    v2_tex = "\n".join(v2_rows)

    b19 = pd.read_csv(AI_TABS / "fig19_yolo_models_benchmark.csv")
    b19_rows = []
    for _, r in b19.iterrows():
        mae = f"{r['depth_mae_m']:.3f}" if pd.notna(r["depth_mae_m"]) else "--"
        b19_rows.append(
            f"{tex_esc(r['model'])} & {int(r['imgsz'])} & {r['fps']:.1f} & {r['det_rate_pct']:.1f} & "
            f"{r['mean_conf']:.3f} & {mae} \\\\"
        )
    b19_tex = "\n".join(b19_rows)

    ch05 = r"""\chapter{شبیه‌سازی گرافیکی \lr{Blender} و اعتبارسنجی حلقه بسته بینایی ماشین و \lr{AEB}}

\section{پیکربندی محیط رندر فیزیکی و مدل ریاضی ادراک و ترمز \lr{AEB}}
به‌منظور اعتبارسنجی عملکرد ادراکی آدمک‌های طراحی‌شده پیش از ساخت نمونه اولیه، فایل‌های \lr{STL} استخراج‌شده از \lr{build123d} مستقیماً وارد موتور رندر \lr{Blender 5.3.1 (EEVEE)} شدند. دوربین مجازی جلوی خودروی آزمون در ارتفاع استاندارد \lr{1.30 m} با فاصله کانونی \lr{$f = 35\,\mathrm{mm}$}، عرض حسگر \lr{$W_s = 36\,\mathrm{mm}$} و رزولوشن \lr{1280$\times$720} پیکسل در نرخ \lr{30 FPS} کالیبره شد. بر این اساس، فاصله کانونی بر حسب پیکسل برابر $f_{\mathrm{px}} = (35 / 36) \times 1280 = 1244.44\,\mathrm{px}$ بوده و فاصله تخمینی تک‌دوربینی از ارتفاع کادر تشخیص شبکه عصبی \lr{YOLOv8-pose} با فرض قد استاندارد \lr{$H_{\mathrm{PT}} = 1.80\,\mathrm{m}$} محاسبه می‌شود:
\begin{equation}
\hat{d}(t) = \frac{f_{\mathrm{px}} \cdot H_{\mathrm{PT}}}{y_2(t) - y_1(t)}, \qquad \frac{\partial \hat{d}}{\partial \Delta y} \propto -\frac{d^2}{f_{\mathrm{px}} H_{\mathrm{PT}}}
\end{equation}
همان‌گونه که مشتق رابطه بالا نشان می‌دهد، حساسیت خطای عمق تک‌دوربینی با \textbf{مجذور فاصله \lr{($d^2$)}} رشد می‌کند؛ در نتیجه، هرچند تشخیص زودهنگام‌تر عابر پیاده در فواصل ۲۵ تا ۳۰ متری برای فعال‌سازی به‌موقع \lr{AEB} بسیار ارزشمند است، اما خطای تنها ۲ تا ۳ پیکسل در ارتفاع کادر در فاصله ۲۸ متری می‌تواند بیش از ۱ متر خطای عمق لحظه‌ای ایجاد کند.

برای ارزیابی تداخل بصری ارابه کم‌ارتفاع با تشخیص آدمک، معیار \textbf{نشت کادر روی ارابه \lr{(Carrier BBox Leakage)}} به‌صورت اختلاف لبه پایینی کادر تشخیص شبکه عصبی از لبه پایینی واقعی کفش‌های آدمک (بر حسب پیکسل از فایل \lr{ground\_truth.csv}) تعریف شد:
\begin{equation}
L_{\mathrm{carrier}} = y_{2,\mathrm{YOLO}} - y_{2,\mathrm{dummy}}
\end{equation}
مقدار $L_{\mathrm{carrier}} \le 0$ نشان‌دهنده عدم ورود ارابه به کادر تشخیص است و مقادیر منفی بسیار بزرگ بیانگر بریده‌شدن کفش‌ها از پایین کادر (به‌دلیل کمبود کنتراست کفش با آسفالت) خواهند بود. همچنین منطق ترمز اضطراری \lr{AEB} پس از هموارسازی ۵ فریمی فاصله تخمینی و محاسبه زمان تا برخورد ($\mathrm{TTC} = \hat{d}_{\mathrm{smooth}} / \hat{v}_{\mathrm{rel}}$)، در لحظه عبور از آستانه $\mathrm{TTC} \le 1.5\,\mathrm{s}$ (در فاصله زیر \lr{28 m}) ترمز با شتاب منفی \lr{$-6.0\,\mathrm{m/s^2}$} را فعال کرده و حاشیه فاصله توقف نهایی تا آدمک (\lr{Final Clearance}) را ثبت می‌کند.

شکل~\ref{fig:scenarios_montage} نمای بصری هر شش سناریوی استاندارد رندرشده در موتور \lr{Blender 5.3.1} را در فریم میانی (فریم ۶۰) برای مکانیزم \lr{mechB} به نمایش می‌گذارد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig11_scenarios_visual_montage.png}
\caption{تأیید بصری رندر هر شش سناریوی استاندارد \lr{(S1--S6)} در موتور \lr{Blender 5.3.1} برای مکانیزم \lr{mechB} در فریم ۶۰: عبور روز \lr{(S1)}، عبور سریع \lr{(S2)}، خروج از پشت خودروی پارک‌شده \lr{(S3)}، حرکت طولی \lr{(S4)}، آزمون شب با چراغ جلو \lr{(S5)} و کنترل پاهای ثابت \lr{(S6)}.}
\label{fig:scenarios_montage}
\end{figure}

نگاهی به شش پنل شکل~\ref{fig:scenarios_montage} پوشش کامل چالش‌های ادراکی استاندارد \lr{Euro NCAP AEB VRU} را تأیید می‌کند. در سناریوهای روز (\lr{S1} و \lr{S2}) کنتراست واضح پیراهن مشکی و شلوار جین آبی در برابر آسفالت روشن و خط‌کشی جاده دیده می‌شود، در حالی که ارابه کم‌ارتفاع مات عملاً در سایه زیر پاها محو شده است. در سناریوی \lr{S3}، خودروی سواری پارک‌شده در حاشیه مسیر بخش بزرگی از مسیر اولیه آدمک را مسدود کرده و سیستم ادراک را وادار به تشخیص ناگهانی هنگام خروج عابر از پشت مانع می‌کند.

در ردیف پایینی شکل~\ref{fig:scenarios_montage}، سه آزمون متمایز و حیاتی قرار دارند: در \lr{S4} (حرکت طولی هم‌جهت خودرو) دوربین نمای پشتی آدمک را می‌بیند که نوسان دست‌وپا در صفحه تصویر کوچک‌تر است؛ در \lr{S5} (آزمون شب) تنها منبع نور جفت چراغ جلوی \lr{8500 W} متصل به دوربین است که کنتراست بالاتنه مشکی را در آسمان تاریک به‌شدت کاهش می‌دهد؛ و در \lr{S6} (شاهد منفی) آدمک بدون هیچ حرکتی در مفاصل ران و زانو روی ارابه حرکت می‌کند تا ضرورت مکانیکی مفصل‌بندی به‌صورت علمی سنجیده شود.

\section{نتایج بسته ۱۸ آزمایشی دور اول \lr{(S1--S6 $\times$ mechA/B/C)}}
در دور اول اعتبارسنجی، تمامی ۱۸ ترکیب سناریو و مکانیزم روی \lr{Google Colab T4 GPU} با شبکه \lr{YOLOv8m-pose} در رزولوشن \lr{imgsz=1280} و آستانه اطمینان \lr{0.20} اجرا شدند. جدول~\ref{tab:cv_v01_18} خلاصه کامل مقادیر عددی این ۱۸ اجرا را ارائه می‌دهد و شکل~\ref{fig:cv_heatmaps} چهار نقشه حرارتی مقایسه آن‌ها را نشان می‌دهد.

\begin{table}[H]
\centering
\scriptsize
\caption{خلاصه کمی ۱۸ آزمایش اعتبارسنجی بینایی ماشین و \lr{AEB} در دور اول \lr{(v01)} با \lr{YOLOv8m-pose (imgsz=1280)}}
\label{tab:cv_v01_18}
\begin{latin}
\begin{tabular}{llccccccc}
\toprule
Scen & Mech & Det [\%] & Conf & MAE [m] & Knee [$^\circ$] & $t_{\mathrm{AEB}}$ [s] & Clr [m] & Leak [px] \\
\midrule
""" + v1_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.96\textwidth]{figures/fig08_cv_scenario_heatmaps.png}
\caption{چهار نقشه حرارتی مقایسه ۱۸ آزمایش بینایی ماشین دور اول \lr{(S1--S6 $\times$ mechA/B/C)}: نرخ تشخیص (بالا-چپ)، میانگین اطمینان \lr{YOLO} (بالا-راست)، خطای عمق \lr{MAE} (پایین-چپ) و حاشیه توقف ترمز \lr{AEB} (پایین-راست).}
\label{fig:cv_heatmaps}
\end{figure}

تحلیل ستون‌به‌ستون چهار نقشه حرارتی شکل~\ref{fig:cv_heatmaps} یک یافته بنیادین را آشکار می‌کند: در هر پنج سناریوی فعال (\lr{S1} تا \lr{S5})، تفاوت میان سه مکانیزم \lr{mechA}، \lr{mechB} و \lr{mechC} بسیار ناچیز (در حد ۱ تا ۳ درصد در نرخ تشخیص و کمتر از \lr{0.03} در اطمینان) است؛ به‌عنوان مثال در \lr{S1} نرخ تشخیص هر سه مکانیزم در بازه ۷۳/۳ تا ۷۴/۴ درصد و در \lr{S4} در بازه ۸۳/۳ تا ۸۸/۹ درصد قرار دارد. این یکنواختی نشان می‌دهد که وقتی هر سه مکانیزم قید سینماتیک زانو ($\le 5^\circ$) را برآورده کنند، حسگر دوربین تفاوتی میان لینک مکانیکی، تسمه و سروو قائل نمی‌شود و هزینه و خطر بالای \lr{mechC} هیچ مزیت ادراکی ایجاد نمی‌کند.

از سوی دیگر، مقایسه ردیف‌به‌ردیف شکل~\ref{fig:cv_heatmaps} نقاط چالش‌برانگیز محیطی را دقیقاً شناسایی می‌کند: در \lr{S3} (انسداد پشت خودرو) نرخ تشخیص به‌دلیل پنهان‌بودن فیزیکی آدمک در نیمه اول ویدیو به ۴۷/۸ تا ۵۰/۰ درصد محدود شده، اما به‌محض خروج عابر از پشت مانع با اطمینان بالا (\lr{0.75--0.77}) تشخیص داده می‌شود. در \lr{S5} (شب) نرخ تشخیص ۵۵/۶ تا ۶۰/۰ درصد اما خطای فاصله \lr{MAE} در نسخه اول به بیش از ۲/۱ متر رسیده است که ریشه آن کمبود کنتراست کفش و بالاتنه مشکی در نور چراغ جلو بود و در نسخه دوم (\lr{v02}) برطرف شد.

\section{اثبات تجربی ضرورت پاهای مفصل‌دار و تحلیل پروفیل‌های زمانی}
یکی از مهم‌ترین پرسش‌های طراحی در استاندارد \lr{ISO 19206-2} آن است که آیا حرکت‌دادن پاها واقعاً برای شبکه‌های بینایی ماشین مدرن ضروری است یا یک آدمک صلب ارزان‌تر نیز کافی است؟ شکل~\ref{fig:ablation_traj} پاسخ قطعی تجربی به این پرسش را از طریق مقایسه مستقیم \lr{S1} و \lr{S6} همراه با منحنی‌های زمانی فاصله و اطمینان مکانیزم \lr{mechB} نمایش می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig09_ablation_and_trajectories.png}
\caption{اثبات تجربی ضرورت پاهای مفصل‌دار در مقایسه \lr{S1} با سناریوی کنترل پاهای ثابت \lr{S6} (چپ)، پروفیل زمانی ردیابی فاصله مکانیزم \lr{mechB} در سناریوهای \lr{S1}، \lr{S3} و \lr{S5} (وسط) و پروفیل زمانی اطمینان تشخیص (راست).}
\label{fig:ablation_traj}
\end{figure}

نمودار میله‌ای سمت چپ شکل~\ref{fig:ablation_traj} شواهد آماری قاطعی ارائه می‌دهد: در شرایط کاملاً یکسان نورپردازی، سرعت و پوشش لباس، صرفاً غیرفعال‌کردن مفصل پاها در \lr{S6} نرخ تشخیص \lr{YOLOv8m-pose} را از \textbf{۷۴/۴ درصد} (برای \lr{mechA} و \lr{mechC}) و \textbf{۷۳/۳ درصد} (برای \lr{mechB}) به \textbf{۱۵/۶، ۲۰/۰ و ۱۳/۳ درصد} سقوط داده و میانگین اطمینان را از \lr{0.77} به حدود \lr{0.34--0.35} تنزل داده است. علت این افت شدید آن است که شبکه‌های تخمین حالت انسان روی پوسچرهای گام‌برداری آموزش دیده‌اند و هنگامی که آدمک با پاهای کاملاً عمودی و بی‌حرکت روی جاده سر می‌خورد، سیلوئت آن شبیه یک مانکن یا تابلو جاده‌ای تعبیر شده و تا فواصل بسیار نزدیک نادیده گرفته می‌شود.

دو پنل میانی و سمت راست شکل~\ref{fig:ablation_traj} دینامیک فریم‌به‌فریم تشخیص را در سناریوهای \lr{S1} (روز)، \lr{S3} (انسداد) و \lr{S5} (شب) مقایسه می‌کنند. در \lr{S1} (آبی)، ردیابی فاصله از لحظه $t \approx 0.75\,\mathrm{s}$ (فاصله ۲۲/۳ متر) با انطباق دقیق روی خط‌چین حقیقت زمین (\lr{GT}) آغاز شده و اطمینان به‌سرعت بالای \lr{0.80} پایدار می‌شود. در \lr{S3} (سبزآبی)، تا لحظه $t \approx 1.5\,\mathrm{s}$ که آدمک پشت خودروی پارک‌شده پنهان است هیچ تشخیصی ثبت نمی‌شود، اما بلافاصله پس از پدیدارشدن، اطمینان به بالای \lr{0.75} جهش کرده و فاصله را دقیق دنبال می‌کند؛ در حالی که در \lr{S5} (نارنجی) به‌دلیل افت روشنایی در فاصله دور، نوسان اطمینان بیشتر بوده و خطای فاصله در ابتدای مسیر مشهودتر است.

\section{بررسی عدم تداخل ارابه کم‌ارتفاع \lr{(Carrier Leakage)} و حاشیه ایمنی \lr{AEB}}
یکی از قیود کلیدی طراحی ارابه در فصل ۳، جلوگیری از دیده‌شدن یا واردشدن ارابه به کادر تشخیص عابر پیاده بود. شکل~\ref{fig:leakage_aeb} مقادیر میانگین نشت کادر روی ارابه و حاشیه توقف ترمز \lr{AEB} را در تمامی ۶ سناریو مقایسه می‌کند.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig10_carrier_leakage_and_aeb.png}
\caption{نشت کادر تشخیص روی ارابه کم‌ارتفاع (چپ، مقدار منفی به‌معنای صفر بودن تداخل ارابه است) و حاشیه فاصله توقف سامانه شبیه‌سازی‌شده \lr{AEB} نسبت به مرز ایمنی ۲ متر در شش سناریو (راست).}
\label{fig:leakage_aeb}
\end{figure}

در نمودار سمت چپ شکل~\ref{fig:leakage_aeb} مشاهده می‌شود که در کل ۱۸ آزمایش دور اول، مقدار \lr{carrier\_bbox\_leakage\_px} همواره \textbf{منفی} بوده است؛ یعنی کادر تشخیص \lr{YOLO} هرگز به پایین‌تر از کفش‌ها و به روی بدنه ارابه ۶۵ میلی‌متری گسترش نیافته است و طراحی رنگ مات و ارتفاع کم ارابه در حذف تداخل بصری ۱۰۰ درصد موفق بوده است. با این حال، منفی بودن بیش از حد این شاخص در حدود \lr{$-11.8\,\mathrm{px}$} در \lr{S1} و \lr{$-13.1\,\mathrm{px}$} در \lr{S5} یک نکته عیب‌یابی بسیار ارزشمند را آشکار کرد: کفش‌های کاملاً تیره در دور اول با آسفالت تاریک ترکیب شده بودند و شبکه عصبی حدود ۱۰ تا ۱۳ پیکسل از پایین پاها را از کادر حذف می‌کرد (که مستقیم باعث کوچک‌ترشدن ارتفاع کادر و بیش‌برآورد فاصله می‌شد). همین تحلیل منجر به روشن‌ترکردن مات کفش‌ها در دور دوم (\lr{v02}) شد.

در نمودار سمت راست شکل~\ref{fig:leakage_aeb}، عملکرد بسته ترمز اضطراری \lr{AEB} نشان می‌دهد که در تمامی سناریوهای فعال روز و شب (\lr{S1}، \lr{S2}، \lr{S4} و \lr{S5}) خودرو با حاشیه ایمنی بسیار عالی بین \textbf{۵/۷ تا ۹/۴ متر} پیش از رسیدن به عابر پیاده متوقف شده است. تنها دو استثنای معنادار وجود دارد: در \lr{S3} (انسداد ناگهانی پشت خودروی پارک‌شده) فاصله توقف به نزدیکی خط بحرانی ۲ متر رسیده که طبیعی است زیرا زمان دیده‌شدن عابر محدود است؛ و در \lr{S6} (پاهای ثابت) تأخیر شدید در تشخیص موجب افت حاشیه ایمنی یا شکست کامل ترمزگیری شده است.

\section{اثر رزولوشن ورودی \lr{(640 vs 1280)} و بنچمارک مدل‌های \lr{YOLOv8 n/s/m/l}}
در مرحله اثبات مفهوم اولیه (\lr{PoC}) که شبکه \lr{YOLO} در رزولوشن پیش‌فرض \lr{imgsz=640} اجرا شده بود، تشخیص عابر پیاده تا فاصله ۱۷/۳ متر به تأخیر می‌افتاد. شکل~\ref{fig:res_640_1280} مقایسه تجربی مستقیم اجرای \lr{640} در برابر \lr{1280} را روی سناریوی \lr{S1} نشان می‌دهد.

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig15_resolution_640_vs_1280.png}
\caption{مقایسه تجربی رزولوشن ورودی شبکه عصبی \lr{imgsz=640} (اثبات مفهوم اولیه) در برابر \lr{imgsz=1280} (دور اول \lr{mechB}): نرخ تشخیص و برد شروع تشخیص (چپ)، خطای عمق بر حسب فاصله (وسط) و اطمینان بر حسب فاصله (راست).}
\label{fig:res_640_1280}
\end{figure}

همان‌طور که در پنل سمت چپ شکل~\ref{fig:res_640_1280} دیده می‌شود، دو برابر کردن رزولوشن ورودی از \lr{640} به \lr{1280} برد شروع تشخیص را ۵ متر افزایش داده (از \lr{17.33 m} به \lr{22.33 m}) و نرخ تشخیص کل ویدیو را از ۵۷/۷۸ درصد به ۷۳/۳۳ درصد رسانده است. این ۵ متر برد اضافی در سرعت ۳۶ کیلومتر بر ساعت معادل \textbf{۰/۵ ثانیه زمان واکنش بیشتر} برای ترمز \lr{AEB} است که در سناریوهای پرسرعت مرز میان توقف ایمن و تصادف محسوب می‌شود.

پنل میانی شکل~\ref{fig:res_640_1280} به‌خوبی پدیده ظاهراً متناقض افزایش \lr{MAE} کل از \lr{0.417 m} (در \lr{640}) به \lr{1.104 m} (در \lr{1280}) را توضیح می‌دهد: در بازه فواصل نزدیک زیر ۱۷ متر، خطای هر دو پیکربندی بسیار کم و هم‌تراز است؛ اما در رزولوشن \lr{1280} فریم‌های دوردست (بین ۱۷/۳ تا ۲۲/۳ متر) نیز وارد آمار شده‌اند که به‌دلیل قانون مجذور فاصله ($\Delta d \propto d^2$) دارای خطای عمق بالاتری هستند و میانگین کل را بالا می‌برند.

برای تکمیل تحلیل سیستم ادراک از منظر پیاده‌سازی بلادرنگ روی سخت‌افزار خودرو (\lr{Real-Time ADAS $\ge 30$ FPS})، هر چهار مقیاس خانواده \lr{YOLOv8-pose} شامل \lr{n}، \lr{s}، \lr{m} و \lr{l} در هر دو رزولوشن \lr{640} و \lr{1280} روی ویدیوی \lr{S1\_mechB} و پردازنده گرافیکی \lr{T4 GPU} بنچمارک شدند (جدول~\ref{tab:yolo_bench} و شکل~\ref{fig:yolo_benchmark}).

\begin{table}[H]
\centering
\small
\caption{نتایج بنچمارک سرعت استنتاج \lr{(FPS)}، نرخ تشخیص، اطمینان و خطای عمق چهار مقیاس \lr{YOLOv8-pose} در دو رزولوشن روی \lr{T4 GPU}}
\label{tab:yolo_bench}
\begin{latin}
\begin{tabular}{lccccc}
\toprule
Model & \texttt{imgsz} & Speed [FPS] & Det Rate [\%] & Mean Conf & Depth MAE [m] \\
\midrule
""" + b19_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig19_yolo_models_benchmark.png}
\caption{بنچمارک چهار مقیاس \lr{YOLOv8-pose (n, s, m, l)} در دو رزولوشن \lr{640} و \lr{1280} روی \lr{T4 GPU}: جبهه پارتو سرعت در برابر نرخ تشخیص (چپ)، مقایسه میانگین اطمینان (وسط) و خطای عمق \lr{MAE} (راست).}
\label{fig:yolo_benchmark}
\end{figure}

جبهه پارتوی سرعت در برابر دقت در شکل~\ref{fig:yolo_benchmark} (پنل چپ) یک دستورالعمل عملیاتی بسیار روشن برای تیم‌های توسعه \lr{ADAS} ارائه می‌دهد. در تمام چهار مقیاس مدل، انتقال از \lr{640} به \lr{1280} نرخ تشخیص را به‌طور سیستماتیک ۲۰ تا ۳۰ درصد جهش می‌دهد؛ به‌طوری‌که مدل سبک \lr{yolov8n-pose@1280} با سرعت عالی \lr{53.0 FPS} نرخ تشخیص شگفت‌انگیز \textbf{۹۰/۰ درصد} را ثبت کرده و \lr{yolov8s-pose@1280} با \lr{43.8 FPS} و اطمینان بالای \lr{0.744} بهترین توازن بلادرنگ (بالاتر از نرخ دوربین \lr{30 FPS}) را فراهم می‌کند.

در مقابل، مدل‌های سنگین‌تر \lr{yolov8m-pose@1280} (با بیشترین میانگین اطمینان \lr{0.781} اما سرعت \lr{19.6 FPS}) و \lr{yolov8l-pose@1280} (با سرعت \lr{11.2 FPS}) برای ارزیابی دقیق آزمایشگاهی و برچسب‌گذاری آفلاین ایده‌آل هستند اما بدون شتاب‌دهی \lr{TensorRT FP16/INT8} برای کنترل بلادرنگ \lr{30 Hz} داخل خودرو کندتر از حد نیازند.

\section{اعتبارسنجی نسخه رسمی دور دوم \lr{(v02 --- BS ISO 19206-2:2018)} و آزمون \lr{mechA\_hip}}
پس از اعمال تمامی اصلاحات رسمی استاندارد در دور دوم (انحنای ۵ درجه تنه، پیراهن آستین‌بلند مشکی، کلاهک مو، کفش خاکستری مات و افزودن معماری چهارم \lr{mechA\_hip})، هشت آزمایش جدید برای هر چهار مکانیزم در سناریوهای شاخص روز (\lr{S1}) و شب (\lr{S5}) اجرا شد (جدول~\ref{tab:cv_v02_8} و شکل~\ref{fig:v01_vs_v02}).

\begin{table}[H]
\centering
\scriptsize
\caption{نتایج ۸ آزمایش اعتبارسنجی نسخه رسمی دور دوم \lr{(v02 --- BS ISO 19206-2:2018)} در روز \lr{(S1)} و شب \lr{(S5)} برای هر چهار مکانیزم}
\label{tab:cv_v02_8}
\begin{latin}
\begin{tabular}{llccccccc}
\toprule
Scen & Mech & Det [\%] & Conf & MAE [m] & Knee [$^\circ$] & $t_{\mathrm{AEB}}$ [s] & Clr [m] & Leak [px] \\
\midrule
""" + v2_tex + r"""
\bottomrule
\end{tabular}
\end{latin}
\end{table}

\begin{figure}[H]
\centering
\includegraphics[width=0.98\textwidth]{figures/fig21_v01_vs_v02_cv_improvement.png}
\caption{مقایسه نسخه \lr{v01} با نسخه رسمی \lr{v02}: کاهش ۵۸ تا ۷۰ درصدی خطای فاصله در شب و ۲۲ تا ۳۷ درصدی در روز (چپ)، مقایسه طیف مفصل‌بندی از پاهای ثابت \lr{S6} تا فقط ران \lr{mechA\_hip} و مفصل‌بندی کامل (وسط) و حاشیه‌های ایمن توقف \lr{AEB} در تمامی ۴ مکانیزم (راست).}
\label{fig:v01_vs_v02}
\end{figure}

پنل سمت چپ شکل~\ref{fig:v01_vs_v02} موفقیت چشمگیر اصلاحات پیوست \lr{A} و \lr{B} در حلقه بسته طراحی را اثبات می‌کند: با اضافه‌شدن خمیدگی ۵ درجه تنه، آستین بلند، کلاهک مو و اصلاح کنتراست کفش، خطای تخمین فاصله در شب (\lr{S5}) در \lr{mechA} از \lr{2.11 m} به \lr{0.78 m} (کاهش ۶۳ درصد)، در \lr{mechB} از \lr{2.13 m} به \lr{0.90 m} (کاهش ۵۸ درصد) و در \lr{mechC} از \lr{2.17 m} به \lr{0.66 m} (کاهش ۷۰ درصد) سقوط کرده است. در روز (\lr{S1}) نیز خطای \lr{mechA} به \lr{0.73 m} (کاهش ۳۷ درصد) و بریدگی پایین کادر از \lr{$-11.9\,\mathrm{px}$} به تنها \lr{$-4.7$} تا \lr{$-5.2\,\mathrm{px}$} کاهش یافت.

پنل میانی و سمت راست شکل~\ref{fig:v01_vs_v02} به حساس‌ترین سؤال فنی پروژه پاسخ می‌دهند: عملکرد مکانیزم فوق‌ساده \lr{mechA\_hip} (فقط مفصل ران، مطابق بند \lr{D.1}) در برابر مکانیزم‌های کامل ران+زانو چگونه است؟ در حالی که پاهای ثابت (\lr{S6}) تنها ۱۶/۳ درصد تشخیص دارند، مفصل‌دارکردن فقط ران در \lr{mechA\_hip} نرخ تشخیص را در روز به \textbf{۶۷/۸ درصد} (\lr{Conf=0.729}) و در شب به \textbf{۵۳/۳ درصد} (\lr{Conf=0.645}, بهترین خطای عمق شب \lr{MAE=0.62 m}) می‌رساند و در هر دو شرایط روز و شب ترمز \lr{AEB} را با حاشیه ایمنی عالی \textbf{۸/۳۳ متر و ۸/۰۰ متر} فعال می‌کند. افت نرخ تشخیص \lr{mechA\_hip} نسبت به \lr{mechA/mechB} در روز تنها ۳/۳ درصد است، در حالی که تعداد قطعات و زمان مونتاژ را به نصف کاهش داده است.

در پایان این فصل، شکل~\ref{fig:iter2_montage} تأیید بصری رندرهای نسخه نهایی \lr{v02} را در سناریوهای روز و شب همراه با نمای سه‌جهته \lr{CAD} پوسته توخالی برای معماری \lr{mechA\_hip} در یک قاب واحد گردآوری کرده است.

\begin{figure}[H]
\centering
\includegraphics[width=0.95\textwidth]{figures/fig22_iter2_cad_and_render_montage.png}
\caption{تأیید نهایی نسخه رسمی \lr{BS ISO 19206-2:2018 (v02)} برای \lr{mechA\_hip}: رندر روز \lr{S1} با انحنای ۵ درجه، آستین بلند و موی مشکی (بالا-چپ)، رندر شب \lr{S5} با نور چراغ جلو و \lr{MAE=0.62 m} (بالا-راست) و نمای سه‌جهته \lr{CAD} توخالی با جرم آدمک ۶/۳۶ کیلوگرم (پایین).}
\label{fig:iter2_montage}
\end{figure}

تصاویر بالایی شکل~\ref{fig:iter2_montage} نشان می‌دهند که انطباق کامل با الزامات بصری پیوست \lr{B.2.1} --- به‌ویژه تفکیک صحیح آستین‌های مشکی بلند از دست‌های پوست‌رنگ، افزودن کلاهک مو و ایجاد کنتراست ملایم کفش‌های خاکستری مات --- موجب شده است حتی در روشنایی کم چراغ جلوی شب (\lr{S5}) لبه پایینی پاها و مرز سر به‌وضوح برای شبکه عصبی تفکیک شوند. در بخش پایینی شکل نیز تطابق کامل میان مدل هندسی \lr{CAD} با جرم سخت تنها \lr{0.43 kg} بالای ارتفاع سپر و خروجی رندر فیزیکی در بلندر نشان می‌دهد که هیچ‌گونه ناپیوستگی میان مرحله طراحی مکانیکی و مرحله اعتبارسنجی ادراکی وجود ندارد.
"""
    atomic_write(CHAP / "ch05_cv_validation.tex", ch05)
    print("Wrote complete Chapter 5 -> docs/fa_chapters/ch05_cv_validation.tex")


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
    print(f"SUCCESS: Phase 4 compiled -> {DOCS / 'report_fa.pdf'}")


if __name__ == "__main__":
    build_ch05()
    fix_bidi(CHAP / "ch04_optimization_dynamics.tex")
    fix_bidi(CHAP / "ch05_cv_validation.tex")
    compile_xelatex()
