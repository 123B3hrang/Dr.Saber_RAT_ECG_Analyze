# Scientific Dossier: Mathematical & Algorithmic Foundations of Rodent ECG Arrhythmia Detection
**Author:** Heinrich (Ag18 - Lead Data Scientist & Algorithmic Auditor)
**Co-Author:** Jesse (Ag04 - Principal Backend Architect)
**System:** Dr. Saber Rat ECG Analysis Suite (v6.0.2)
**Standard Conformance:** Lambeth Conventions II (Curtis & Walker Standards), ICH S7B Safety Pharmacology, Clifford SQI Framework

---

## 1. Executive Summary & Physiological Primer
The rodent (specifically *Rattus norvegicus*, Wistar and Sprague-Dawley strains) exhibits an ultra-rapid basal heart rate ($300 - 500\text{ BPM}$) with an intrinsic cardiac cycle duration of merely $120 - 200\text{ ms}$, compared to $800 - 1000\text{ ms}$ in humans. Consequently, conventional human clinical ECG criteria (e.g. human Pan-Tompkins $f_c \in [5, 15]\text{ Hz}$, $PR > 200\text{ ms}$, $QRS > 120\text{ ms}$) fail catastrophically when applied to rodents.

The Dr. Saber Rat ECG Analysis Suite implements a physiologically calibrated electrophysiological engine capable of evaluating **25 distinct rat cardiac pathologies**, calculating real-time arrhythmic burden (%), classifying severity under **Lambeth Conventions II**, and filtering animal motion twitches via a **Clifford Statistical Noise Gate ($K \ge 3$)**.

---

## 2. Signal Preprocessing & Dynamic Prominence R-Peak Detection
### 2.1 Dual Digital Filtering
The raw microvolt potential $x[n]$ acquired at $f_s$ (default $1000\text{ Hz}$) undergoes zero-phase bidirectional filtering (`filtfilt`):
1. **Butterworth 3rd-Order Bandpass Filter:**
   $$H_{BP}(z) = \frac{B(z)}{A(z)}, \quad f_{low} = 0.5\text{ Hz}, \quad f_{high} = 40.0\text{ Hz}$$
   Eliminates baseline wander (respiratory thoracic heave $< 0.5\text{ Hz}$) and high-frequency electromyographic (EMG) muscle noise ($> 40\text{ Hz}$).
2. **IIR Notch Filter (50.0 Hz / 60.0 Hz Mains Electrical Interference):**
   $$Q = 30.0, \quad \omega_0 = \frac{2\pi \cdot 50.0}{f_s}$$
   Eliminates mains electrical hum without degrading rat QRS morphological power.

### 2.2 Quantile-85 Dynamic Prominence R-Peak Rescue (Heinrich Audit 2026)
Standard peak-picking using static thresholding fails in conscious or lightly anesthetized rats due to sudden movement twitches that generate giant isolated spikes. 
The algorithm operates as follows:
1. Calculates topological prominence $\mathcal{P}_i$ for all local maxima in the filtered signal.
2. Computes the 85th percentile of prominences:
   $$\mathcal{P}_{85} = \text{Quantile}(\{\mathcal{P}_i\}, 0.85)$$
3. Establishes the dynamic adaptive threshold:
   $$\Theta_{prominence} = \max\left(0.15 \cdot \max(x_{filt}), \ 0.35 \cdot \mathcal{P}_{85}\right)$$
4. Enforces a refractory blanking window:
   $$\Delta t_{refractory} = 0.080\text{ s} \ (80\text{ ms})$$
   corresponding to a physiological ceiling of $750\text{ BPM}$, preventing double-counting of tall rat T-waves.

---

