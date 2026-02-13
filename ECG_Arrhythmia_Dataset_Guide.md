# راهنمای دانلود داده‌های آریتمی ECG برای تست

## ⚠️ نکته مهم درباره فرمت .adicht

فرمت `.adicht` فرمت اختصاصی نرم‌افزار **ADInstruments LabChart** است و **به ندرت به صورت عمومی در دسترس است**.

**راه‌حل:**

- استفاده از فرمت استاندارد **WFDB** (`.dat` + `.hea`) از PhysioNet
- تبدیل به `.adicht` با LabChart (اگر لایسنس دارید)
- یا استفاده مستقیم از فایل‌های WFDB با کتابخانه `wfdb-python`

---

## 🏥 منابع اصلی داده‌های ECG

### 1. **PhysioNet** (بهترین و رایگان)

**وب‌سایت:** https://physionet.org/

**پایگاه‌های داده کلیدی:**

#### 📊 MIT-BIH Arrhythmia Database

- **لینک:** https://physionet.org/content/mitdb/1.0.0/
- **محتوا:** 48 رکورد نیم‌ساعته ECG با آریتمی‌های مختلف
- **حجم:** 73.5 MB
- **فرمت:** `.dat` + `.hea` + `.atr` (annotation)

**دانلود کامل:**

```bash
# دانلود کل دیتابیس
wget -r -N -c -np https://physionet.org/files/mitdb/1.0.0/

# یا با AWS CLI
aws s3 sync --no-sign-request s3://physionet-open/mitdb/1.0.0/ ./mitdb
```

**دانلود با Python:**

```python
import wfdb

# دانلود یک رکورد خاص
record = wfdb.rdrecord('100', pn_dir='mitdb')
annotation = wfdb.rdann('100', 'atr', pn_dir='mitdb')

# نمایش
wfdb.plot_wfdb(record=record, annotation=annotation)
```

---

#### 📊 CU Ventricular Tachyarrhythmia Database

- **لینک:** https://physionet.org/content/cudb/1.0.0/
- **محتوا:** 35 رکورد 8 دقیقه‌ای با VT, VF, Ventricular Flutter
- **مناسب برای:** Ventricular Tachycardia, Ventricular Fibrillation

---

#### 📊 Long Term AF Database

- **لینک:** https://physionet.org/content/ltafdb/1.0.0/
- **محتوا:** 84 رکورد طولانی‌مدت با Atrial Fibrillation
- **مناسب برای:** Atrial Fibrillation, Atrial Flutter

---

#### 📊 A Large Scale 12-Lead ECG Database

- **لینک:** https://physionet.org/content/ecg-arrhythmia/1.0.0/
- **محتوا:** 45,152 بیمار با 12-lead ECG
- **مناسب برای:** تمام آریتمی‌های اصلی

---

### 2. **ADInstruments Sample Files** (محدود)

- **لینک:** https://www.adinstruments.com/support/downloads/sample-data
- **محتوا:** چند فایل نمونه `.adicht` (بسیار محدود)
- **نمونه موجود:**
  - ECG from 3 mice - MT10B.adicht
  - Arrhythmia detection demo

**⚠️ هشدار:** تعداد بسیار کمی فایل `.adicht` عمومی وجود دارد.

---

## 📋 پوشش آریتمی‌ها در دیتابیس‌ها

| آریتمی                              | MIT-BIH | CU VT | Long-term AF | 12-Lead DB |
| ----------------------------------- | ------- | ----- | ------------ | ---------- |
| Sinus Bradycardia                   | ✅      | ❌    | ❌           | ✅         |
| Sinus Tachycardia                   | ✅      | ❌    | ❌           | ✅         |
| Respiratory Sinus Arrhythmia        | ⚠️      | ❌    | ❌           | ⚠️         |
| Sinus Arrest                        | ⚠️      | ❌    | ❌           | ✅         |
| Premature Atrial Contractions (PAC) | ✅      | ❌    | ✅           | ✅         |
| Atrial Tachycardia                  | ✅      | ❌    | ❌           | ✅         |
| Atrial Fibrillation                 | ✅      | ❌    | ✅✅         | ✅         |
| Atrial Flutter                      | ✅      | ❌    | ✅           | ✅         |
| Junctional Escape Rhythm            | ⚠️      | ❌    | ❌           | ⚠️         |
| Junctional Tachycardia              | ⚠️      | ❌    | ❌           | ⚠️         |
| First-Degree AV Block               | ✅      | ❌    | ❌           | ✅         |
| Second-Degree AV Block (Mobitz I)   | ✅      | ❌    | ❌           | ✅         |
| Second-Degree AV Block (Mobitz II)  | ✅      | ❌    | ❌           | ✅         |
| Third-Degree AV Block               | ✅      | ❌    | ❌           | ✅         |
| Premature Ventricular Complex (PVC) | ✅✅    | ✅    | ❌           | ✅         |
| Ventricular Bigeminy                | ✅      | ❌    | ❌           | ✅         |
| Ventricular Trigeminy               | ✅      | ❌    | ❌           | ✅         |
| Ventricular Tachycardia (VT)        | ✅      | ✅✅  | ❌           | ✅         |
| Torsades de Pointes                 | ⚠️      | ⚠️    | ❌           | ⚠️         |
| Ventricular Fibrillation (VF)       | ✅      | ✅✅  | ❌           | ✅         |
| ST Elevation                        | ⚠️      | ❌    | ❌           | ✅         |
| ST Depression                       | ⚠️      | ❌    | ❌           | ✅         |
| Prolonged QT Interval               | ⚠️      | ❌    | ❌           | ✅         |
| Pulseless Electrical Activity (PEA) | ❌      | ❌    | ❌           | ❌         |
| Asystole                            | ❌      | ❌    | ❌           | ❌         |

