# گزارش تحقیق: بهترین کتابخانه‌های پایتون برای تحلیل ECG (2026)

## خلاصه اجرایی

پس از بررسی جامع، **NeuroKit2** و **BioSPPy** به عنوان برترین گزینه‌ها برای تحلیل حرفه‌ای ECG شناسایی شدند.

---

## 🏆 رتبه‌بندی نهایی (بر اساس کیفیت و جامعیت)

### 1. **NeuroKit2** ⭐⭐⭐⭐⭐

**وضعیت:** فعال و پرطرفدار | **نصب:** `pip install neurokit2`

**نقاط قوت:**

- جامع‌ترین کتابخانه برای سیگنال‌های زیستی (ECG, PPG, EDA, EEG, EMG, RSP)
- رابط کاربری بسیار ساده (چند خط کد برای تحلیل کامل)
- الگوریتم‌های متعدد برای تشخیص R-peak (Pan-Tompkins, Hamilton, و...)
- پشتیبانی کامل از HRV (Heart Rate Variability)
- مستندات عالی و جامعه فعال
- توابع پیشرفته برای visualization
- اعتبارسنجی علمی شده (مقالات منتشر شده)

**نقاط ضعف:**

- سرعت متوسط (کمی کندتر از sleepecg)

**مناسب برای:** پروژه‌های تحقیقاتی، کلینیکی، و آموزشی

---

### 2. **BioSPPy** ⭐⭐⭐⭐⭐

**وضعیت:** فعال | **نصب:** `pip install biosppy`

**نقاط قوت:**

- ماژولار و قدرتمند برای پردازش سیگنال‌های زیستی
- الگوریتم‌های متعدد برای R-peak detection (Gamboa, Hamilton, Engelse-Zeelenberg)
- استخراج ویژگی‌های پیشرفته (time, frequency, non-linear domains)
- مناسب برای machine learning workflows
- کیفیت سیگنال (signal quality assessment)

**نقاط ضعف:**

- رابط کاربری کمی پیچیده‌تر از NeuroKit2
- مستندات کمتر جامع

**مناسب برای:** پروژه‌های ML/AI، تحلیل‌های عمیق سیگنال

---

### 3. **WFDB-Python** ⭐⭐⭐⭐

**وضعیت:** فعال | **نصب:** `pip install wfdb`

**نقاط قوت:**

- دقت بالا در R-peak detection (XQRS detector)
- دسترسی به PhysioNet database (بزرگترین منبع داده‌های ECG)
- استاندارد طلایی برای خواندن/نوشتن فایل‌های WFDB
- الگوریتم‌های اعتبارسنجی شده

**نقاط ضعف:**

- سرعت پایین (کندترین گزینه)
- تمرکز بیشتر روی I/O تا تحلیل

**مناسب برای:** کار با PhysioNet، پروژه‌های تحقیقاتی با نیاز به دقت بالا

---

### 4. **HeartPy** ⭐⭐⭐⭐

**وضعیت:** فعال | **نصب:** `pip install heartpy`

**نقاط قوت:**

- بهترین گزینه برای سیگنال‌های نویزی (PPG و ECG)
- الگوریتم adaptive threshold برای peak detection
- مقاوم در برابر clipping و نویز
- HRV metrics کامل (time-domain و frequency-domain)

**نقاط ضعف:**

- تمرکز اصلی روی PPG (نه ECG)
- ویژگی‌های ECG-specific کمتر

**مناسب برای:** محیط‌های واقعی با نویز بالا، wearable devices

---

### 5. **sleepecg** ⭐⭐⭐⭐

**وضعیت:** فعال | **نصب:** `pip install sleepecg`

**نقاط قوت:**

- سریع‌ترین کتابخانه (100x سریع‌تر از WFDB)
- پیاده‌سازی بهینه Pan-Tompkins
- مناسب برای real-time processing

**نقاط ضعف:**

