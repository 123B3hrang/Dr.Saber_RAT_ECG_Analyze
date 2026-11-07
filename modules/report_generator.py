import os
import csv
import datetime
import numpy as np

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    Workbook = None


def export_to_csv(t, raw, filtered, peaks, r_analysis, filename=None):
    """
    Exports ECG signal, detected R-peaks, and beat intervals to CSV format.
    """
    if filename is None:
        os.makedirs("reports", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join("reports", f"rat_ecg_data_{timestamp}.csv")

    peak_set = set(peaks)
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["# Dr. Saber Rat ECG Analysis Tool - CSV Export"])
        writer.writerow([f"# Export Timestamp: {datetime.datetime.now().isoformat()}"])
        writer.writerow([f"# Heart Rate: {r_analysis.heart_rate} BPM | Mean RR: {r_analysis.rr_mean*1000:.1f} ms | CV: {r_analysis.rr_cv:.1f}%"])
        writer.writerow([])
        writer.writerow(["Time_Seconds", "Raw_Signal", "Filtered_Signal", "Is_R_Peak"])
        
        for i in range(len(t)):
            writer.writerow([
                f"{t[i]:.4f}",
                f"{raw[i]:.4f}",
                f"{filtered[i]:.4f}",
                1 if i in peak_set else 0
            ])
            
    return filename


