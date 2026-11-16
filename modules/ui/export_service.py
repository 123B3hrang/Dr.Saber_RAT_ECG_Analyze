"""
Export Orchestration Service: Multi-sheet Excel & Raw CSV Exports with Save-As Dialogs
"""

import os
import datetime
from typing import Optional
from nicegui import ui

from modules.ui.state import S
from modules.report_generator import export_to_excel, export_to_csv
from modules.storage_paths import get_reports_dir, get_exports_dir


def prompt_save_as_path(default_filename: str, file_types: list) -> Optional[str]:
    """
    Open native Windows Save As dialog.
    Prefers PyWebView native window dialog if available, with robust Tkinter fallback.
    """
    try:
        import webview
        if hasattr(webview, 'windows') and webview.windows and len(webview.windows) > 0:
            win = webview.windows[0]
            file_filter = ";".join([f"*{ext}" for _, ext in file_types])
            res = win.create_file_dialog(webview.SAVE_DIALOG, save_filename=default_filename, file_types=[file_filter])
            if res:
                return res if isinstance(res, str) else res[0]
    except Exception:
        pass

    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        path = filedialog.asksaveasfilename(
            initialfile=default_filename,
            filetypes=file_types,
            defaultextension=file_types[0][1]
        )
        root.destroy()
        return path if path else None
    except Exception as e:
        ui.notify(f"Save dialog error: {e}", color='negative')
        return None


def export_excel(custom_path: Optional[str] = None):
    """Export 5-sheet comprehensive clinical Excel report."""
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return None

    entries = S.detector.get_detailed_table(S.r_analysis, S.arrhythmia) if S.detector else None
    meta_copy = dict(S.metadata) if S.metadata else {}
    if S.is_windowed:
        meta_copy['window_info'] = f"{S.window_start:.1f}s to {S.window_end:.1f}s (Duration: {S.window_end - S.window_start:.1f}s)"

    path = export_to_excel(
        entries, S.r_analysis, S.arrhythmia, filename=custom_path,
        metadata=meta_copy, sqi_res=S.sqi_result, wave_res=S.wave_result,
        hrv_res=S.hrv_result, edr_res=S.edr_result
    )
    if custom_path:
        ui.notify(f'Excel Report Saved As: {os.path.basename(path)}', color='positive')
    else:
        ui.notify(f'Excel Report Saved: Documents/Dakhm3/DrSaberECG/Reports/{os.path.basename(path)}', color='positive')
    return path


def export_csv(custom_path: Optional[str] = None):
    """Export raw and filtered signal series to CSV format."""
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return None

    path = export_to_csv(S.t, S.raw, S.filtered, S.peaks, filename=custom_path)
    if custom_path:
        ui.notify(f'CSV Signal Saved As: {os.path.basename(path)}', color='positive')
    else:
        ui.notify(f'CSV Signal Saved: Documents/Dakhm3/DrSaberECG/Exports/{os.path.basename(path)}', color='positive')
    return path


def export_excel_as():
    """Trigger Save As dialog for Excel report."""
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    default_name = f"DrSaber_Rat_ECG_Report_{timestamp}.xlsx"
    dest_path = prompt_save_as_path(default_name, [("Excel Workbook (*.xlsx)", ".xlsx"), ("All Files (*.*)", ".*")])
    if dest_path:
        export_excel(custom_path=dest_path)


def export_csv_as():
    """Trigger Save As dialog for CSV raw signal."""
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    default_name = f"DrSaber_Rat_ECG_Signal_{timestamp}.csv"
    dest_path = prompt_save_as_path(default_name, [("CSV Comma Separated (*.csv)", ".csv"), ("All Files (*.*)", ".*")])
    if dest_path:
        export_csv(custom_path=dest_path)
