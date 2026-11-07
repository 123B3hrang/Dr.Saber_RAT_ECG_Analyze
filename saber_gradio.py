"""
Saber Rat ECG Analysis Tool - Advanced Research & Diagnostics Suite (Gradio Web/Desktop)
========================================================================================
Runs 100% offline with zero external network dependencies.
Integrates Phases 7 to 11:
- Multi-Channel & Multi-Record support
- Advanced Filtering & Metadata
- Signal Quality (SQI)
- Wave Delineation (P, Q, R, S, T)
- Rat HRV (Time & Frequency Domain)
- ECG-Derived Respiration (EDR)
- Excel & CSV Exports
"""

import os
import sys
import tempfile
import numpy as np
import pandas as pd
import gradio as gr
from scipy.signal import butter, filtfilt, find_peaks, iirnotch

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
if WORKSPACE_DIR not in sys.path:
    sys.path.insert(0, WORKSPACE_DIR)

from modules.data_loader import DataLoader
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.report_generator import export_to_excel, export_to_csv
from modules.advanced_research import (
    SignalQualityAssessor,
    WaveDelineator,
    HRVAnalyzer,
    EDRExtractor
)

loader = DataLoader()


def analyze_pipeline(file_path, channel_idx=0, record_idx=1, lowcut=0.5, highcut=40.0, apply_notch=True):
    if not file_path or not os.path.exists(file_path):
        return (
            "هیچ فایلی انتخاب نشده است.", "--", "--", "--", "--", "--",
            None, None, None, None, None, None, None
        )

    file_obj, is_mock = loader.load_file(file_path)
    metadata = loader.get_metadata(file_obj, file_path)
    t, raw, fs, ch_name, units = loader.get_channel_data(file_obj, int(channel_idx), int(record_idx))

    # Bandpass filter
    nyquist = 0.5 * fs
    low = max(0.001, lowcut / nyquist)
    high = min(0.99, highcut / nyquist)
    if low >= high:
        low, high = 0.01, 0.8
    b, a = butter(2, [low, high], btype='band')
    filtered = filtfilt(b, a, raw)

    if apply_notch and fs > 100.0:
        try:
            b_notch, a_notch = iirnotch(50.0, Q=30.0, fs=fs)
            filtered = filtfilt(b_notch, a_notch, filtered)
        except Exception:
            pass

    # R-Peak detection
    min_distance = max(int(fs * 0.06), 1)
    prominence = float(filtered.max() - filtered.min()) * 0.3
    peaks, _ = find_peaks(filtered, distance=min_distance, prominence=prominence)

    # Core Analysis
    analyzer = ECGAnalyzer(fs)
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    # 25 Arrhythmias
    detector = RatArrhythmiaDetector(fs)
    arr_result = detector.detect_all(r_analysis, filtered)

    # Phase 11 Advanced Research Suite
    sqi_res = SignalQualityAssessor(fs).assess_quality(raw, filtered, peaks)
    wave_res = WaveDelineator(fs).delineate(filtered, peaks)
    hrv_res = HRVAnalyzer(fs).analyze(peaks)
    edr_res = EDRExtractor(fs).extract_edr(filtered, peaks)

    # Summary Text
    summary_text = f"""
    ### 🔬 شناسنامه و خلاصه وضعیت سیگنال الکتروکاردیوگرام
    - **فایل منبع:** `{metadata['file_name']}` ({'داده‌های فیزیولوژیک واقعی LabChart' if not is_mock else 'حالت شبیه‌ساز'})
    - **کانال فعال:** `#{int(channel_idx)+1}: {ch_name}` ({units}) | **شماره رکورد:** `{record_idx}`
    - **نرخ نمونه‌برداری:** `{fs:.0f} Hz` | **مدت زمان:** `{t[-1]:.1f} ثانیه` | **کل ضربان‌ها:** `{len(peaks):,}`
    - **سطح کیفیت سیگنال (SQI):** `{sqi_res.overall_score}% ({sqi_res.quality_grade})`
    - **وضعیت ریتم قلب:** `{'منظم (Regular)' if r_analysis.is_regular else 'نامنظم (Irregular)'}`
    """

    hr_val = f"{r_analysis.heart_rate} BPM"
    rr_mean_val = f"{r_analysis.rr_mean * 1000:.1f} ms"
    rr_cv_val = f"{r_analysis.rr_cv:.1f} %"
    severity_val = arr_result.severity
    sqi_val = f"{sqi_res.overall_score}% ({sqi_res.quality_grade})"

    # 1. Primary Waveform Data (First 10s)
    mask = t <= min(10.0, t[-1])
    df_wave = pd.DataFrame({
        "زمان (ثانیه)": t[mask],
        "سیگنال فیلتر شده": filtered[mask],
    })

    # 2. Arrhythmia Table
    table_rows = []
    for arr_name, details in arr_result.arrhythmia_details.items():
        is_det = arr_name in arr_result.detected_arrhythmias
        table_rows.append([
            arr_name,
            "🔴 مثبت (تشخیص داده شد)" if is_det else "🟢 منفی (سالم)",
            details.get('severity', '-'),
            details.get('criteria', '-'),
            details.get('details', details.get('reason', '-'))
        ])
    df_arr = pd.DataFrame(table_rows, columns=["نوع آریتمی", "وضعیت", "شدت", "معیار فیزیولوژیک", "توضیحات"]).sort_values(
        by="وضعیت", ascending=False
    )

    # 3. Wave Delineation DataFrame
    df_delineation = pd.DataFrame([
        ["فاصله PR (PR Interval)", f"{wave_res.pr_interval_ms} ms", "35 - 55 ms", "نرمال" if 35 <= wave_res.pr_interval_ms <= 55 else "غیرعادی"],
        ["مدت زمان QRS (QRS Duration)", f"{wave_res.qrs_duration_ms} ms", "10 - 25 ms", "نرمال" if 10 <= wave_res.qrs_duration_ms <= 25 else "عریض/غیرعادی"],
        ["فاصله QT (QT Interval)", f"{wave_res.qt_interval_ms} ms", "60 - 90 ms", "نرمال"],
        ["فاصله تصحیح‌شده QTc (Bazett-Rat)", f"{wave_res.qtc_interval_ms} ms", "60 - 95 ms", "کالیبره اختصاصی رت"],
        ["جابجایی قطعه ST (ST Segment)", f"{wave_res.st_segment_mv:+.3f} mV", "-0.05 تا +0.05 mV", "بررسی ایسکمی"],
        ["دامنه موج R", f"{wave_res.r_amplitude_mv:.2f} {units}", "0.8 - 2.5 mV", "مورفولوژی سالم"],
    ], columns=["پارامتر مورفولوژیک", "مقدار اندازه‌گیری‌شده", "بازه نرمال رت", "وضعیت"])

    # Representative Beat Waveform Plot
    df_avg_beat = pd.DataFrame({
        "زمان از قله R (میلی‌ثانیه)": wave_res.representative_beat_t,
        "دامنه پتانسیل متوسط": wave_res.representative_beat_v,
    })

    # 4. HRV Metrics Table & Spectrum
    df_hrv = pd.DataFrame([
        ["Mean RR (میانگین فواصل ضربان)", f"{hrv_res.mean_rr_ms} ms", "حوزه زمان"],
        ["SDNN (انحراف معیار فواصل)", f"{hrv_res.sdnn_ms} ms", "تغییرپذیری کلی ریتم"],
        ["RMSSD (شاخص فعالیت واگال)", f"{hrv_res.rmssd_ms} ms", "تعدیل پاراسمپاتیک"],
        ["pNN10 (ضربان‌های با اختلاف >10ms)", f"{hrv_res.pnn10_pct} %", "اختصاصی رت"],
        ["توان فرکانس پایین LF (0.2-0.75Hz)", f"{hrv_res.lf_power:.1f} ms²", "سمپاتیک + پاراسمپاتیک"],
        ["توان فرکانس بالا HF (0.75-3.0Hz)", f"{hrv_res.hf_power:.1f} ms²", "فعالیت عصب واگ"],
        ["نسبت تعادل خودکار LF/HF Ratio", f"{hrv_res.lf_hf_ratio:.2f}", "تعادل سمپاتو-واگال"],
    ], columns=["شاخص تغییرپذیری (HRV)", "مقدار محاسبه‌شده", "تفسیر فیزیولوژیک"])

    df_hrv_psd = pd.DataFrame({
        "فرکانس (Hz)": hrv_res.freq_axis,
        "چگالی توان طیفی (ms²/Hz)": hrv_res.psd_curve
    })

    # 5. EDR Respiration Waveform
    df_edr = pd.DataFrame({
        "زمان (ثانیه)": edr_res.respiration_time,
        "موج تنفسی استخراج‌شده (EDR)": edr_res.respiration_signal
    })

    # Generate Exports
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    excel_path = os.path.join(tempfile.gettempdir(), f"Saber_ECG_FullReport_{base_name}.xlsx")
    export_to_excel(None, r_analysis, arr_result, excel_path, metadata, sqi_res, wave_res, hrv_res, edr_res)

    csv_path = os.path.join(tempfile.gettempdir(), f"Saber_ECG_Data_{base_name}.csv")
    export_to_csv(t[:5000], raw[:5000], filtered[:5000], peaks[peaks < 5000], r_analysis, csv_path)

    return (
        summary_text, hr_val, rr_mean_val, rr_cv_val, severity_val, sqi_val,
        df_wave, df_arr, df_delineation, df_avg_beat, df_hrv, df_hrv_psd, df_edr,
        excel_path, csv_path
    )