## 3. Mathematical Detection Matrix for the 25 Rat Pathologies
Directly mapped to `modules/arrhythmia_detection.py` and `modules/ecg_analysis.py`:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        25 RAT ARRHYTHMIA DETECTION ARCHITECTURE                        │
├────────────────────┬────────────────────┬────────────────────┬────────────────────────┤
│ 1. Sinus Rhythms   │ 2. Atrial Ectopy   │ 3. AV Conduction   │ 4. Ventricular / Fatal │
├────────────────────┼────────────────────┼────────────────────┼────────────────────────┤
│ • Sinus Brady      │ • PAC              │ • 1° AV Block      │ • PVC (Burden %)       │
│ • Sinus Tachy      │ • Atrial Tachy     │ • 2° AVB Mobitz I  │ • Ventricular Bigeminy │
│ • Respiratory SA   │ • Atrial Flutter   │ • 2° AVB Mobitz II │ • Ventricular Trigeminy│
│ • Sinus Arrest     │ • Atrial Fibrill.  │ • 3° Complete AVB  │ • Sustained / NS-VT    │
│                    │                    │ • Junctional Esc.  │ • Torsades de Pointes  │
│                    │                    │ • Junctional Tachy │ • Ventricular Fibrill. │
│                    │                    │                    │ • ST Elevation / Depr. │
│                    │                    │                    │ • Prolonged QT/QTc     │
│                    │                    │                    │ • PEA & Asystole       │
└────────────────────┴────────────────────┴────────────────────┴────────────────────────┘
```

### Group I: Sinus Node Dynamics
1. **Sinus Bradycardia:**
   $$\text{Predicate: } HR < 250\text{ BPM}$$
   *Physiology:* SA node suppression due to deep hypothermia, isoflurane overdose, or high vagal tone.
2. **Sinus Tachycardia:**
   $$\text{Predicate: } HR > 500\text{ BPM}$$
   *Physiology:* Excessive adrenergic drive, acute stress, or cardiotoxic chronotropic compounds.
3. **Respiratory Sinus Arrhythmia (RSA):**
   $$\text{Predicate: } 10\% \le CV_{RR} \le 25\%, \quad \text{where } CV_{RR} = \frac{\sigma_{RR}}{\mu_{RR}} \times 100$$
   *Physiology:* Natural vagal-mediated coupling with the rodent's $70-115\text{ BrPM}$ respiratory cycle.
4. **Sinus Arrest:**
   $$\text{Predicate: } \exists \ RR_i > 800\text{ ms} \quad (\equiv HR < 75\text{ BPM}) \quad \text{with } K \ge 3 \text{ Gate}$$
   *Physiology:* Complete sinoatrial pause. Isolated events ($< 3$) are flagged as *Suspected / Transient* to filter transient motion twitches.

---

### Group II: Atrial Ectopy & Dysrhythmias
5. **Premature Atrial Contraction (PAC):**
   $$\text{Predicate: } RR_i < 0.80 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.05 \cdot \mu_{RR} \quad (K \ge 3)$$
   *Physiology:* Ectopic atrial focus with non-compensatory or partial pause.
6. **Atrial Tachycardia (AT):**
   $$\text{Predicate: } 500 < HR < 700\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm } (CV_{RR} < 10\%)$$
   *Physiology:* Rapid regular firing from an ectopic atrial pacemaker.
7. **Atrial Fibrillation (AFib):**
   $$\text{Predicate: } CV_{RR} > 25\% \quad \text{AND} \quad \text{Irregular Rhythm} \quad \text{AND} \quad \text{Absence of discrete P-waves}$$
   *Physiology:* Irregularly irregular ventricular response driven by chaotic micro-reentry in enlarged or fibrotic rat atria.
8. **Atrial Flutter:**
   $$\text{Predicate: } 700 \le HR \le 900\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm}$$
   *Physiology:* Organized macro-reentrant loop producing high-frequency flutter waves.

---

### Group III: Atrioventricular (AV) Nodal & Junctional Blocks
9. **Junctional Escape Rhythm:**
   $$\text{Predicate: } 100 \le HR \le 200\text{ BPM} \quad \text{AND} \quad \text{Regular Rhythm}$$
   *Physiology:* AV nodal intrinsic backup pacemaking following sinoatrial arrest.
10. **Junctional Tachycardia:**
    $$\text{Predicate: } 250 \le HR \le 400\text{ BPM} \quad \text{with absent / inverted P-waves}$$
11. **First-Degree AV Block:**
    $$\text{Predicate: } PR\text{-interval} > 55.0\text{ ms} \quad (\text{Normal rat } PR \in [35, 50]\text{ ms})$$
12. **Second-Degree AV Block (Mobitz I / Wenckebach):**
    $$\text{Predicate: } RR_i < RR_{i+1} < RR_{i+2} \dots \text{ followed by } RR_{pause} > 1.6 \cdot \mu_{RR} \quad (K \ge 3)$$
    *Physiology:* Progressive decrement of nodal conduction velocity culminating in a dropped ventricular beat.
13. **Second-Degree AV Block (Mobitz II):**
    $$\text{Predicate: } |RR_{pause} - 2.0 \cdot \mu_{RR}| \le 0.20 \cdot \mu_{RR} \quad \text{without preceding progressive lengthening} \quad (K \ge 3)$$
    *Physiology:* Sudden infra-Hisian conduction block, critical precursor to complete dissociation.
14. **Third-Degree AV Block (Complete Heart Block):**
    $$\text{Predicate: } 50 \le HR \le 120\text{ BPM} \quad \text{with independent P-wave and QRS frequencies (AV dissociation)}$$

---

### Group IV: Ventricular Arrhythmias & Safety Pharmacology Endpoints
15. **Premature Ventricular Complex (PVC):**
    $$\text{Predicate: } RR_i < 0.75 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.20 \cdot \mu_{RR} \quad \text{AND} \quad QRS_{width} > 25\text{ ms} \quad (K \ge 3)$$
    *Burden Metric:*
    $$\text{Burden}_{\text{PVC}} = \frac{N_{\text{PVC}}}{N_{\text{total beats}}} \times 100\%$$
16. **Ventricular Bigeminy:**
    $$\text{Predicate: Alternating } [RR_{short}, RR_{long}] \text{ sequence for } \ge 3 \text{ cycles, exceeding } 15\% \text{ of record}$$
17. **Ventricular Trigeminy:**
    $$\text{Predicate: Recurring } [RR_{norm}, RR_{norm}, RR_{short}] \text{ sequence for } \ge 3 \text{ cycles, exceeding } 10\% \text{ of record}$$
18. **Ventricular Tachycardia (VT):**
    $$\text{Predicate: } HR > 700\text{ BPM} \quad \text{with wide, slurred QRS complexes}$$
    - **Non-Sustained VT (NSVT):** Duration $< 15.0\text{ s}$ (Lambeth Score 3)
    - **Sustained VT:** Duration $\ge 15.0\text{ s}$ (Lambeth Score 4)
19. **Torsades de Pointes (TdP):**
    $$\text{Predicate: Polymorphic VT with sinusoidal twisting of peak amplitudes around baseline } \pm QTc > 100\text{ ms}$$
20. **Ventricular Fibrillation (VF):**
    $$\text{Predicate: } HR > 800\text{ BPM} \quad \text{AND} \quad CV_{RR} > 50\% \quad \text{AND} \quad \text{Loss of discrete QRS complexes}$$
    - Classified as *Lambeth Score 5* (Reversible) or *Score 6* (Irreversible / Fatal).

---

### Group V: Ischemia, Repolarization & Resuscitation Criticals
21. **ST Segment Elevation:**
    $$\text{Predicate: } V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) > +0.100\text{ mV}$$
    *Physiology:* Acute transmural myocardial infarction / coronary ligation.
22. **ST Segment Depression:**
    $$\text{Predicate: } V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) < -0.100\text{ mV}$$
    *Physiology:* Subendocardial ischemia or digitalis cardiotoxicity.
23. **Prolonged QT Interval (Kmecova-Klimas Rodent Formula):**
    In rodents, Bazett's formula overcorrects due to elevated heart rates. We implement the peer-reviewed **Kmecova & Klimas (2010)** formula:
    $$QT_c = \frac{QT}{\sqrt{RR / 100\text{ ms}}}$$
    $$\text{Prolongation Predicate: } QT_c > 90.0\text{ ms} \quad (\text{Normal: } 60 - 85\text{ ms})$$
24. **Pulseless Electrical Activity (PEA):**
    $$\text{Predicate: QRS peaks detected but mean amplitude } < 10.0\ \mu\text{V}$$
25. **Asystole:**
    $$\text{Predicate: } HR < 30\text{ BPM} \quad \text{OR continuous isoelectric flatline } \Delta t_{pause} > 2.0\text{ s}$$
    Assigned **Lambeth Score 6** (Terminal Cardiac Arrest).

---

## 4. Lambeth Conventions II Scoring Engine (Curtis & Walker)
The universal gold standard in rodent cardiovascular pharmacology (Curtis et al., *Br J Pharmacol*, 2013) is computed algorithmically:

$$\text{Lambeth Score} = \begin{cases} 
6 & \text{if Asystole or Irreversible VF} \\
5 & \text{if Ventricular Fibrillation (VF)} \\
4 & \text{if Sustained VT } (\ge 15\text{ s}) \\
3 & \text{if Non-sustained VT } (< 15\text{ s}) \\
2 & \text{if Total VPBs } \ge 50 \text{ or Bigeminy / Trigeminy} \\
1 & \text{if Total VPBs } \in [10, 49] \\
0 & \text{if Normal Sinus Rhythm or Isolated VPBs } < 10
\end{cases}$$

Where $\text{Total VPBs} = N_{\text{PVC}} + 2 \cdot N_{\text{Bigeminy}} + N_{\text{Trigeminy}}$.

---

## 5. Noise Gating & Anti-Artifact Architecture
To eliminate false positives from rodent behavioral twitches, grooming, or electrical interference:
1. **$K \ge 3$ Cluster Rule:** No episodic pathology (Sinus Arrest, PAC, PVC, AV Blocks) is promoted to `DETECTED` unless at least 3 discrete episodes are confirmed. Spurious single events are isolated as `SUSPECTED / TRANSIENT`.
2. **Clifford SQI Gating:**
   - **Kurtosis SQI ($kSQI$):**
     $$kSQI = \frac{\frac{1}{N}\sum_{i=1}^N (x_i - \bar{x})^4}{\sigma^4}$$
     Normal rodent QRS spikes exhibit $kSQI > 5.0$. If $kSQI < 3.0$, the signal is contaminated by broad baseline hum or motion noise and flagged as *High Artifact*.
   - **Skewness SQI ($sSQI$):** Measures asymmetric clipping or amplifier saturation.
   - **Power SQI ($pSQI$):** Relative ratio of QRS frequency power ($10 - 30\text{ Hz}$) to total power.

---
**Certified by Heinrich (Ag18) & Jesse (Ag04)**  
*Dr. Saber Electrophysiology Research & Safety Suite*

\newpage
---
---

# دوسیه علمی و تخصصی: مبانی ریاضی و الگوریتمی تشخیص ۲۵ آریتمی قلبی در رت
**نویسنده اصلی:** هاینریش (Ag18 - معمار ارشد علوم داده و حسابرسی الگوریتمی)  
**همکار فنی و نرم‌افزاری:** جسی (Ag04 - معمار ارشد سیستم‌های بک‌اند)  
**سامانه:** ایستگاه تحلیل الکتروفیزیولوژی قلب رت دکتر صابر (نسخه 6.0.2)  
**انطباق با استانداردهای بین‌المللی:** کنوانسیون لامبث ۲ (Lambeth Conventions II - Curtis & Walker)، دستورالعمل فارماکولوژی ایمنی ICH S7B، و چارچوب آماری کیفیت سیگنال Clifford SQI  

---

## ۱. چکیده اجرایی و فیزیولوژی پایه قلب جوندگان آزمایشگاهی
رت‌های آزمایشگاهی (به‌ویژه گونه *Rattus norvegicus* و نژادهای Wistar و Sprague-Dawley) دارای ضربان قلب پایه بسیار سریعی در محدوده **۳۰۰ تا ۵۰۰ ضربان در دقیقه (BPM)** هستند. این ویژگی سبب می‌شود که مدت‌زمان یک چرخه کامل قلبی (فاصله RR) تنها **۱۲۰ تا ۲۰۰ میلی‌ثانیه** باشد؛ در حالی که این مقدار در انسان بین ۸۰۰ تا ۱۰۰۰ میلی‌ثانیه است.

به دلیل این تفاوت چشمگیر فیزیولوژیک:
- موج T در رت بلافاصله پس از موج S پدیدار شده و بخش عمده پتانسیل عمل بطنی را جریان گذرای برون‌سوی پتاسیم ($I_{to}$) هدایت می‌کند و فاز فلات (Plateau Phase) مشابه قلب انسان در آن وجود ندارد.
- فواصل الکتروکاردیوگرام بسیار فشرده هستند: بازه PR طبیعی بین **۳۵ تا ۵۰ میلی‌ثانیه** و پهنای کمپلکس QRS تنها **۱۰ تا ۲۵ میلی‌ثانیه** است.
- الگوریتم‌های استاندارد قلب انسان (مانند فیلترهای باند ۵ تا ۱۵ هرتز یا پنجره‌های انتگرال‌گیری ۱۰۰ تا ۱۵۰ میلی‌ثانیه‌ای روش Pan-Tompkins) به هیچ وجه برای رت قابل استفاده نبوده و منجر به خطای کامل محاسباتی می‌شوند.

سامانه نرم‌افزاری **دکتر صابر (نسخه 6.0.2)** بر اساس مدل‌سازی دقیق الکتروفیزیولوژی جوندگان بنا شده و قادر است **۲۵ نوع پاتولوژی قلبی** را با شروط دقیق ریاضی، محاسبه بار آریتمی (Burden %)، تعیین نمره شدت بین‌المللی لامبث (Curtis & Walker) و تفکیک نویزهای حرکتی حیوان از طریق **گیت آماری کلیفورد ($K \ge 3$)** تحلیل و گزارش کند.

---

## ۲. پایپ‌لاین پیش‌پردازش سیگنال و آشکارسازی قله‌های R

### ۲.۱. فیلترینگ دوگانه دیجیتال (Zero-Phase Dual Filtering)
سیگنال خام ولتاژ بر حسب میکروولت ($x[n]$) با فرکانس نمونه‌برداری $f_s$ (استاندارد $1000\text{ Hz}$) ثبت می‌شود و بدون ایجاد اعوجاج فازی توسط فیلتر دوطرفه (`filtfilt`) پردازش می‌گردد:

1. **فیلتر میان‌گذر باترورث مرتبه ۳ (Butterworth 3rd-Order):**
   $$H_{BP}(z) = \frac{B(z)}{A(z)}, \quad f_{low} = 0.5\text{ Hz}, \quad f_{high} = 40.0\text{ Hz}$$
   این فیلتر نوسانات ناشی از تنفس قفسه سینه حیوان (زیر $0.5\text{ Hz}$) و نویزهای عضلانی ناشی از لرزش یا انقباضات اسکلتی (بالای $40\text{ Hz}$) را به طور کامل تضعیف می‌کند.

2. **فیلتر ناچ دیجیتال ۵۰ هرتز (IIR Notch Filter):**
   $$Q = 30.0, \quad \omega_0 = \frac{2\pi \cdot 50.0}{f_s}$$
   این فیلتر هارمونیک برق شهر ($50\text{ Hz}$) را حذف می‌کند بدون آنکه به انرژی فرکانسی صعودی کمپلکس QRS آسیبی وارد سازد.

---

### ۲.۲. الگوریتم نجات قله‌های R با پرومیننس کوانتایل-۸۵ (Heinrich Audit 2026)
در رت‌های بیهوش یا هشیار، حرکات ناگهانی یا انقباضات دیافراگم اسلیک‌های نوک‌تیز غول‌پیکری با ولتاژ بالا ایجاد می‌کنند. در الگوریتم‌های کلاسیک، این پدیده‌ها میانگین دامنه را به شدت بالا برده و سبب می‌شدند که کمپلکس‌های طبیعی قلب به اشتباه نادیده گرفته شوند.

الگوریتم بهینه‌سازی‌شده هاینریش این مشکل را به صورت زیر برطرف می‌نماید:
1. ابتدا تمامی ماکزیمم‌های محلی سیگنال فیلترشده استخراج شده و مقدار برجستگی توپولوژیکی (Prominence) برای هر قله ($\mathcal{P}_i$) محاسبه می‌گردد.
2. صدک ۸۵ام مقادیر برجستگی محاسبه می‌شود:
   $$\mathcal{P}_{85} = \text{Quantile}(\{\mathcal{P}_i\}, 0.85)$$
3. آستانه دینامیک و انطباقی تشخیص قله‌های R تعیین می‌شود:
   $$\Theta_{prominence} = \max\left(0.15 \cdot \max(x_{filt}), \ 0.35 \cdot \mathcal{P}_{85}\right)$$
4. برای ممانعت از شمارش مضاعف امواج بلند T رت، پنجره دوره تحریک‌ناپذیری (Refractory Blanking Window) با ضابطه زیر اعمال می‌گردد:
   $$\Delta t_{refractory} = 0.080\text{ s} \ (80\text{ ms})$$
   که متناظر با حداکثر سقف فیزیولوژیک **۷۵۰ ضربان در دقیقه** در رت بوده و ایمنی کامل تشخیص را تضمین می‌کند.

---

## ۳. ماتریس و فرمول‌های ریاضی تشخیص ۲۵ پاتولوژی رت
تمام شروط زیر مستقیماً منطبق بر کدهای پیاده‌سازی‌شده در فایل‌های `modules/arrhythmia_detection.py` و `modules/ecg_analysis.py` هستند:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        معماری طبقه‌بندی ۲۵ آریتمی قلبی در رت                           │
├────────────────────┬────────────────────┬────────────────────┬────────────────────────┤
│ ۱. آریتمی‌های سینوسی│ ۲. اکتوپی‌های دهلیزی│ ۳. بلوک‌های هدایتی │ ۴. آریتمی‌های بطنی/مرگ  │
├────────────────────┼────────────────────┼────────────────────┼────────────────────────┤
│ • برادی‌کاردی سینوسی│ • انقباض زودرس (PAC)│ • بلوک درجه یک     │ • انقباض زودرس بطن(PVC)│
│ • تاکی‌کاردی سینوسی│ • تاکی‌کاردی دهلیز │ • بلوک درجه دو نوع۱│ • بیژمینی بطنی         │
│ • آریتمی تنفسی(RSA)│ • فلوتر دهلیزی     │ • بلوک درجه دو نوع۲│ • تری‌ژمینی بطنی       │
│ • ایست سینوسی      │ • فیبریلاسیون دهلیز│ • بلوک کامل قلبی   │ • تاکی‌کاردی بطنی (VT) │
│                    │                    │ • ریتم گریز جانکشن │ • چرخش دوکی (TdP)      │
│                    │                    │ • تاکی‌کاردی جانکشن│ • فیبریلاسیون بطن (VF) │
│                    │                    │                    │ • بالارفتگی قطعه ST    │
│                    │                    │                    │ • فرورفتگی قطعه ST     │
│                    │                    │                    │ • طولانی شدن فاصله QT  │
│                    │                    │                    │ • فعالیت بدون نبض(PEA) │
│                    │                    │                    │ • ایست کامل قلبی(اسیستول)│
└────────────────────┴────────────────────┴────────────────────┴────────────────────────┘
```

