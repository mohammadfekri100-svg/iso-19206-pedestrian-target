#!/usr/bin/env python3
"""Atomically inject or update the Multi-Objective Optimization section in docs/report.tex."""

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "report.tex"
BACKUP = ROOT / "docs" / "report.tex.bak"

BEGIN_MARK = "% --- BEGIN OPTIMIZATION SECTION ---"
END_MARK = "% --- END OPTIMIZATION SECTION ---"

SECTION_TEX = r"""% --- BEGIN OPTIMIZATION SECTION ---
\section{مدلسازی ریاضی و بهینه‌سازی چندهدفه طراحی}

به‌منظور دستیابی به یک طرح مهندسی پیش از مرحله ساخت فیزیکی، طراحی آدمک عابر پیاده به‌صورت یک مسئله \textbf{بهینه‌سازی چندهدفه (\lr{Multi-Objective Optimization})} صورت‌بندی می‌شود. در این مسئله سه هدف کلیدی وجود دارد که به‌طور ذاتی با یکدیگر در تعارض (\lr{Trade-off}) هستند: کمینه‌سازی آسیب به خودرو در لحظه برخورد، ساده‌سازی حداکثری مونتاژ و تعمیرپذیری، و کمینه‌سازی هزینه کل چرخه آزمون.

\subsection{بردار متغیرهای طراحی ($\mathbf{x}$)}
پارامترهای قابل انتخاب در مرحله طراحی شامل سه دسته زیر است:
\begin{itemize}
    \item \textbf{سازه و پوسته ضربه‌گیر:} چگالی فوم بدنه ($\rho_f$)، ضخامت لایه فوم ($t_f$)، و جنس و قطر اسکلت داخلی ($d_s, E_s$).
    \item \textbf{مکانیزم و محرک:} نوع مکانیزم انتقال حرکت ($M \in \{\text{چهارمیله‌ای}, \text{تسمه‌ای/کابلی}, \text{سروو در مفصل}\}$) و ارتفاع نصب موتور و باتری ($z_m$).
    \item \textbf{ماژولاریته و اتصالات:} تعداد کل قطعات ($N_p$)، تعداد قطعات متمایز ($N_u$) و نوع اتصال مفاصل ($J_{\text{type}}$ مانند مغناطیسی، چسب ولکرو یا پیچ‌ومهره).
\end{itemize}

\subsection{فرمول‌بندی توابع هدف}

\subsubsection{۱. کمینه‌سازی آسیب به خودرو در برخورد ($J_1$)}
در برخورد خودرو با سرعت $v_{\text{imp}}$ با آدمک، دو عامل اصلی ایجاد آسیب به کاپوت و شیشه جلو عبارت‌اند از \textbf{بیشینه نیروی ضربه ($F_{\text{peak}}$)} و \textbf{انرژی جنبشی قطعات صلب در ارتفاع بالا}. با مدلسازی برخورد به‌صورت سیستم جرم-فنر معادل ($m_{\text{eff}}, k_{\text{eff}}$) داریم:
\begin{equation}
    F_{\text{peak}}(\mathbf{x}) \approx v_{\text{imp}} \sqrt{k_{\text{eff}}(\mathbf{x}) \cdot m_{\text{eff}}(\mathbf{x})}
\end{equation}
برای جلوگیری از ته‌زدن فوم (\lr{Bottoming-out}) و برخورد مستقیم خودرو با اسکلت داخلی، ظرفیت جذب انرژی فوم باید از انرژی جنبشی برخورد بیشتر باشد:
\begin{equation}
    E_{\text{absorb}} = \sigma_{\text{plateau}}(\rho_f) \cdot A_c \cdot (\varepsilon_d \cdot t_f)
\end{equation}
که در آن $\sigma_{\text{plateau}}$ تنش فلات لهیدگی فوم، $A_c$ سطح تماس و $\varepsilon_d \approx 0.7$ کرنش فشردگی مجاز است. با اعمال جریمه برای قطعات سخت با جرم $m_{h,i}$ که در ارتفاع $z_i$ بالاتر از سپر ($z_{\text{bumper}} \approx 0.55\,\text{m}$) قرار می‌گیرند، تابع هدف اول به شکل زیر تعریف می‌شود:
\begin{equation}
    J_1(\mathbf{x}) = \alpha_1 \frac{F_{\text{peak}}(\mathbf{x})}{F_{\text{ref}}} + \alpha_2 \frac{\sum_{i} m_{h,i} \cdot \max(0, z_i - z_{\text{bumper}}) \cdot v_{\text{imp}}^2}{E_{\text{ref}}}
\end{equation}
نتیجه مستقیم این مدل، انتقال موتور، درایور و باتری به روی سیستم حرکت‌دهنده پایینی (\lr{Target Carrier}) با $z_i \approx 0$ است که جمله دوم $J_1$ را تقریباً به صفر می‌رساند.

\subsubsection{۲. ساده‌ترین مونتاژ و تعمیرپذیری ($J_2$)}
به‌منظور کمی‌سازی سادگی مونتاژ و سرهم‌بندی مجدد پس از برخورد (مطابق بند ۵.۴ استاندارد)، از شاخص زمان کل مونتاژ در روش استاندارد \textbf{طراحی برای مونتاژ (\lr{DFA — Boothroyd-Dewhurst})} استفاده می‌شود:
\begin{equation}
    J_2(\mathbf{x}) = T_{\text{assy}}(\mathbf{x}) = \sum_{i=1}^{N_p} \left( t_{\text{handle}, i} + t_{\text{insert}, i} \right) + \gamma_1 N_{\text{tools}}(\mathbf{x}) + \gamma_2 N_{\text{unique}}(\mathbf{x})
\end{equation}
در این رابطه، $t_{\text{handle}, i}$ زمان برداشتن و جهت‌دهی قطعه، $t_{\text{insert}, i}$ زمان جااندازی، $N_{\text{tools}}$ تعداد ابزارهای مورد نیاز (هدف طراحی بدون ابزار یا \lr{Tool-less} با اتصالات مغناطیسی/ولکرو) و $N_{\text{unique}}$ تعداد قطعات غیرمشابه است.

\subsubsection{۳. کمینه‌سازی هزینه کل چرخه آزمون ($J_3$)}
با توجه به ماهیت تکرارشونده آزمون‌های برخورد، تابع هزینه شامل جمع هزینه ساخت اولیه ($C_{\text{init}}$) و هزینه مورد انتظار تعمیرات طی $N_{\text{hits}}$ بار برخورد است:
\begin{equation}
    J_3(\mathbf{x}) = C_{\text{mat}}(\mathbf{x}) + C_{\text{act}}(\mathbf{x}) + C_{\text{mfg}}(\mathbf{x}) + N_{\text{hits}} \cdot \sum_{k} p_{\text{fail}, k}(\mathbf{x}) \cdot C_{\text{part}, k}
\end{equation}
که در آن $C_{\text{mat}}$، $C_{\text{act}}$ و $C_{\text{mfg}}$ به‌ترتیب هزینه‌های مواد اولیه، محرک‌ها و ساخت، و $p_{\text{fail}, k}$ احتمال شکست قطعه $k$ در هر برخورد است. استفاده از اتصالات جداشونده (\lr{Breakaway Joints}) موجب نزدیک شدن $p_{\text{fail}, k}$ به صفر می‌شود.

\subsection{قیود اجباری مسئله}
هر راه‌حل مجاز باید به‌طور هم‌زمان قیود استاندارد \lr{ISO 19206-2} و شرایط دینامیکی و ادراکی زیر را ارضا کند:
\begin{enumerate}
    \item \textbf{قید ابعادی (بند ۵):} قد کل آدمک در بازه $1.75\,\text{m} \le H(\mathbf{x}) \le 1.85\,\text{m}$ قرار گیرد.
    \item \textbf{قید سینماتیک (پیوست \lr{D}):} خطای جذر میانگین مربعات زوایای مفصل ران و زانو نسبت به منحنی مرجع استاندارد کمتر از آستانه مجاز باشد ($\text{RMSE}_\theta(\mathbf{x}) \le 5^\circ$).
    \item \textbf{قید پایداری و گشتاور:} خمش نوک آدمک در حین شتاب‌گیری کَریِر کمتر از حد مجاز ($\delta_{\text{tip}} \le \delta_{\max}$) و گشتاور محرک دارای ضریب اطمینان کافی ($T_{\text{motor}} \ge 1.5\,T_{\text{req}}$) باشد.
    \item \textbf{قید بینایی ماشین:} میانگین نمره اطمینان تشخیص عابر در پایپ‌لاین \lr{YOLOv8-Pose} کمتر از آستانه قابل قبول نباشد ($\overline{\text{Conf}}_{\text{YOLO}} \ge 0.70$).
\end{enumerate}

\subsection{استراتژی دومرحله‌ای حل و انتخاب طرح نهایی}
برای حل مسئله بهینه‌سازی فوق، یک رویکرد دومرحله‌ای مطابق جدول~\ref{tab:opt_strategy} تعریف شده است تا ابتدا بهترین معماری مکانیکی انتخاب و سپس ابعاد و جنس قطعات بهینه شوند.

\begin{table}[h!]
\centering
\caption{رویکرد دومرحله‌ای بهینه‌سازی طراحی آدمک عابر پیاده}
\label{tab:opt_strategy}
\renewcommand{\arraystretch}{1.4}
\begin{tabular}{|p{3.0cm}|p{3.8cm}|p{3.5cm}|p{4.2cm}|}
\hline
\textbf{مرحله} & \textbf{نوع متغیرهای طراحی} & \textbf{روش ریاضی حل} & \textbf{خروجی مهندسی} \\ \hline
\textbf{۱. انتخاب کانسپت} & گسسته (مقایسه مکانیزم چهارمیله‌ای، تسمه‌ای با موتور پایینی، سروو در مفصل) & ماتریس تصمیم‌گیری چندمعیاره (\lr{TOPSIS / AHP}) بر مبنای $J_1, J_2, J_3$ & امتیازدهی کمی و اثبات انتخاب معماری مکانیکی برتر. \\ \hline
\textbf{۲. بهینه‌سازی پارامتریک} & پیوسته و گسسته (ضخامت و چگالی فوم، قطر اسکلت، طول لینک‌ها و توان موتور) & الگوریتم ژنتیک چندهدفه (\lr{NSGA-II}) در پایتون یا متلب & استخراج جبهه پارتو (\lr{Pareto Front}) و انتخاب نقطه زانو (\lr{Knee Point}) به‌عنوان طرح نهایی. \\ \hline
\end{tabular}
\end{table}
% --- END OPTIMIZATION SECTION ---
"""


def main():
    if not REPORT.exists():
        sys.exit(f"Error: {REPORT} not found.")

    shutil.copy2(REPORT, BACKUP)
    text = REPORT.read_text(encoding="utf-8")

    if BEGIN_MARK in text and END_MARK in text:
        pre = text.split(BEGIN_MARK)[0]
        post = text.split(END_MARK)[1]
        new_text = pre + SECTION_TEX.strip() + post
        action = "Updated existing Optimization section"
    elif r"\end{document}" in text:
        idx = text.rfind(r"\end{document}")
        new_text = text[:idx].rstrip() + "\n\n" + SECTION_TEX.strip() + "\n\n" + text[idx:]
        action = "Inserted Optimization section before \\end{document}"
    else:
        new_text = text.rstrip() + "\n\n" + SECTION_TEX.strip() + "\n"
        action = "Appended Optimization section to end of file"

    tmp = REPORT.with_name(".tmp_report.tex")
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, REPORT)
    print(f"[100%] {action} in {REPORT} (backup saved to {BACKUP.name})")


if __name__ == "__main__":
    main()