# =====================================================================
# UI LAYOUT (Gradio)
# =====================================================================
with gr.Blocks(title="Dr. Saber - ایستگاه جامع تحقیقات و تحلیل ECG موش صحرایی") as app:
    gr.Markdown("""
    # 🫀 سامانه تخصصی تحقیقات پیشرفته و تحلیل الکتروکاردیوگرام موش صحرایی (Dr. Saber)
    **ایستگاه کاری جامع دسکتاپ و وب - پشتیبانی کامل از فازهای ۷ تا ۱۱ (Multi-Channel, Multi-Record, SQI, Delineation, HRV, EDR)**
    """)

    with gr.Row():
        with gr.Column(scale=1):
            file_input = gr.File(label="آپلود یا انتخاب فایل ADInstruments LabChart (.adicht)", file_types=[".adicht"])
            sample_dropdown = gr.Dropdown(
                label="انتخاب فایل نمونه آزمایشگاهی:",
                choices=[
                    "Sample/sample 4.adicht",
                    "Sample/Sample 2.adicht",
                    "Sample/sample 3.adicht",
                    "Sample/Sample.adicht"
                ],
                value="Sample/sample 4.adicht"
            )
            with gr.Row():
                ch_select = gr.Dropdown(label="انتخاب کانال (Channel):", choices=["0", "1", "2"], value="0")
                rec_select = gr.Dropdown(label="انتخاب رکورد (Record):", choices=["1", "2", "3"], value="1")

            with gr.Accordion("⚙️ تنظیمات فیلترهای پیشرفته دیجیتال", open=False):
                low_cut = gr.Slider(0.1, 2.0, value=0.5, step=0.1, label="فرکانس قطع پایین (Lowcut Hz)")
                high_cut = gr.Slider(20.0, 100.0, value=40.0, step=5.0, label="فرکانس قطع بالا (Highcut Hz)")
                notch_toggle = gr.Checkbox(value=True, label="اعمال فیلتر ناچ برق شهر (Notch 50Hz)")

            analyze_btn = gr.Button("🚀 اجرای تحلیل جامع و پژوهشی سیگنال", variant="primary", size="lg")
            
            with gr.Row():
                export_excel_file = gr.File(label="📥 دانلود گزارش اکسل (4 برگه کامل)", interactive=False)
                export_csv_file = gr.File(label="📥 دانلود داده‌های خام (CSV)", interactive=False)

        with gr.Column(scale=2):
            summary_markdown = gr.Markdown("برای شروع، فایل مورد نظر را تعیین کرده و روی **اجرای تحلیل جامع** کلیک کنید.")
            with gr.Row():
                hr_card = gr.Textbox(label="ضربان قلب موش (BPM)", value="--", interactive=False)
                rr_mean_card = gr.Textbox(label="میانگین فواصل RR", value="--", interactive=False)
                rr_cv_card = gr.Textbox(label="تغییرپذیری ضربان (CV%)", value="--", interactive=False)
                severity_card = gr.Textbox(label="ارزیابی بالینی (Severity)", value="--", interactive=False)
                sqi_card = gr.Textbox(label="کیفیت سیگنال (SQI)", value="--", interactive=False)

    with gr.Tabs():
        with gr.Tab("📈 نمای سیگنال الکتروکاردیوگرام (ECG Waveform)"):
            waveform_plot = gr.LinePlot(
                x="زمان (ثانیه)",
                y="سیگنال فیلتر شده",
                title="نمای بزرگنمایی ۱۰ ثانیه اول با فیلتراسیون دیجیتال و حذف نویز",
                height=380
            )

        with gr.Tab("📋 جدول ماتریس ۲۵ آریتمی قلبی موش صحرایی"):
            arrhythmia_table = gr.Dataframe(
                headers=["نوع آریتمی", "وضعیت", "شدت", "معیار فیزیولوژیک", "توضیحات"],
                datatype=["str", "str", "str", "str", "str"],
                interactive=False,
                wrap=True
            )

        with gr.Tab("🔬 تفکیک امواج P-Q-R-S-T و فواصل بالینی"):
            with gr.Row():
                with gr.Column(scale=1):
                    delineation_table = gr.Dataframe(
                        headers=["پارامتر مورفولوژیک", "مقدار اندازه‌گیری‌شده", "بازه نرمال رت", "وضعیت"],
                        datatype=["str", "str", "str", "str"],
                        interactive=False
                    )
                with gr.Column(scale=1):
                    avg_beat_plot = gr.LinePlot(
                        x="زمان از قله R (میلی‌ثانیه)",
                        y="دامنه پتانسیل متوسط",
                        title="مورفولوژی میانگین ضربان‌های همگام‌شده (Representative Beat)",
                        height=350
                    )

        with gr.Tab("📊 تحلیل تغییرپذیری ضربان قلب (HRV)"):
            with gr.Row():
                with gr.Column(scale=1):
                    hrv_table = gr.Dataframe(
                        headers=["شاخص تغییرپذیری (HRV)", "مقدار محاسبه‌شده", "تفسیر فیزیولوژیک"],
                        datatype=["str", "str", "str"],
                        interactive=False
                    )
                with gr.Column(scale=1):
                    hrv_psd_plot = gr.LinePlot(
                        x="فرکانس (Hz)",
                        y="چگالی توان طیفی (ms²/Hz)",
                        title="طیف چگالی توان HRV موش صحرایی (Welch PSD: LF vs HF)",
                        height=350
                    )

        with gr.Tab("🫁 تنفس استخراج‌شده از قلب (EDR)"):
            edr_plot = gr.LinePlot(
                x="زمان (ثانیه)",
                y="موج تنفسی استخراج‌شده (EDR)",
                title="موج تنفس فیزیولوژیک سینه‌ای موش صحرایی (برگرفته از مدولاسیون دامنه R)",
                height=350
            )

    def run_full_analysis(uploaded, sample_p, ch, rec, low, high, notch):
        target = uploaded.name if uploaded else sample_p
        return analyze_pipeline(target, ch, rec, low, high, notch)

    analyze_btn.click(
        fn=run_full_analysis,
        inputs=[file_input, sample_dropdown, ch_select, rec_select, low_cut, high_cut, notch_toggle],
        outputs=[
            summary_markdown, hr_card, rr_mean_card, rr_cv_card, severity_card, sqi_card,
            waveform_plot, arrhythmia_table, delineation_table, avg_beat_plot,
            hrv_table, hrv_psd_plot, edr_plot,
            export_excel_file, export_csv_file
        ]
    )

if __name__ == "__main__":
    print("Launching Dr. Saber Advanced ECG Workstation on http://127.0.0.1:7860 ...")
    app.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