---

### گروه اول: آریتمی‌های گره سینوسی (Sinus Node Dynamics)

#### ۱. برادی‌کاردی سینوسی (Sinus Bradycardia)
- **شرط ریاضی:** $\text{HR} < 250\text{ BPM}$
- **تفسیر فیزیولوژیک و فارماکولوژیک:** ضربان قلب طبیعی رت آزمایشگاهی در شرایط پایه ۳۰۰ تا ۵۰۰ است. ضربان زیر ۲۵۰ نشان‌دهنده سرکوب گره سینوسی-دهلیزی (SA Node) ناشی از بیهوشی عمیق (کتامین/ایزوفلوران)، هیپوترمی شدید، افزایش تون عصب واگ، هیپرکالمی یا مصرف داروهای مهارکننده بتا است.

#### ۲. تاکی‌کاردی سینوسی (Sinus Tachycardia)
- **شرط ریاضی:** $\text{HR} > 500\text{ BPM}$
- **تفسیر فیزیولوژیک و فارماکولوژیک:** افزایش غیرطبیعی سرعت شلیک گره SA بالاتر از ۵۰۰ ضربان در دقیقه به دلیل استرس، درد حاد، هیپرترمی، کاهش حجم خون، یا اثر مستقیم داروهای مقلد سمپاتیک (ایزوپروترنول و دوبوتامین).

