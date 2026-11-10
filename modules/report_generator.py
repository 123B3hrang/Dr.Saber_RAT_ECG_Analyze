"""
Report Generator Module for Saber Rat ECG
Generates comprehensive multi-sheet Excel reports and CSV exports.
Enhanced with Arrhythmia Burden Suite, Lambeth Conventions II (Curtis-Walker),
and Scientific References Bibliography.
"""

import os
import csv
import datetime
from typing import List, Dict, Optional

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    Workbook = None

from modules.scientific_references import SCIENTIFIC_PAPERS
from modules.storage_paths import get_reports_dir, get_exports_dir


def export_to_csv(t, raw, filtered, peaks, filename=None):
    """Export time and waveform series to CSV format in Documents/Dakhm3/DrSaberECG/Exports/."""
    if filename is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        export_dir = get_exports_dir()
        filename = str(export_dir / f"rat_ecg_raw_export_{timestamp}.csv")
        
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Time (s)", "Raw Voltage (uV)", "Filtered Voltage (uV)", "Is R-Peak"])
        peak_set = set(peaks)
        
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
    - Sheet 1: Executive Summary & Metadata
    - Sheet 2: Beat-by-Beat Intervals
    - Sheet 3: Arrhythmias Matrix & Burden Suite (Lambeth Conventions II)
    - Sheet 4: Advanced Research Suite (SQI, P-Q-R-S-T Waves, HRV, EDR)
    - Sheet 5: Scientific Bibliography (50+ Peer-Reviewed References)
    """
    if Workbook is None:
        return None, "openpyxl not installed. Run: uv pip install openpyxl"

    if filename is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        reports_dir = get_reports_dir()
        filename = str(reports_dir / f"rat_ecg_comprehensive_report_{timestamp}.xlsx")

    wb = Workbook()
    
    # Fonts and styles
    title_font = Font(bold=True, color="003366", size=15)
    bold_font = Font(bold=True, size=11)
    cyan_font = Font(bold=True, color="0099FF", size=13)
    red_font = Font(bold=True, color="CC0033")
    orange_font = Font(bold=True, color="DD6600")
    green_font = Font(bold=True, color="008844")
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    # -------------------------------------------------------------
    # Sheet 1: Summary & Metadata
    # -------------------------------------------------------------
    ws_summary = wb.active
    ws_summary.title = "Executive Summary"
    
    ws_summary["A1"] = "DR. SABER RAT ECG ANALYSIS - CLINICAL & RESEARCH REPORT"
    ws_summary["A1"].font = title_font
    ws_summary["A2"] = f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws_summary["A3"] = "Target Species: Rattus norvegicus (Laboratory Rat) • Einthoven Lead II Subcutaneous"
    
    # File Metadata
    ws_summary["A5"] = "RECORDING METADATA"
    ws_summary["A5"].font = bold_font
    if metadata:
        ws_summary["A6"] = "File Name:"
        ws_summary["B6"] = metadata.get("file_name", "N/A")
        ws_summary["A7"] = "File Size:"
        ws_summary["B7"] = f"{metadata.get('file_size_mb', 0)} MB"
        ws_summary["A8"] = "Active Channel:"
        ch_info = metadata.get("channels_info", [{}])[0] if metadata.get("channels_info") else {}
        ws_summary["B8"] = f"{ch_info.get('name', 'ECG')} ({ch_info.get('units', 'uV')})"
        ws_summary["A9"] = "Sampling Frequency:"
        ws_summary["B9"] = f"{metadata.get('sampling_rate', 1000.0)} Hz"
        ws_summary["A10"] = "Total Recording Duration:"
        dur = metadata.get("duration_seconds", 0.0)
        ws_summary["B10"] = f"{dur:.1f} s ({dur/60.0:.2f} min)"
        ws_summary["A11"] = "Total Available Records:"
        ws_summary["B11"] = metadata.get("n_records", 1)
        start_r = 13
    else:
        start_r = 6
        
    # Analysis Summary
    ws_summary[f"A{start_r}"] = "CARDIAC ELECTROPHYSIOLOGY SUMMARY"
    ws_summary[f"A{start_r}"].font = bold_font
    ws_summary[f"A{start_r+1}"] = "Mean Heart Rate (BPM):"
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
    
    # Curtis & Walker Lambeth Score
    ws_summary[f"A{start_r+7}"] = "Lambeth Arrhythmia Score (Curtis & Walker):"
    ws_summary[f"B{start_r+7}"] = f"{arrhythmia_results.curtis_walker_score} / 6 ({arrhythmia_results.curtis_walker_desc})"
    ws_summary[f"B{start_r+7}"].font = bold_font
    
    ws_summary[f"A{start_r+8}"] = "Overall Severity Assessment:"
    ws_summary[f"B{start_r+8}"] = arrhythmia_results.severity
    ws_summary[f"B{start_r+8}"].font = red_font if arrhythmia_results.severity in ["Severe", "CRITICAL"] else green_font
    
    ws_summary[f"A{start_r+10}"] = "Confirmed Arrhythmias (Passes K>=3 Noise Gate):"
    ws_summary[f"A{start_r+10}"].font = bold_font
    if arrhythmia_results.detected_arrhythmias:
        for idx, arr in enumerate(arrhythmia_results.detected_arrhythmias):
            ws_summary[f"A{start_r+11+idx}"] = f"  • [CONFIRMED] {arr}"
            ws_summary[f"A{start_r+11+idx}"].font = red_font
    else:
        ws_summary[f"A{start_r+11}"] = "  • None (Normal Sinus Rhythm)"
        ws_summary[f"A{start_r+11}"].font = green_font
        
    sus_start = start_r + 12 + max(len(arrhythmia_results.detected_arrhythmias), 1)
    if hasattr(arrhythmia_results, 'suspected_arrhythmias') and arrhythmia_results.suspected_arrhythmias:
        ws_summary[f"A{sus_start}"] = "Suspected / Transient Findings (Isolated events < 3):"
        ws_summary[f"A{sus_start}"].font = bold_font
        for s_idx, s_arr in enumerate(arrhythmia_results.suspected_arrhythmias):
            ws_summary[f"A{sus_start+1+s_idx}"] = f"  • [SUSPECTED] {s_arr} (Transient artifact or twitch)"
            ws_summary[f"A{sus_start+1+s_idx}"].font = orange_font
        rec_start = sus_start + 2 + len(arrhythmia_results.suspected_arrhythmias)
    else:
        rec_start = sus_start
        
    # Recommendations
    ws_summary[f"A{rec_start}"] = "Experimental & Clinical Recommendations:"
    ws_summary[f"A{rec_start}"].font = bold_font
    for j, rec in enumerate(arrhythmia_results.recommendations):
        ws_summary[f"A{rec_start+1+j}"] = f"  * {rec}"

    # -------------------------------------------------------------
    # Sheet 2: Beat-by-Beat Analysis
    # -------------------------------------------------------------
    ws_beats = wb.create_sheet(title="Beat-by-Beat")
    beat_headers = ["Beat #", "Peak Sample Index", "Time (s)", "Amplitude (uV)", "RR Interval (ms)", "Instant HR (BPM)"]
    ws_beats.append(beat_headers)
    for col_idx in range(1, len(beat_headers) + 1):
        cell = ws_beats.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    fs_val = metadata.get("sampling_rate", 1000.0) if metadata else 1000.0
    for i in range(len(r_analysis.rr_intervals)):
        peak_idx = int(r_analysis.peak_indices[i])
        t_sec = round(peak_idx / fs_val, 4)
        amp = float(r_analysis.peak_amplitudes[i])
        rr_ms = float(r_analysis.rr_intervals[i] * 1000.0)
        inst_hr = int(60.0 / r_analysis.rr_intervals[i]) if r_analysis.rr_intervals[i] > 0 else 0
        ws_beats.append([i + 1, peak_idx, t_sec, round(amp, 2), round(rr_ms, 1), inst_hr])

    # -------------------------------------------------------------
    # Sheet 3: Arrhythmias Matrix & Burden Suite
    # -------------------------------------------------------------
    ws_arr = wb.create_sheet(title="Arrhythmias Matrix")
    arr_headers = [
        "Arrhythmia Name", "Category", "Status", "Event Count", 
        "Rate (/min)", "Burden (%)", "Physiological Criteria", 
        "Clinical Reasoning & Gate Decision", "Medical Description"
    ]
    ws_arr.append(arr_headers)
    for col_idx in range(1, len(arr_headers) + 1):
        cell = ws_arr.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    if entries:
        for entry in entries:
            row_vals = [
                entry.name,
                entry.category,
                entry.status,
                entry.event_count,
                entry.frequency_per_min,
                f"{entry.burden_pct:.1f}%",
                entry.criteria,
                entry.reasoning,
                entry.medical_description
            ]
            ws_arr.append(row_vals)
            cur_row = ws_arr.max_row
            status_cell = ws_arr.cell(row=cur_row, column=3)
            if entry.status == "DETECTED":
                status_cell.font = red_font
            elif "Suspected" in entry.status:
                status_cell.font = orange_font
            else:
                status_cell.font = green_font
    else:
        for arr_name, details in arrhythmia_results.arrhythmia_details.items():
            is_det = arr_name in arrhythmia_results.detected_arrhythmias
            st = details.get("status", "DETECTED" if is_det else "Normal")
            ws_arr.append([
                arr_name,
                "-",
                st,
                details.get("count", 1 if is_det else 0),
                details.get("freq", 0.0),
                f"{details.get('burden_pct', 0.0):.1f}%",
                details.get("criteria", "-"),
                details.get("details", details.get("reason", "-")),
                "-"
            ])

    # -------------------------------------------------------------
    # Sheet 4: Advanced Research Suite (SQI, Waves, HRV, EDR)
    # -------------------------------------------------------------
    ws_res = wb.create_sheet(title="Advanced Research Suite")
    res_headers = ["Metric Category", "Parameter", "Measured Value", "Units", "Normal Reference (Rat)", "Methodological Standard"]
    ws_res.append(res_headers)
    for col_idx in range(1, len(res_headers) + 1):
        cell = ws_res.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    if sqi_res:
        ws_res.append(["Signal Quality (SQI)", "Overall Quality Score", sqi_res.overall_score, "%", ">= 70.0%", "Clifford et al. (2012)"])
        ws_res.append(["Signal Quality (SQI)", "Quality Grade", sqi_res.quality_grade, "Category", "Good / Excellent", "Clifford et al. (2012)"])
        ws_res.append(["Signal Quality (SQI)", "Skewness SQI (sSQI)", sqi_res.skewness_sqi, "-", "> 0.50", "QRS Asymmetry Metric"])
        ws_res.append(["Signal Quality (SQI)", "Kurtosis SQI (kSQI)", sqi_res.kurtosis_sqi, "-", "> 5.00", "Peakedness Metric"])
        ws_res.append(["Signal Quality (SQI)", "Relative QRS Power SQI (pSQI)", sqi_res.relative_power_sqi, "Ratio", "> 0.40", "8-35 Hz Band Energy"])
        ws_res.append(["Signal Quality (SQI)", "Baseline Wander SQI (basSQI)", sqi_res.baseline_wander_ratio, "Ratio", "< 0.15", "< 1 Hz Band Energy"])

    if wave_res:
        ws_res.append(["Wave Delineation", "PR Interval", wave_res.pr_interval_ms, "ms", "35 - 55 ms", "Detweiler (1981)"])
        ws_res.append(["Wave Delineation", "QRS Duration", wave_res.qrs_duration_ms, "ms", "10 - 25 ms", "Konopelski & Ufnal (2016)"])
        ws_res.append(["Wave Delineation", "QT Interval", wave_res.qt_interval_ms, "ms", "55 - 90 ms", "Kmecova & Klimas (2010)"])
        ws_res.append(["Wave Delineation", "QTc (Kmecova-Klimas, Rat-specific)", wave_res.qtc_interval_ms, "ms", "60 - 95 ms", "QT/sqrt(RR/150) - Eur J Pharm 2010"])
        ws_res.append(["Wave Delineation", "ST Segment Shift", wave_res.st_segment_mv, "mV", "-0.05 to +0.05 mV", "J-point +15ms Delineation"])
        ws_res.append(["Wave Delineation", "P-wave Amplitude", wave_res.p_amplitude_mv, "mV", "0.05 - 0.20 mV", "Lead II Subcutaneous"])
        ws_res.append(["Wave Delineation", "R-wave Amplitude", wave_res.r_amplitude_mv, "mV", "0.80 - 2.50 mV", "Lead II Subcutaneous"])
        ws_res.append(["Wave Delineation", "T-wave Amplitude", wave_res.t_amplitude_mv, "mV", "0.10 - 0.40 mV", "Lead II Subcutaneous"])

    if hrv_res:
        ws_res.append(["Heart Rate Variability", "Mean RR", hrv_res.mean_rr_ms, "ms", "120 - 240 ms", "Parasuraman (2012)"])
        ws_res.append(["Heart Rate Variability", "SDNN", hrv_res.sdnn_ms, "ms", "5 - 20 ms", "Total Autonomic Variability"])
        ws_res.append(["Heart Rate Variability", "RMSSD", hrv_res.rmssd_ms, "ms", "2 - 15 ms", "Parasympathetic / Vagal Tone"])
        ws_res.append(["Heart Rate Variability", "pNN10 (Rodent)", hrv_res.pnn10_pct, "%", "Variable", "Rodent-adapted pNN50"])
        ws_res.append(["Heart Rate Variability", "LF Power (0.04-1.00 Hz)", hrv_res.lf_power, "ms^2", "Sympathovagal", "Cerutti et al. (1991)"])
        ws_res.append(["Heart Rate Variability", "HF Power (1.00-3.00 Hz)", hrv_res.hf_power, "ms^2", "Vagal / Respiratory", "Aubert et al. (1999)"])
        ws_res.append(["Heart Rate Variability", "LF/HF Ratio", hrv_res.lf_hf_ratio, "Ratio", "0.20 - 2.50", "Sympathovagal Balance"])

    if edr_res:
        ws_res.append(["ECG-Derived Respiration", "Respiration Rate", edr_res.respiration_rate_brpm, "BrPM", "70 - 120 BrPM", "Moody et al. (1985)"])
        ws_res.append(["ECG-Derived Respiration", "Respiratory Rhythm", "Normal" if edr_res.is_normal else "Abnormal", "-", "Normal", "Bandpass Filtered EDR"])

    # -------------------------------------------------------------
    # Sheet 5: Scientific References (50 Peer-Reviewed Citations)
    # -------------------------------------------------------------
    ws_refs = wb.create_sheet(title="Scientific Bibliography")
    ref_headers = ["#", "Category", "Authors", "Year", "Title", "Journal / Source", "DOI / Web Link", "Key Biophysical Relevance"]
    ws_refs.append(ref_headers)
    for col_idx in range(1, len(ref_headers) + 1):
        cell = ws_refs.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill

    for paper in SCIENTIFIC_PAPERS:
        ws_refs.append([
            paper["id"],
            paper["category"],
            paper["authors"],
            paper["year"],
            paper["title"],
            paper["journal"],
            paper.get("url", "-"),
            paper["relevance"]
        ])

    # Auto-adjust column widths across all sheets
    for sheet in wb.worksheets:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = col[0].column_letter
            sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 65)

    wb.save(filename)
    return filename
