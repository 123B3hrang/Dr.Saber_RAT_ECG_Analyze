import os
import datetime
# We use relative import because we are inside the 'modules' package
from .ecg_analysis import ECGAnalyzer 

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    Workbook = None

def export_to_excel(entries, r_analysis, arrhythmia_results, filename=None):
    if Workbook is None:
        return None, "openpyxl not installed. Run: pip install openpyxl"

    if filename is None:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        # Ensure reports directory exists
        os.makedirs("reports", exist_ok=True)
        filename = os.path.join("reports", f"rat_ecg_report_{timestamp}.xlsx")

    wb = Workbook()
    
    # --- Sheet 1: Summary ---
    ws_summary = wb.active
    ws_summary.title = "Summary"
    
    header_font = Font(bold=True, color="FFFFFF", size=12)
    cyan_font = Font(bold=True, color="00F0FF", size=14)
    red_font = Font(bold=True, color="FF0055")
    green_font = Font(bold=True, color="00FF88")
    
    ws_summary["A1"] = "SABER RAT ECG ANALYSIS REPORT"
    ws_summary["A1"].font = Font(bold=True, color="00F0FF", size=16)
    ws_summary["A2"] = f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws_summary["A3"] = "Species: Rattus norvegicus"
    
    ws_summary["A5"] = "Heart Rate:"
    ws_summary["B5"] = f"{r_analysis.heart_rate} BPM"
    ws_summary["B5"].font = cyan_font
    ws_summary["A6"] = "RR Mean:"
    ws_summary["B6"] = f"{r_analysis.rr_mean*1000:.0f} ms"
    ws_summary["A7"] = "RR CV:"
    ws_summary["B7"] = f"{r_analysis.rr_cv:.1f}%"
    ws_summary["A8"] = "R-Peaks:"
    ws_summary["B8"] = f"{len(r_analysis.peak_indices)}"
    
    ws_summary["A11"] = "Severity:"
    ws_summary["B11"] = arrhythmia_results.severity
    ws_summary["B11"].font = red_font if arrhythmia_results.severity in ["Severe", "CRITICAL"] else green_font
    
    ws_summary["A13"] = "Detected Arrhythmias:"
    if arrhythmia_results.detected_arrhythmias:
        for i, arr in enumerate(arrhythmia_results.detected_arrhythmias):
            ws_summary[f"A{14+i}"] = f"  - {arr}"
    else:
        ws_summary["A14"] = "  None (Normal Sinus Rhythm)"
    
    row_offset = 14 + max(len(arrhythmia_results.detected_arrhythmias), 1) + 1
    ws_summary[f"A{row_offset}"] = "Recommendations:"
    for i, rec in enumerate(arrhythmia_results.recommendations):
        ws_summary[f"A{row_offset+1+i}"] = f"  - {rec}"
    
    ws_summary.column_dimensions["A"].width = 25
    ws_summary.column_dimensions["B"].width = 40

    # --- Sheet 2: Detailed Analysis ---
    ws_detail = wb.create_sheet("Detailed Analysis")
    headers = ["Arrhythmia", "Category", "Status", "Criteria", "Analysis", "Medical Description"]
    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
    
    for col_idx, header in enumerate(headers, 1):
        cell = ws_detail.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = PatternFill(start_color="333650", end_color="333650", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    
    for row_idx, entry in enumerate(entries, 2):
        status_text = "DETECTED" if entry.detected else "Normal"
        values = [entry.name, entry.category, status_text, entry.criteria, entry.reasoning, entry.medical_description]
        for col_idx, value in enumerate(values, 1):
            cell = ws_detail.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if entry.detected:
                cell.fill = PatternFill(start_color="2a1015", end_color="2a1015", fill_type="solid")
                if col_idx == 3: cell.font = Font(bold=True, color="FF0055")
                elif col_idx == 1: cell.font = Font(bold=True)
            elif col_idx == 3: # Normal status green
                 cell.font = Font(bold=True, color="00FF88")
    
    ws_detail.column_dimensions["A"].width = 30
    ws_detail.column_dimensions["E"].width = 45
    ws_detail.column_dimensions["F"].width = 60

    # --- Sheet 3: Rat ECG Reference ---
    ws_ref = wb.create_sheet("Rat ECG Reference")
    ws_ref["A1"] = "RAT ECG REFERENCE VALUES"
    ws_ref["A1"].font = Font(bold=True)
    
    ref_data = [
        ("Parameter", "Range", "Unit"),
        ("Heart Rate", "250-500", "BPM"),
        ("Bradycardia", "< 250", "BPM"),
        ("Tachycardia", "> 500", "BPM"),
        ("VT Threshold", "> 700", "BPM"),
        ("RR Interval", "120-240", "ms"),
    ]
    for row_idx, row_data in enumerate(ref_data, 3):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws_ref.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border
            if row_idx == 3: cell.font = header_font
            
    try:
        wb.save(filename)
        return filename, None
    except Exception as e:
        return None, str(e)