#### ۳. آریتمی سینوسی تنفسی (Respiratory Sinus Arrhythmia - RSA)
- **شرط ریاضی:**
  $$10\% \le CV_{RR} \le 25\%, \quad \text{که در آن } CV_{RR} = \frac{\sigma_{RR}}{\mu_{RR}} \times 100$$
- **تفسیر فیزیولوژیک:** نوسان دوره‌ای و طبیعی ضربان قلب همگام با ریتم تنفس رت ($70-115\text{ BrPM}$). در دم تون واگ کاهش یافته و ضربان زیاد می‌شود و در بازدم عکس آن رخ می‌دهد. این یک شاخص سلامت سیستم عصبی خودکار است و فقدان آن نشانه نوروپاتی اتونوم است.

#### ۴. ایست سینوسی (Sinus Arrest)
- **شرط ریاضی:**
  $$\exists \ RR_i > 800\text{ ms} \quad (\equiv HR < 75\text{ BPM}) \quad \text{با فیلتر خوشه‌ای } K \ge 3$$
- **تفسیر فیزیولوژیک:** ناتوانی گره SA در تولید ایمپالس الکتریکی که به مکث‌های طولانی بیش از ۸۰۰ میلی‌ثانیه می‌انجامد. رخدادهای منفرد (< ۳ بار) به عنوان «مشکوک/گذرا» نشانه‌گذاری می‌شوند تا آرتیفکت‌های حرکتی فیلتر گردند.

