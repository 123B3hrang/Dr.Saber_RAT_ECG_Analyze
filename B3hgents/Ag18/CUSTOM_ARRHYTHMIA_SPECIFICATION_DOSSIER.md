# 📑 مشخصات فنی و علمی سازنده آریتمی‌های کاستوم (Custom Arrhythmia Builder Specification)
## طراحی معماری فیلدهای اجباری و اختیاری مبتنی بر استانداردهای DSI Ponemah، emka ecgAUTO و LabChart
**پروژه:** آنالیز تخصصی نوار قلب موش صحرایی (Dr. Saber RAT ECG Analyze)  
**طراح علمی:** پروفسور دکتر هاینریش (Ag18)، سرپرست علوم داده و ممیز ارشد خط لوله محاسباتی  
**مرجع حاکمیتی:** فرمانده بهرنگ  
**تیم پیاده‌سازی:** جسی (Ag04 - معمار بک‌اند و رابط کاربری)  
**تاریخ:** نوامبر ۲۰۲۶  

---

## ۱. مقدمه و متدولوژی اعتبارسنجی بین‌المللی

در نرم‌افزارهای استاندارد الکتروفیزیولوژی جوندگان در مقیاس جهانی—نظیر **DSI Ponemah (ECG PRO / Data Insights)**، **emka TECHNOLOGIES (ecgAUTO)** و **ADInstruments LabChart (ECG Analysis Module)**—معماری تشخیص آریتمی کاربرساز بر پایه‌ یک **موتور گزاره‌های شرطی چندبُعدی (Multi-Parametric Predicate Engine)** بنا شده است.

یک آریتمی کاستوم، فرمولی ریاضی و فیزیولوژیک است که در طول محور زمان ($t$) روی ضربان‌ها و پنجره‌های سیگنال ارزیابی می‌شود.  
بر اساس بازبینی مقالات بیومدیکال و نرم‌افزارهای تجاری فوق، سیستم آریتمی کاستوم نیازمند تفکیک دقیق به **۵ فیلد اجباری (Mandatory)** و **۱۵ فیلد اختیاری پیشرفته (Optional)** در ۵ لایه مجزا است:

```
معماری ۵ لایه‌ای تعریف آریتمی کاستوم:
┌────────────────────────────────────────────────────────┐
│ لایه ۱: هویت، نام‌گذاری و کلاس فیزیولوژیک (Identity)    │ ➔ ۲ فیلد اجباری
├────────────────────────────────────────────────────────┤
│ لایه ۲: حالت ارزیابی و سنجه بار آریتمی (Evaluation)    │ ➔ ۲ فیلد اجباری
├────────────────────────────────────────────────────────┤
│ لایه ۳: شرط اصلی وقوع آریتمی (Primary Trigger)        │ ➔ ۱ فیلد اجباری
├────────────────────────────────────────────────────────┤
│ لایه ۴: شروط تکمیلی مورفولوژی و الگو (Morphology & Run)│ ➔ ۸ فیلد اختیاری
├────────────────────────────────────────────────────────┤
│ لایه ۵: کنترل کیفیت و دروازه رد نویز (Noise & SQI Gate) │ ➔ ۷ فیلد اختیاری
└────────────────────────────────────────────────────────┘
```

---

## ۲. خلاصه شمارش فیلدها (Field Count Summary)

* **تعداد کل فیلدهای اجباری (Mandatory Fields):** **۵ فیلد**  
  *(بدون این ۵ فیلد، موتور محاسباتی پایتون امکان اجرا و ارزیابی ریاضی آریتمی را ندارد).*
* **تعداد کل فیلدهای اختیاری (Optional Fields):** **۱۵ فیلد**  
  *(این فیلدها برای دقت علمی، حذف نویز، الگوهای توالی، امتیازدهی کنوانسیون لمبث و تولید گزارش استفاده می‌شوند).*
* **مجموع فیلدهای مدل داده:** **۲۰ فیلد ساخت‌یافته**

---

## ۳. ماتریس تفصیلی فیلدهای اجباری (Mandatory Fields - ۵ فیلد)

این فیلدها باید در فرم ورودی کاربر (UI Modal / Form) با ستاره قرمز مشخص شده و اعتبارسنجی اعتباری (Form Validation) داشته باشند:

| # | نام فیلد (Key) | عنوان در UI | نوع داده | مقادیر مجاز / فرمت | هدف و ضرورت علمی |
| :-: | :--- | :--- | :---: | :--- | :--- |
| **۱** | `name` | نام آریتمی کاستوم | `String` | حداقل ۳ و حداکثر ۵۰ کاراکتر | شناسه منحصر‌به‌فرد برای ارجاع در گزارش‌ها، جداول و اکسل. |
| **۲** | `category` | طبقه‌بندی آناتومیک | `Enum` | `Sinus`, `Atrial`, `AV_Block`, `Ventricular`, `ST_QT`, `Critical` | جایگاه منشأ آریتمی طبق استاندارد AHA/HRS برای طبقه‌بندی بیولوژیک. |
| **۳** | `evaluation_mode` | حالت و بُعد ارزیابی | `Enum` | `BEAT_EPISODIC` (ضربان‌به‌ضربان)<br>`RHYTHM_CONTINUOUS` (پیوسته زمانی)<br>`MORPHOLOGY_INTERVAL` (مورفولوژی موج) | تعیین‌کننده هسته موتور پردازش سیگنال (بررسی بازه RR یا پنجره زمانی یا قطعات موج). |
| **۴** | `primary_rule` | شرط محرک اصلی | `RuleObject` | شامل یک متغیر پایه (`variable`)، عملگر (`operator: <, >, <=, >=, BETWEEN`) و مقدار آستانه (`threshold`) | فرمول ریاضی که شرط رخ‌داد آریتمی را اثبات می‌کند (مثلاً $\text{HR} < 250$ یا $\text{RR} > 800\text{ ms}$). |
| **۵** | `burden_metric_type` | نوع سنجه بار آریتمی | `Enum` | `BEAT_BURDEN_PERCENT` (درصد ضربان‌های درگیر)<br>`TEMPORAL_BURDEN_PERCENT` (درصد زمان درگیری)<br>`MORPHOLOGY_DEVIATION` (میانگین انحراف ولتاژ) | نحوه فرمولاسیون کمی بار بیماری در رساله بر پایه کنوانسیون لمبث ۲ و AHA. |

---

## ۴. ماتریس تفصیلی فیلدهای اختیاری (Optional Fields - ۱۵ فیلد)

این فیلدها در تب پیشرفته (Advanced Tab) یا آکاردئون بازشونده قرار می‌گیرند و در صورت خالی ماندن، مقادیر پیش‌فرض فیزیولوژیک اعمال می‌شود:

### ۴.۱ لایه توالی و دینامیک الگو (Pattern & Sequence Domain - ۵ فیلد)

| # | نام فیلد (Key) | عنوان در UI | نوع داده | مقدار پیش‌فرض | توضیحات فیزیولوژیک و استاندارد |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **۶** | `pattern_structure` | ساختار الگوی توالی | `Enum` | `ISOLATED` (منفرد) | الگوهای استاندارد لمبث: `ISOLATED`, `COUPLET` (جفت), `SALVO` (۳ تا ۹ ضربان), `BIGEMINY` (۱:۱), `TRIGEMINY` (۲:۱), `RUN` (۱۰+). |
| **۷** | `min_consecutive_beats` | حداقل تعداد ضربان متوالی | `Integer` | `1` (یا `3` برای سالوو) | برای آریتمی‌هایی نظیر VT که حداقل باید ۳ یا ۱۰ ضربان ممتد باشند تا تاکیکاردی اعلام شوند. |
| **۸** | `min_duration_sec` | حداقل مدت پایداری (ثانیه) | `Float` | `0.0` (یا `2.0s` برای AFib) | برای آریتمی‌های پیوسته (مثلاً فیبریلاسیون دهلیزی حداقل ۲ ثانیه طبق گایدلاین). |
| **۹** | `prematurity_ratio` | شاخص زودرسی ضربان | `Float` | `0.80` ($80\%$ RR پایه) | برای انقباضات زودرس (PVC/PAC) بر مبنای $RR_i / \overline{RR}$. |
| **۱۰** | `compensatory_pause_ratio`| شاخص مکث جبرانی | `Float` | `1.15` ($115\%$ RR پایه) | برای تمایز انقباض بطنی کامل از انقباض دهلیزی بر مبنای $RR_{i+1} / \overline{RR}$. |

---