def export_to_excel(entries, r_analysis, arrhythmia_results, filename=None, 
                    metadata=None, sqi_res=None, wave_res=None, hrv_res=None, edr_res=None):
    """
    Export comprehensive multi-sheet Excel report including:
    - Summary & Metadata
    - Beat-by-Beat Intervals
    - 25 Rat Arrhythmias Assessment
    - Advanced Research Suite (SQI, P-Q-R-S-T Waves, HRV, EDR)
    """
    if Workbook is None:
        return None, "openpyxl not installed. Run: uv pip install openpyxl"

    if filename is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        os.makedirs("reports", exist_ok=True)
        filename = os.path.join("reports", f"rat_ecg_comprehensive_report_{timestamp}.xlsx")

    wb = Workbook()
    
    # -------------------------------------------------------------
    # Sheet 1: Summary & Metadata
    # -------------------------------------------------------------
    ws_summary = wb.active
    ws_summary.title = "Summary & Metadata"
    
    cyan_font = Font(bold=True, color="0099FF", size=14)
    bold_font = Font(bold=True, size=11)
    red_font = Font(bold=True, color="CC0033")
    green_font = Font(bold=True, color="008844")
    
    ws_summary["A1"] = "DR. SABER RAT ECG ANALYSIS - CLINICAL & RESEARCH REPORT"
    ws_summary["A1"].font = Font(bold=True, color="003366", size=16)
    ws_summary["A2"] = f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws_summary["A3"] = "Target Species: Rattus norvegicus (Laboratory Rat)"
    
    # File Metadata
    ws_summary["A5"] = "RECORDING METADATA"
    ws_summary["A5"].font = bold_font
    if metadata:
        ws_summary["A6"] = "File Name:"
        ws_summary["B6"] = metadata.get("file_name", "N/A")
        ws_summary["A7"] = "File Size:"
        ws_summary["B7"] = f"{metadata.get('file_size_mb', 0)} MB"
        ws_summary["A8"] = "Active Channels:"
        ws_summary["B8"] = f"{metadata.get('n_channels', 1)} ({', '.join(metadata.get('channel_names', []))})"
        ws_summary["A9"] = "Sampling Frequency:"
        ws_summary["B9"] = f"{metadata.get('sampling_rate', 1000)} Hz"
        ws_summary["A10"] = "Total Duration:"
        ws_summary["B10"] = f"{metadata.get('duration_seconds', 0):.1f} s"
        ws_summary["A11"] = "Total Records:"
        ws_summary["B11"] = metadata.get("n_records", 1)
    else:
        ws_summary["A6"] = "Recording Info:"
        ws_summary["B6"] = "ADInstruments LabChart Stream"

    # Physiological Summary
    start_r = 13
    ws_summary[f"A{start_r}"] = "PHYSIOLOGICAL METRICS"
    ws_summary[f"A{start_r}"].font = bold_font
    ws_summary[f"A{start_r+1}"] = "Heart Rate (BPM):"
    ws_summary[f"B{start_r+1}"] = f"{r_analysis.heart_rate} BPM"
    ws_summary[f"B{start_r+1}"].font = cyan_font
    ws_summary[f"A{start_r+2}"] = "Mean RR Interval:"
    ws_summary[f"B{start_r+2}"] = f"{r_analysis.rr_mean*1000:.1f} ms"
    ws_summary[f"A{start_r+3}"] = "RR Std Deviation:"
    ws_summary[f"B{start_r+3}"] = f"{r_analysis.rr_std*1000:.1f} ms"
    ws_summary[f"A{start_r+4}"] = "Variability (CV%):"
    ws_summary[f"B{start_r+4}"] = f"{r_analysis.rr_cv:.1f}%"
    ws_summary[f"A{start_r+5}"] = "Rhythm Regularity:"
    ws_summary[f"B{start_r+5}"] = "Regular" if r_analysis.is_regular else "Irregular"
    ws_summary[f"A{start_r+6}"] = "Detected R-Peaks:"
    ws_summary[f"B{start_r+6}"] = len(r_analysis.peak_indices)
    
    ws_summary[f"A{start_r+8}"] = "Overall Severity Assessment:"
    ws_summary[f"B{start_r+8}"] = arrhythmia_results.severity
    ws_summary[f"B{start_r+8}"].font = red_font if arrhythmia_results.severity in ["Severe", "CRITICAL"] else green_font
    
    ws_summary[f"A{start_r+10}"] = "Detected Arrhythmias:"
    ws_summary[f"A{start_r+10}"].font = bold_font
    if arrhythmia_results.detected_arrhythmias:
        for idx, arr in enumerate(arrhythmia_results.detected_arrhythmias):
            ws_summary[f"A{start_r+11+idx}"] = f"  • {arr}"
    else:
        ws_summary[f"A{start_r+11}"] = "  • None (Normal Sinus Rhythm)"
        
    # Recommendations
    rec_start = start_r + 12 + max(len(arrhythmia_results.detected_arrhythmias), 1)
    ws_summary[f"A{rec_start}"] = "Recommendations:"
    ws_summary[f"A{rec_start}"].font = bold_font
    for j, rec in enumerate(arrhythmia_results.recommendations):
        ws_summary[f"A{rec_start+1+j}"] = f"  * {rec}"

    # -------------------------------------------------------------
    # Sheet 2: Beat-by-Beat Analysis
    # -------------------------------------------------------------
    ws_beats = wb.create_sheet(title="Beat-by-Beat")
    ws_beats.append(["Beat #", "Peak Sample Index", "Amplitude", "RR Interval (ms)", "Instant HR (BPM)"])
    for col in ["A", "B", "C", "D", "E"]:
        ws_beats[f"{col}1"].font = bold_font

    for i in range(len(r_analysis.rr_intervals)):
        peak_idx = int(r_analysis.peak_indices[i])
        amp = float(r_analysis.peak_amplitudes[i])
        rr_ms = float(r_analysis.rr_intervals[i] * 1000.0)
        inst_hr = int(60.0 / r_analysis.rr_intervals[i]) if r_analysis.rr_intervals[i] > 0 else 0
        ws_beats.append([i + 1, peak_idx, round(amp, 3), round(rr_ms, 1), inst_hr])

    # -------------------------------------------------------------
    # Sheet 3: Arrhythmias Matrix
    # -------------------------------------------------------------
    ws_arr = wb.create_sheet(title="Arrhythmias Matrix")
    ws_arr.append(["Arrhythmia Name", "Status", "Severity", "Physiological Criteria", "Clinical Reasoning / Details"])
    for col in ["A", "B", "C", "D", "E"]:
        ws_arr[f"{col}1"].font = bold_font

    for arr_name, details in arrhythmia_results.arrhythmia_details.items():
        is_det = arr_name in arrhythmia_results.detected_arrhythmias
        ws_arr.append([
            arr_name,
            "DETECTED" if is_det else "Normal",
            details.get("severity", "-"),
            details.get("criteria", "-"),
            details.get("details", details.get("reason", "-"))
        ])

    # -------------------------------------------------------------
    # Sheet 4: Advanced Research Suite (SQI, Waves, HRV, EDR)
    # -------------------------------------------------------------
    ws_res = wb.create_sheet(title="Advanced Research Suite")
    ws_res.append(["Metric Category", "Parameter", "Measured Value", "Units", "Normal Reference (Rat)"])
    for col in ["A", "B", "C", "D", "E"]:
        ws_res[f"{col}1"].font = bold_font

    if sqi_res:
        ws_res.append(["Signal Quality (SQI)", "Overall Score", sqi_res.overall_score, "%", ">= 70.0%"])
        ws_res.append(["Signal Quality (SQI)", "Quality Grade", sqi_res.quality_grade, "Category", "Good / Excellent"])
        ws_res.append(["Signal Quality (SQI)", "Skewness SQI (sSQI)", sqi_res.skewness_sqi, "-", "> 0.5"])
        ws_res.append(["Signal Quality (SQI)", "Kurtosis SQI (kSQI)", sqi_res.kurtosis_sqi, "-", "> 5.0"])
        ws_res.append(["Signal Quality (SQI)", "Relative Power SQI (pSQI)", sqi_res.relative_power_sqi, "Ratio", "> 0.40"])

    if wave_res:
        ws_res.append(["Wave Delineation", "PR Interval", wave_res.pr_interval_ms, "ms", "35 - 55 ms"])
        ws_res.append(["Wave Delineation", "QRS Duration", wave_res.qrs_duration_ms, "ms", "10 - 25 ms"])
        ws_res.append(["Wave Delineation", "QT Interval", wave_res.qt_interval_ms, "ms", "60 - 90 ms"])
        ws_res.append(["Wave Delineation", "QTc (Bazett-Rat)", wave_res.qtc_interval_ms, "ms", "60 - 95 ms"])
        ws_res.append(["Wave Delineation", "ST Segment Shift", wave_res.st_segment_mv, "mV", "-0.05 to +0.05 mV"])
        ws_res.append(["Wave Delineation", "P-wave Amplitude", wave_res.p_amplitude_mv, "mV", "0.05 - 0.20 mV"])
        ws_res.append(["Wave Delineation", "R-wave Amplitude", wave_res.r_amplitude_mv, "mV", "0.8 - 2.5 mV"])
        ws_res.append(["Wave Delineation", "T-wave Amplitude", wave_res.t_amplitude_mv, "mV", "0.1 - 0.4 mV"])

    if hrv_res:
        ws_res.append(["Heart Rate Variability", "Mean RR", hrv_res.mean_rr_ms, "ms", "120 - 240 ms"])
        ws_res.append(["Heart Rate Variability", "SDNN", hrv_res.sdnn_ms, "ms", "5 - 20 ms"])
        ws_res.append(["Heart Rate Variability", "RMSSD", hrv_res.rmssd_ms, "ms", "2 - 15 ms"])
        ws_res.append(["Heart Rate Variability", "pNN10", hrv_res.pnn10_pct, "%", "Variable"])
        ws_res.append(["Heart Rate Variability", "LF Power (0.2-0.75Hz)", hrv_res.lf_power, "ms^2", "Sympathetic"])
        ws_res.append(["Heart Rate Variability", "HF Power (0.75-3.0Hz)", hrv_res.hf_power, "ms^2", "Vagal / Parasympathetic"])
        ws_res.append(["Heart Rate Variability", "LF/HF Ratio", hrv_res.lf_hf_ratio, "Ratio", "0.2 - 2.5"])

    if edr_res:
        ws_res.append(["ECG-Derived Respiration", "Respiration Rate", edr_res.respiration_rate_brpm, "BrPM", "70 - 120 BrPM"])
        ws_res.append(["ECG-Derived Respiration", "Respiratory Rhythm", "Normal" if edr_res.is_normal else "Abnormal", "-", "Normal"])

    # Auto-adjust column widths
    for sheet in wb.worksheets:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

    wb.save(filename)
    return filename