---

### گروه دوم: اکتوپی و دیس‌ریتمی‌های دهلیزی (Atrial Arrhythmias)

#### ۵. انقباض زودرس دهلیزی (Premature Atrial Contractions - PAC)
- **شرط ریاضی:**
  $$RR_i < 0.80 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.05 \cdot \mu_{RR} \quad (K \ge 3)$$
- **تفسیر فیزیولوژیک:** دپلاریزاسیون زودهنگام ناشی از کانون نابجای دهلیزی خارج از گره SA همراه با موج P غیرطبیعی و مکث پس از اکتوپی اغلب ناقص یا غیرجبرانی.

#### ۶. تاکی‌کاردی دهلیزی (Atrial Tachycardia - AT)
- **شرط ریاضی:**
  $$500 < HR < 700\text{ BPM} \quad \text{AND} \quad CV_{RR} < 10\% \text{ (ریتم منظم)}$$
- **تفسیر فیزیولوژیک:** ریتم بسیار سریع و منظم دهلیزی ناشی از کانون نابجا یا مدار خودکار در دهلیز رت، که در مدل‌های تجربی بازآرایی دهلیزی یا مصرف آکونیتین دیده می‌شود.

#### ۷. فیبریلاسیون دهلیزی (Atrial Fibrillation - AFib)
- **شرط ریاضی:**
  $$CV_{RR} > 25\% \quad \text{AND} \quad \text{ریتم کاملاً نامنظم} \quad \text{AND} \quad \text{فقدان امواج P}$$