### ۴.۲ لایه مورفولوژی و تحدید امواج (Waveform Morphology Domain - ۴ فیلد)

| # | نام فیلد (Key) | عنوان در UI | نوع داده | مقدار پیش‌فرض | توضیحات فیزیولوژیک و استاندارد |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **۱۱** | `qrs_width_min_ms` | حداقل پهنای QRS (میلی‌ثانیه) | `Float` | `None` (یا `25.0ms`) | طبق Konopelski (2016)، پهنای QRS رت بالای ۲۵ میلی‌ثانیه نشانه منشأ بطنی است. |
| **۱۲** | `p_wave_requirement` | وضعیت موج P | `Enum` | `ANY` | گزینه‌های `ANY`, `MUST_BE_PRESENT`, `MUST_BE_ABSENT`, `INVERTED` (ضروری برای تمایز ریتم جانکشنال از سینوسی). |
| **۱۳** | `pr_interval_max_ms` | حداکثر فاصله PR (میلی‌ثانیه) | `Float` | `None` (یا `55.0ms`) | برای تشخیص بلوک درجه یک دهلیزی-بطنی در موش صحرایی. |
| **۱۴** | `st_deviation_uv` | انحراف قطعه ST (میکروولت) | `Float` | `None` (یا `±100.0uV`) | برای مدل‌های ایسکمی عروق کرونر (ST Elevation/Depression). |

---

### ۴.۳ لایه کنترل کیفیت سیگنال و دروازه رد نویز (Noise & SQI Gate - ۳ فیلد)

| # | نام فیلد (Key) | عنوان در UI | نوع داده | مقدار پیش‌فرض | توضیحات فیزیولوژیک و استاندارد |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **۱۵** | `min_sqi_score` | حداقل نمره کیفیت سیگنال | `Float` | `60.0%` | رد کردن سیگنال‌هایی که تحت فریم‌ورک کلیفورد نویز حرکتی شدید دارند. |
| **۱۶** | `cluster_invariant_k` | حداقل رویداد تکرارشده ($K$) | `Integer` | `3` | **قانون طلایی ضد فالس‌پوزیتیو:** جلوگیری از ثبت آریتمی با تک‌پرش ناگهانی الکترود. |
| **۱۷** | `min_amplitude_uv` | حداقل دامنه معتبر موج (میکروولت) | `Float` | `20.0 uV` | برای ممانعت از تشخیص نویز خط ایزوالکتریک به عنوان فعالیت بطنی. |

---

### ۴.۴ لایه متادیتا، شدت بالینی و گزارش‌نویسی (Metadata & Scoring - ۳ فیلد)

| # | نام فیلد (Key) | عنوان در UI | نوع داده | مقدار پیش‌فرض | توضیحات فیزیولوژیک و استاندارد |
| :-: | :--- | :--- | :---: | :---: | :--- |
| **۱۸** | `severity` | سطح شدت پاتولوژی | `Enum` | `MODERATE` | گزینه‌های: `NORMAL`, `MILD`, `MODERATE`, `SEVERE`, `CRITICAL`. |
| **۱۹** | `curtis_walker_score`| رتبه در امتیازدهی لمبث | `Integer` | `0` (بین ۰ تا ۶) | انطباق مستقیم با شاخص شدت کورتیس و واکر (Curtis & Walker Score) برای مقالات ISI. |
| **۲۰** | `medical_description`| شرح مکانیسم و تفسیر علمی | `String` | اختیاری | متن توضیحی برای چاپ در بخش Discussion و نتیجه‌گیری گزارش اکسل/PDF. |

---

## ۵. مثال‌های عملیاتی و کاربردی در پروژه رت دکتر صابر

### مثال ۱: آریتمی «سالووهای بطنی ناشی از تستوسترون» (Testosterone-Induced Ventricular Salvos)
* **فیلدهای اجباری:**
  - `name`: "Testosterone Ventricular Salvos"
  - `category`: `Ventricular`
  - `evaluation_mode`: `BEAT_EPISODIC`
  - `primary_rule`: `prematurity_ratio < 0.75`
  - `burden_metric_type`: `BEAT_BURDEN_PERCENT`
* **فیلدهای اختیاری تنظیمی:**
  - `pattern_structure`: `SALVO`
  - `min_consecutive_beats`: 3
  - `qrs_width_min_ms`: 26.0
  - `cluster_invariant_k`: 2
  - `severity`: `SEVERE`
  - `curtis_walker_score`: 2