**راهنما:**

- ✅✅ = پوشش عالی
- ✅ = موجود است
- ⚠️ = ممکن است موجود باشد (نیاز به بررسی دستی)
- ❌ = موجود نیست

---

## 💻 کد نمونه برای دانلود و استفاده

### نصب کتابخانه‌های لازم

```bash
pip install wfdb neurokit2 numpy matplotlib
```

### دانلود و تحلیل یک رکورد

```python
import wfdb
import neurokit2 as nk
import matplotlib.pyplot as plt

# دانلود رکورد 100 از MIT-BIH (شامل PVC)
record = wfdb.rdrecord('100', pn_dir='mitdb')
annotation = wfdb.rdann('100', 'atr', pn_dir='mitdb')

# استخراج سیگنال
ecg_signal = record.p_signal[:, 0]  # کانال اول
sampling_rate = record.fs

# پردازش با NeuroKit2
signals, info = nk.ecg_process(ecg_signal, sampling_rate=sampling_rate)

# نمایش
nk.ecg_plot(signals, sampling_rate=sampling_rate)
plt.show()

# چاپ آنوتیشن‌ها (نوع آریتمی)
print(f"Annotation symbols: {set(annotation.symbol)}")
print(f"Total beats: {len(annotation.symbol)}")
```

### دانلود چندین رکورد با آریتمی خاص

```python
import wfdb

# لیست رکوردهای MIT-BIH با آریتمی‌های خاص
records_with_afib = ['201', '203', '210', '217', '221']  # Atrial Fibrillation
records_with_vt = ['207', '214', '221', '233']  # Ventricular Tachycardia
records_with_pvc = ['100', '106', '119', '200', '203']  # PVC

# دانلود
for record_name in records_with_pvc:
    record = wfdb.rdrecord(record_name, pn_dir='mitdb')
    annotation = wfdb.rdann(record_name, 'atr', pn_dir='mitdb')
    print(f"Downloaded: {record_name}")
```

---

## 🔄 تبدیل WFDB به فرمت‌های دیگر

### تبدیل به CSV

```python
import wfdb
import pandas as pd

record = wfdb.rdrecord('100', pn_dir='mitdb')
df = pd.DataFrame(record.p_signal, columns=record.sig_name)
df['time'] = [i/record.fs for i in range(len(df))]
df.to_csv('ecg_100.csv', index=False)
```

### تبدیل به NumPy

```python
import wfdb
import numpy as np

record = wfdb.rdrecord('100', pn_dir='mitdb')
ecg_array = record.p_signal
np.save('ecg_100.npy', ecg_array)
```

---

## 📚 منابع اضافی

1. **PhysioNet Database List:** https://physionet.org/about/database/
2. **WFDB Python Tutorial:** https://wfdb.readthedocs.io/
3. **NeuroKit2 ECG Guide:** https://neuropsychology.github.io/NeuroKit/functions/ecg.html

---

## ✅ توصیه نهایی

**برای پروژه صابر:**

1. از **MIT-BIH Arrhythmia Database** شروع کنید (پوشش 80% آریتمی‌ها)
2. برای VT/VF از **CU Ventricular Tachyarrhythmia Database** استفاده کنید
3. برای AF از **Long Term AF Database** استفاده کنید
4. از کتابخانه `wfdb` برای خواندن فایل‌ها استفاده کنید (نیازی به .adicht نیست)
5. برای تحلیل از **NeuroKit2** استفاده کنید

**نکته:** فرمت WFDB استاندارد طلایی در تحقیقات پزشکی است و بهتر از .adicht برای پروژه شماست.