- **تفسیر فیزیولوژیک:** فعالیت الکتریکی کائوتیک دهلیز با فواصل کاملاً تصادفی RR و نوسانات فیبریلاتوری خط پایه، ناشی از ریز-بازورودی‌ها در دهلیزهای اتساع‌یافته یا فیبروتیک.

#### ۸. فلوتر دهلیزی (Atrial Flutter)
- **شرط ریاضی:**
  $$700 \le HR \le 900\text{ BPM} \quad \text{AND} \quad \text{ریتم منظم}$$
- **تفسیر فیزیولوژیک:** مدار بزرگ بازورودی دهلیزی (Macro-reentry) با امواج مشخص دندانه‌اره‌ای در ضربان‌های فوق‌سریع ۷۰۰ تا ۹۰۰ در دقیقه.

---

### گروه سوم: بلوک‌های گره AV و هدایت قلبی (AV Conduction Blocks)

#### ۹. ریتم گریز اتصالی / جانکشنال (Junctional Escape Rhythm)
- **شرط ریاضی:**
  $$100 \le HR \le 200\text{ BPM} \quad \text{AND} \quad \text{ریتم منظم}$$
- **تفسیر فیزیولوژیک:** ضربان‌ساز ثانویه گره AV پس از خاموشی گره سینوسی، با نرخ ذاتی ۱۰۰ تا ۲۰۰ در رت فعال می‌شود.

#### ۱۰. تاکی‌کاردی اتصالی / جانکشنال (Junctional Tachycardia)
- **شرط ریاضی:**
  $$250 \le HR \le 400\text{ BPM} \quad \text{با امواج P معکوس یا غایب}$$
- **تفسیر فیزیولوژیک:** تحریک‌پذیری بیش از حد بافت محل اتصال دهلیز-بطن به علت مسمومیت با دیژیتالیس یا ایسکمی موضعی.

#### ۱۱. بلوک دهلیزی-بطنی درجه یک (First-Degree AV Block)
- **شرط ریاضی:**
  $$PR\text{-interval} > 55.0\text{ ms} \quad (\text{محدوده نرمال در رت: } 35 - 50\text{ ms})$$
- **تفسیر فیزیولوژیک:** تأخیر در انتقال تحریک از دهلیز به بطن بدون افتادن ضربان. شاخص اصلی اثرات داروهای مسدودکننده کانال کلسیمی.

#### ۱۲. بلوک دهلیزی-بطنی درجه دو موبیتز ۱ (Second-Degree AVB Mobitz I / Wenckebach)
- **شرط ریاضی:**
  $$RR_i < RR_{i+1} < RR_{i+2} \dots \text{ و سپس مکث } RR_{pause} > 1.6 \cdot \mu_{RR} \quad (K \ge 3)$$
- **تفسیر فیزیولوژیک:** طولانی شدن تدریجی زمان هدایت گره‌ای در هر چرخه تا جایی که یک ضربان بطنی ساقط شود.

#### ۱۳. بلوک دهلیزی-بطنی درجه دو موبیتز ۲ (Second-Degree AVB Mobitz II)
- **شرط ریاضی:**
  $$|RR_{pause} - 2.0 \cdot \mu_{RR}| \le 0.20 \cdot \mu_{RR} \quad \text{بدون افزایش تدریجی قبلی} \quad (K \ge 3)$$