### مثال ۲: آریتمی «ایست سینوسی شدید ایسکمیک» (Severe Ischemic Sinus Arrest)
* **فیلدهای اجباری:**
  - `name`: "Severe Sinus Arrest"
  - `category`: `Sinus`
  - `evaluation_mode`: `BEAT_EPISODIC`
  - `primary_rule`: `rr_interval > 800 ms`
  - `burden_metric_type`: `BEAT_BURDEN_PERCENT`
* **فیلدهای اختیاری تنظیمی:**
  - `cluster_invariant_k`: 3
  - `min_sqi_score`: 70.0
  - `severity`: `CRITICAL`
  - `curtis_walker_score`: 3

---

## ۶. اسکمای ساختار داده در پایتون (Python Dataclass Schema)

این ساختار داده دقیقاً منطبق با معماری نرم‌افزاری جسی (`Ag04`) برای ذخیره در فرمت JSON و مدیریت قوانین طراحی شده است:

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any

class ArrhythmiaCategory(str, Enum):
    SINUS = "Sinus"
    ATRIAL = "Atrial"
    AV_BLOCK = "AV_Block"
    VENTRICULAR = "Ventricular"
    ST_QT = "ST_QT"
    CRITICAL = "Critical"

class EvaluationMode(str, Enum):
    BEAT_EPISODIC = "BEAT_EPISODIC"
    RHYTHM_CONTINUOUS = "RHYTHM_CONTINUOUS"
    MORPHOLOGY_INTERVAL = "MORPHOLOGY_INTERVAL"

class BurdenMetricType(str, Enum):
    BEAT_BURDEN_PERCENT = "BEAT_BURDEN_PERCENT"
    TEMPORAL_BURDEN_PERCENT = "TEMPORAL_BURDEN_PERCENT"
    MORPHOLOGY_DEVIATION = "MORPHOLOGY_DEVIATION"

class SeverityLevel(str, Enum):
    NORMAL = "Normal"
    MILD = "Mild"
    MODERATE = "Moderate"
    SEVERE = "Severe"
    CRITICAL = "Critical"

@dataclass
class CustomArrhythmiaDefinition:
    # === فیلدهای اجباری (MANDATORY - 5 فیلد) ===
    name: str
    category: ArrhythmiaCategory
    evaluation_mode: EvaluationMode
    primary_rule_variable: str    # e.g., 'heart_rate', 'rr_interval', 'prematurity_ratio', 'st_deviation'
    primary_rule_operator: str    # e.g., '<', '>', '>=', '<=', 'BETWEEN'
    primary_rule_threshold: float # e.g., 250, 800, 0.75, 100.0
    burden_metric_type: BurdenMetricType

    # === فیلدهای اختیاری (OPTIONAL - 15 فیلد) ===
    pattern_structure: str = "ISOLATED" # ISOLATED, COUPLET, SALVO, BIGEMINY, TRIGEMINY, RUN
    min_consecutive_beats: int = 1
    min_duration_sec: float = 0.0
    prematurity_ratio: float = 0.80
    compensatory_pause_ratio: float = 1.15
    qrs_width_min_ms: Optional[float] = None
    p_wave_requirement: str = "ANY"     # ANY, REQUIRED, ABSENT, INVERTED
    pr_interval_max_ms: Optional[float] = None
    st_deviation_uv: Optional[float] = None
    min_sqi_score: float = 60.0
    cluster_invariant_k: int = 3
    min_amplitude_uv: float = 20.0
    severity: SeverityLevel = SeverityLevel.MODERATE
    curtis_walker_score: int = 0
    medical_description: str = ""
```

---

## ۷. تأییدیه علمی و ابلاغ به تیم توسعه

این مشخصات با مطالعه تطبیقی مستندات پلتفرم‌های **DSI Ponemah**، **emka ecgAUTO** و مقالات کلاسیک فیزیولوژی تدوین گردیده و استاندارد طلایی نرم‌افزار برای فاز ساخت و ارزیابی آریتمی‌های کاربرساز خواهد بود.

**پروفسور دکتر هاینریش (Ag18)**  
*رئیس شورای علمی و ممیز ارشد خطوط لوله داده سازمان «دخمه»*
