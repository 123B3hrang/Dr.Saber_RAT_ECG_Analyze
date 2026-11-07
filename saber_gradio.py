"""
Saber Rat ECG Analysis Tool - Standalone Offline Web/Desktop GUI (Gradio)
========================================================================
Runs 100% offline without requiring internet or PyPI downloads.
Powered by Gradio + SciPy + Pandas + ADI Reader.
"""

import os
import sys
import tempfile
import numpy as np
import pandas as pd
import gradio as gr
from scipy.signal import butter, filtfilt, find_peaks

# Ensure workspace modules can be imported
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
if WORKSPACE_DIR not in sys.path:
    sys.path.insert(0, WORKSPACE_DIR)

from modules.data_loader import DataLoader
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.report_generator import export_to_excel

# Initialize DataLoader
loader = DataLoader()

def process_ecg(file_path):
    """Core processing pipeline for rat ECG signal."""
    if not file_path or not os.path.exists(file_path):
        return "هیچ فایلی انتخاب نشده است.", None, None, None, None, None

    # Load file
    file_obj, is_mock = loader.load_file(file_path)
    t, raw, fs, ch_name, units = loader.get_channel_data(file_obj)

    # Bandpass filter (0.5 Hz - 40 Hz)
    nyquist = 0.5 * fs
    low = 0.5 / nyquist
    high = min(40.0 / nyquist, 0.99)
    b, a = butter(2, [low, high], btype='band')
    filtered = filtfilt(b, a, raw)

    # Adaptive R-Peak Detection
    min_distance = max(int(fs * 0.06), 1)
    signal_range = float(filtered.max() - filtered.min())
    prominence = signal_range * 0.3
    peaks, _ = find_peaks(filtered, distance=min_distance, prominence=prominence)

    # Detailed Analysis
    analyzer = ECGAnalyzer(fs)
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    # 25 Rat Arrhythmias Detection
    detector = RatArrhythmiaDetector(fs)
    arr_result = detector.detect_all(r_analysis, filtered)

    # Prepare Metrics Summary
    summary_text = f"""
    ### 📊 وضعیت سیگنال و تحلیل فیزیولوژیک
    - **فایل ورودی:** `{os.path.basename(file_path)}` {'(حالت شبیه‌سازی / Mock)' if is_mock else '(داده‌های واقعی آزمایشگاهی)'}
    - **کانال:** `{ch_name}` | **نرخ نمونه‌برداری:** `{fs:.0f} Hz` | **مدت زمان:** `{t[-1]:.1f} ثانیه`
    - **تعداد کل پیک‌های R شناسایی‌شده:** `{len(peaks):,}`
    - **وضعیت ریتم:** `{'منظم (Regular)' if r_analysis.is_regular else 'نامنظم (Irregular)'}`
    - **سطح وخامت (Severity):** `{arr_result.severity}`
    """

    hr_val = f"{r_analysis.heart_rate} BPM"
    rr_mean_val = f"{r_analysis.rr_mean * 1000:.1f} ms"
    rr_cv_val = f"{r_analysis.rr_cv:.1f} %"
    severity_val = arr_result.severity

    # Prepare Arrhythmia Table
    table_rows = []
    for arr_name, details in arr_result.arrhythmia_details.items():
        is_det = arr_name in arr_result.detected_arrhythmias
        status_icon = "🔴 مثبت (تشخیص داده شد)" if is_det else "🟢 منفی (سالم)"
        table_rows.append([
            arr_name,
            status_icon,
            details.get('severity', '-'),
            details.get('criteria', '-'),
            details.get('details', details.get('reason', '-'))
        ])

    df_arr = pd.DataFrame(table_rows, columns=["نوع آریتمی", "وضعیت", "شدت", "معیار فیزیولوژیک", "توضیحات"]).sort_values(
        by="وضعیت", ascending=False
    )

    # Downsample waveform for smooth, blazingly fast interactive visualization (first 10 seconds or up to 4000 points)
    plot_duration = min(10.0, t[-1])
    mask = t <= plot_duration
    t_plot = t[mask]
    raw_plot = raw[mask]
    filt_plot = filtered[mask]
    peaks_plot = [p for p in peaks if p < len(t_plot)]

    # Create DataFrame for plotting
    df_plot = pd.DataFrame({
        "زمان (ثانیه)": t_plot,
        "سیگنال فیلتر شده (میکروولت/میلی‌ولت)": filt_plot,
    })

    # Generate Excel Report
    report_filename = os.path.join(tempfile.gettempdir(), f"Saber_ECG_Report_{os.path.splitext(os.path.basename(file_path))[0]}.xlsx")
    try:
        export_to_excel(file_path, r_analysis, arr_result, report_filename)
    except Exception as e:
        print(f"Excel export error: {e}")
        report_filename = None

    return summary_text, hr_val, rr_mean_val, rr_cv_val, severity_val, df_arr, df_plot, report_filename