- **تفسیر فیزیولوژیک:** افت ناگهانی هدایت زیر گره هیس، که پیش‌درآمد خطرناک بلوک کامل قلبی محسوب می‌گردد.

#### ۱۴. بلوک کامل قلبی / درجه سه (Third-Degree Complete AV Block)
- **شرط ریاضی:**
  $$50 \le HR \le 120\text{ BPM} \quad \text{همراه با استقلال فرکانس موج P و کمپلکس QRS (تفکیک کامل)}$$
- **تفسیر فیزیولوژیک:** قطع کامل ارتباط الکتریکی دهلیزها و بطن‌ها؛ ضربان بطن توسط کانون بطنی بسیار کند (۵۰ تا ۱۲۰ ضربان) اداره می‌شود.

---

### گروه چهارم: آریتمی‌های بطنی و شاخص‌های فارماکولوژی ایمنی

#### ۱۵. انقباض زودرس بطنی (Premature Ventricular Complex - PVC)
- **شرط ریاضی:**
  $$RR_i < 0.75 \cdot \mu_{RR} \quad \text{AND} \quad RR_{i+1} > 1.20 \cdot \mu_{RR} \quad \text{AND} \quad QRS_{width} > 25\text{ ms} \quad (K \ge 3)$$
- **فرمول محاسبه بار آریتمی بطنی (Burden Metric):**
  $$\text{Burden}_{\text{PVC}} = \frac{N_{\text{PVC}}}{N_{\text{total beats}}} \times 100\%$$
- **تفسیر فیزیولوژیک:** کانون نابجا در میوکارد بطن که سبب انقباض با کمپلکس پهن و مکث جبرانی کامل می‌گردد. بار آریتمی بالای ۱۰٪ نشانه کاردیومیوپاتی بطنی است.

#### ۱۶. بیژمینی بطنی (Ventricular Bigeminy)
- **شرط ریاضی:**
  $$\text{توالی متناوب یک در میان } [RR_{short}, RR_{long}] \text{ برای } \ge 3 \text{ چرخه و بیش از } 15\% \text{ کل ضربان‌ها}$$
- **تفسیر فیزیولوژیک:** الگوی یک ضربان نرمال و بلافاصله یک PVC که ناشی از مسمومیت گلیکوزیدهای قلبی یا هیپوکسی شدید است.

#### ۱۷. تری‌ژمینی بطنی (Ventricular Trigeminy)
- **شرط ریاضی:**
  $$\text{توالی دوره‌ای } [RR_{norm}, RR_{norm}, RR_{short}] \text{ برای } \ge 3 \text{ چرخه و بیش از } 10\% \text{ کل ضربان‌ها}$$

#### ۱۸. تاکی‌کاردی بطنی (Ventricular Tachycardia - VT)
- **شرط ریاضی:**
  $$HR > 700\text{ BPM} \quad \text{با کمپلکس‌های پهن و بدشکل بطنی}$$
  - **تاکی‌کاردی بطنی غیرمداوم (NSVT):** مدت‌زمان کمتر از ۱۵ ثانیه (امتیاز لامبث ۳).
  - **تاکی‌کاردی بطنی مداوم (Sustained VT):** مدت‌زمان ۱۵ ثانیه یا بیشتر (امتیاز لامبث ۴).
- **تفسیر فیزیولوژیک:** بحرانی‌ترین نقطه پایانی در مطالعات سم‌شناسی داروهای تجربی قلبی.

#### ۱۹. تورساد دی پوانت / چرخش دوکی (Torsades de Pointes - TdP)
- **شرط ریاضی:**
  $$\text{تاکی‌کاردی پلی‌مورفیک بطنی همراه با پیچش سینوسی قله‌ها حول خط پایه و } QTc > 100\text{ ms}$$
- **تفسیر فیزیولوژیک:** ناشی از بلوک کانال‌های hERG و طولانی شدن شدید رپلاریزاسیون قلبی (استاندارد ICH S7B).

#### ۲۰. فیبریلاسیون بطنی (Ventricular Fibrillation - VF)
- **شرط ریاضی:**
  $$HR > 800\text{ BPM} \quad \text{AND} \quad CV_{RR} > 50\% \quad \text{AND} \quad \text{فقدان کامل کمپلکس‌های تفکیک‌پذیر QRS}$$
- **تفسیر فیزیولوژیک:** فروپاشی کامل الکترومکانیکی قلب بدون برون‌ده قلبی مؤثر؛ عامل اصلی مرگ ناگهانی قلبی در مدل‌های ایسکمی-پرفیوژن مجدد.

---

### گروه پنجم: ایسکمی، رپلاریزاسیون و موارد احیا

#### ۲۱. بالارفتگی قطعه ST (ST Segment Elevation)
- **شرط ریاضی:**
  $$V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) > +0.100\text{ mV}$$
- **تفسیر فیزیولوژیک:** شاخص بالینی انفارکتوس حاد ترانسمورال میوکارد در مدل‌های بستن شریان کرونری چپ (LAD Ligation).