- تمرکز فقط روی R-peak detection
- ویژگی‌های محدود

**مناسب برای:** پردازش real-time، داده‌های حجیم

---

### 6. **py-ecg-detectors** ⭐⭐⭐

**وضعیت:** فعال | **نصب:** `pip install py-ecg-detectors`

**نقاط قوت:**

- 8 الگوریتم مختلف برای R-peak detection
- مناسب برای مقایسه الگوریتم‌ها
- ماژول HRV analysis

**نقاط ضعف:**

- محدود به peak detection و HRV
- بدون preprocessing پیشرفته

**مناسب برای:** تحقیقات الگوریتمی، benchmarking

---

## 📊 جدول مقایسه سریع

| کتابخانه  | دقت        | سرعت       | جامعیت     | سهولت استفاده | پشتیبانی   |
| --------- | ---------- | ---------- | ---------- | ------------- | ---------- |
| NeuroKit2 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐   | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐    | ⭐⭐⭐⭐⭐ |
| BioSPPy   | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐   | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐      | ⭐⭐⭐⭐   |
| WFDB      | ⭐⭐⭐⭐⭐ | ⭐⭐       | ⭐⭐⭐⭐   | ⭐⭐⭐        | ⭐⭐⭐⭐⭐ |
| HeartPy   | ⭐⭐⭐⭐   | ⭐⭐⭐⭐   | ⭐⭐⭐     | ⭐⭐⭐⭐      | ⭐⭐⭐⭐   |
| sleepecg  | ⭐⭐⭐⭐   | ⭐⭐⭐⭐⭐ | ⭐⭐       | ⭐⭐⭐⭐      | ⭐⭐⭐     |

---

## 🎯 توصیه نهایی برای پروژه صابر

**انتخاب اول: NeuroKit2**

**دلایل:**

1. ✅ جامع‌ترین ابزار (ECG + HRV + Signal Quality + Visualization)
2. ✅ کد تمیز و خوانا (مناسب برای نگهداری)
3. ✅ مستندات عالی (کاهش زمان توسعه)
4. ✅ اعتبار علمی (مقالات peer-reviewed)
5. ✅ جامعه فعال (رفع باگ سریع)

**انتخاب دوم (پشتیبان): BioSPPy**

- اگر نیاز به ML/AI workflows داشتید
- اگر سرعت اولویت بالاتری داشت

---

## 💻 نمونه کد NeuroKit2

```python
import neurokit2 as nk
import numpy as np

# خواندن سیگنال (فرضی)
ecg_signal = nk.ecg_simulate(duration=10, sampling_rate=1000)

# پردازش کامل ECG (یک خط!)
signals, info = nk.ecg_process(ecg_signal, sampling_rate=1000)

# استخراج R-peaks
rpeaks = info["ECG_R_Peaks"]

# محاسبه HRV
hrv_indices = nk.hrv(signals, sampling_rate=1000)

# Visualization
nk.ecg_plot(signals, sampling_rate=1000)

print(f"Heart Rate: {signals['ECG_Rate'].mean():.2f} BPM")
print(f"HRV RMSSD: {hrv_indices['HRV_RMSSD'][0]:.2f} ms")
```

---

## 📦 نصب توصیه شده

```bash
pip install neurokit2
pip install biosppy  # پشتیبان
pip install wfdb     # برای خواندن فایل‌های .adicht (اگر WFDB format باشند)
```

---

## 🔗 منابع

- NeuroKit2: https://github.com/neuropsychology/NeuroKit
- BioSPPy: https://github.com/scientisst/BioSPPy
- WFDB: https://github.com/MIT-LCP/wfdb-python
- HeartPy: https://github.com/paulvangentcom/heartrate_analysis_python
- Benchmark: https://samproell.io/posts/signal/ecg-library-comparison/

---

**تاریخ تحقیق:** 2026-02-13
**نتیجه:** NeuroKit2 برای پروژه صابر بهترین انتخاب است.