# =====================================================================
# UI LAYOUT
# =====================================================================
custom_css = """
body { background-color: #0f172a; color: #f8fafc; font-family: 'Segoe UI', Tahoma, sans-serif; }
.gradio-container { max-width: 1400px !important; margin: 0 auto; }
.metric-box { text-align: center; border-radius: 8px; padding: 10px; background: #1e293b; border: 1px solid #334155; }
"""

with gr.Blocks(title="Dr. Saber - سامانه تحلیل تخصصی ECG موش صحرایی") as app:
    gr.Markdown("""
    # 🫀 سامانه تخصصی مانیتورینگ و آنالیز ECG موش صحرایی (Dr. Saber)
    **نسخه مستقل و آفلاین (Standalone Offline Edition) - اختصاصی آزمایشگاه فیزیولوژی**
    """)

    with gr.Row():
        with gr.Column(scale=1):
            file_input = gr.File(label="آپلود یا انتخاب فایل ADI LabChart (.adicht)", file_types=[".adicht"])
            sample_dropdown = gr.Dropdown(
                label="یا انتخاب فایل نمونه آزمایشگاهی آماده:",
                choices=[
                    "Sample/Sample 2.adicht",
                    "Sample/sample 3.adicht",
                    "Sample/sample 4.adicht",
                    "Sample/Sample.adicht"
                ],
                value="Sample/Sample 2.adicht"
            )
            analyze_btn = gr.Button("🚀 شروع آنالیز تخصصی سیگنال", variant="primary", size="lg")
            export_file = gr.File(label="📥 دانلود گزارش اکسل جامع (3 Sheets)", interactive=False)

        with gr.Column(scale=2):
            summary_markdown = gr.Markdown("برای مشاهده نتایج، یک فایل انتخاب کرده و روی **شروع آنالیز** کلیک کنید.")
            with gr.Row():
                hr_card = gr.Textbox(label="ضربان قلب (Heart Rate)", value="--", interactive=False)
                rr_mean_card = gr.Textbox(label="میانگین فواصل RR", value="--", interactive=False)
                rr_cv_card = gr.Textbox(label="تغییرپذیری ضربان (CV%)", value="--", interactive=False)
                severity_card = gr.Textbox(label="ارزیابی وضعیت (Severity)", value="--", interactive=False)

    with gr.Tab("📈 نمایش سیگنال و امواج الکتروکاردیوگرام"):
        waveform_plot = gr.LinePlot(
            x="زمان (ثانیه)",
            y="سیگنال فیلتر شده (میکروولت/میلی‌ولت)",
            title="نمای بزرگنمایی ۱۰ ثانیه اول سیگنال فیلترشده با حذف نویز",
            tooltip=["زمان (ثانیه)", "سیگنال فیلتر شده (میکروولت/میلی‌ولت)"],
            height=400
        )

    with gr.Tab("📋 جدول ۲۵ آریتمی قلبی موش صحرایی (Rat Arrhythmias)"):
        arrhythmia_table = gr.Dataframe(
            headers=["نوع آریتمی", "وضعیت", "شدت", "معیار فیزیولوژیک", "توضیحات"],
            datatype=["str", "str", "str", "str", "str"],
            interactive=False,
            wrap=True
        )

    def on_sample_change(choice):
        return choice

    def run_analysis(uploaded_file, sample_path):
        target = uploaded_file.name if uploaded_file else sample_path
        res = process_ecg(target)
        # res: summary_text, hr_val, rr_mean_val, rr_cv_val, severity_val, df_arr, df_plot, report_filename
        return res[0], res[1], res[2], res[3], res[4], res[5], res[6], res[7]

    analyze_btn.click(
        fn=run_analysis,
        inputs=[file_input, sample_dropdown],
        outputs=[summary_markdown, hr_card, rr_mean_card, rr_cv_card, severity_card, arrhythmia_table, waveform_plot, export_file]
    )

if __name__ == "__main__":
    print("Launching Dr. Saber ECG Tool on http://127.0.0.1:7860 ...")
    app.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