#### ۲۲. فرورفتگی قطعه ST (ST Segment Depression)
- **شرط ریاضی:**
  $$V(J\text{-point} + 15\text{ ms}) - V(PR_{baseline}) < -0.100\text{ mV}$$
- **تفسیر فیزیولوژیک:** ایسکمی ساب‌اندوکاردیک بطن چپ یا سمیت حاد گلیکوزیدها.

#### ۲۳. طولانی شدن فاصله QT و فرمول Kmecova-Klimas
- **فرمول تصحیح نرخ در رت:** فرمول انسان بازت به دلیل ضربان بالای رت خطای شدید دارد. فرمول استاندارد مقالات فیزیولوژی جوندگان (Kmecova & Klimas, 2010):
  $$QT_c = \frac{QT}{\sqrt{RR / 100\text{ ms}}}$$
- **شرط پاتولوژیک:** $QT_c > 90.0\text{ ms}$ (محدوده طبیعی رت ۶۰ تا ۸۵ میلی‌ثانیه است).

#### ۲۴. فعالیت الکتریکی بدون نبض (Pulseless Electrical Activity - PEA)
- **شرط ریاضی:**
  $$\text{وجود کمپلکس‌های دپلاریزاسیون الکتریکی با میانگین دامنه بسیار ناچیز } < 10.0\ \mu\text{V}$$

#### ۲۵. ایست کامل قلبی / اسیستول (Asystole)
- **شرط ریاضی:**
  $$HR < 30\text{ BPM} \quad \text{یا توقف پیوسته خط صاف الکتریکی } \Delta t_{pause} > 2.0\text{ s}$$
  مستقیماً متناظر با **امتیاز لامبث ۶** (مرگ غیرقابل برگشت قلبی).

---

## ۴. موتور محاسبه نمره استانداردهای بین‌المللی لامبث (Lambeth Conventions II)
استاندارد مرجع جهانی فارماکولوژی قلبی عروقی جوندگان (Curtis et al., *Br J Pharmacol*, 2013) در نرم‌افزار به صورت خودکار محاسبه می‌شود:

$$\text{Lambeth Score} = \begin{cases} 
6 & \text{ایست کامل قلبی (اسیستول) یا فیبریلاسیون بطنی برگشت‌ناپذیر} \\
5 & \text{فیبریلاسیون بطنی برگشت‌پذیر (VF)} \\
4 & \text{تاکی‌کاردی بطنی مداوم (Sustained VT } \ge 15\text{ s)} \\
3 & \text{تاکی‌کاردی بطنی غیرمداوم (NSVT } < 15\text{ s)} \\
2 & \text{تعداد اکستراسیستول بطنی } \ge 50 \text{ یا بیژمینی / تری‌ژمینی یا سالوو} \\
1 & \text{تعداد اکستراسیستول بطنی بین ۱۰ تا ۴۹ ضربان} \\
0 & \text{ریتم سینوسی نرمال یا اکتوپی بطنی کمتر از ۱۰ ضربان}
\end{cases}$$

که در آن مجموع اکستراسیستول‌ها به صورت زیر است:
$$\text{Total VPBs} = N_{\text{PVC}} + 2 \cdot N_{\text{Bigeminy}} + N_{\text{Trigeminy}}$$

---

## ۵. معماری هوشمند حذف نویز و گیت آماری کلیفورد (Clifford SQI)
حیوانات آزمایشگاهی در حین ثبت سیگنال دچار تکان، خاراندن یا انقباضات تنفسی می‌شوند. برای جلوگیری از گزارش مثبت کاذب (False Positive):
1. **قاعده خوشه‌ای $K \ge 3$:** هیچ پاتولوژی دوره‌ای (ایست سینوسی، PAC، PVC، بلوک‌های AV) قطعی اعلام نمی‌شود مگر آنکه حداقل در ۳ ضربان یا چرخه مستقل ثبت گردد؛ در غیر این صورت برچسب `SUSPECTED / TRANSIENT` می‌خورد.
2. **گیت کیفیت سیگنال کلیفورد (Clifford Statistical Gate):**
   - **ضریب کشیدگی ($kSQI$ - Kurtosis):**
     $$kSQI = \frac{\frac{1}{N}\sum_{i=1}^N (x_i - \bar{x})^4}{\sigma^4}$$
     سیگنال سالم رت به دلیل قله‌های تیز R دارای $kSQI > 5.0$ است. در صورتی که $kSQI < 3.0$ شود، سیگنال آلوده به نویزهای لرزشی تشخیص داده شده و از پردازش اشتباه جلوگیری می‌شود.
   - **ضریب چولگی ($sSQI$ - Skewness):** شناسایی عدم تقارن ناشی از اشباع تقویت‌کننده دستگاه (Amplifier Saturation).
   - **توان نسبی کمپلکس ($pSQI$):** نسبت توان فرکانسی در بازه ۱۰ تا ۳۰ هرتز به کل توان طیفی.

---
**تأییدیه رسمی و مهر علمی:**  
هاینریش (Ag18) و جسی (Ag04)  
*دپارتمان الکتروفیزیولوژی محاسباتی سامانه نوار قلب رت دکتر صابر*
