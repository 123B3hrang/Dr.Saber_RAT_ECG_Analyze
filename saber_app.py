import flet as ft
import numpy as np
import os
import sys
import datetime
import asyncio
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import butter, filtfilt, find_peaks

# --- MODULE IMPORTS ---
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.data_loader import DataLoader
from modules.report_generator import export_to_excel
from modules.file_manager import create_file_picker, open_file_dialog

# --- CONFIGURATION ---
DEFAULT_FILE = "Sample/sample 4.adicht"
THEME_DARK_BG = "#191C24"
THEME_CYAN = "#00F0FF"
THEME_RED = "#FF0055"
THEME_GREEN = "#00FF88"
THEME_ORANGE = "#FF9500"

# --- SIGNAL PROCESSING ---
def process_signal(data, fs):
    """Process rat ECG signal with adaptive peak detection"""
    nyquist = 0.5 * fs
    low = 0.5 / nyquist
    high = min(40.0 / nyquist, 0.99)
    b, a = butter(2, [low, high], btype='band')
    filtered = filtfilt(b, a, data)

    min_distance = max(int(fs * 0.06), 1)
    signal_range = filtered.max() - filtered.min()
    prominence = signal_range * 0.3

    peaks, _ = find_peaks(filtered, distance=min_distance, prominence=prominence)

    analyzer = ECGAnalyzer(fs)
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    detector = RatArrhythmiaDetector(fs)
    arrhythmia_results = detector.detect_all(r_analysis, filtered)

    return filtered, peaks, r_analysis, arrhythmia_results, detector


# --- PLOTTING ---
def generate_chart_image(t, raw, filtered, peaks, channel_name="ECG", filename="chart.png"):
    fig, ax = plt.subplots(figsize=(12, 6), dpi=100)
    step = max(1, len(t) // 2000)
    ax.plot(t[::step], raw[::step], label="Raw", color='grey', alpha=0.5, linewidth=1)
    ax.plot(t[::step], filtered[::step], label="Filtered", color='cyan', linewidth=2)
    ax.scatter(t[peaks], filtered[peaks], color='red', s=50, label=f"R-Peaks ({len(peaks)})", zorder=5)
    fig.patch.set_facecolor(THEME_DARK_BG)
    ax.set_facecolor(THEME_DARK_BG)
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    for spine in ax.spines.values():
        spine.set_color('white')
    ax.set_title(f"Channel: {channel_name} (Rat ECG)", color='white', fontsize=14)
    ax.grid(True, alpha=0.2, color='white')
    legend = ax.legend(facecolor=THEME_DARK_BG, edgecolor='white')
    for text in legend.get_texts():
        text.set_color("white")
    plt.tight_layout()
    plt.savefig(filename, format='png', facecolor=THEME_DARK_BG)
    plt.close(fig)
    return filename


# --- MAIN APP (ASYNC) ---
async def main(page: ft.Page):
    page.title = "Saber Rat ECG Analysis"
    page.bgcolor = THEME_DARK_BG
    page.padding = 20
    page.window_width = 1600
    page.window_height = 900

    # Initial args or defaults
    initial_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE
    loader = DataLoader()
    
    # State
    file_obj = None
    is_mock = False
    current_channel = 0
    current_r_analysis = None
    current_arrhythmia_results = None
    current_detector = None
    chart_file = "chart.png"

    # UI Components placeholders
    bpm_text = ft.Text("-", size=42, weight="bold", color=THEME_CYAN)
    channel_name_text = ft.Text("-", size=12, color="grey")
    status_info = ft.Text("-", size=11, color="grey")
    severity_text = ft.Text("-", size=20, weight="bold", color="white")
    
    stats_panel = ft.Container(content=ft.Column([]), bgcolor="#1a1d28", padding=15, border_radius=10)
    arrhythmia_panel = ft.Container(content=ft.Column([]), bgcolor="#1a1d28", padding=15, border_radius=10)
    chart_image = ft.Image(src=chart_file, expand=True)

    def get_severity_color(severity):
        return {"Normal": THEME_GREEN, "Mild": THEME_GREEN, "Moderate": THEME_ORANGE,
                "Severe": THEME_RED, "CRITICAL": THEME_RED}.get(severity, "white")

    # --- LOGIC ---
    def update_stats_panel_ui(r_analysis, fs, data_length):
        stats_panel.content = ft.Column([
            ft.Text("R-PEAK ANALYSIS (RAT)", size=14, weight="bold", color=THEME_CYAN),
            ft.Divider(color="white24", height=1),
            ft.Row([
                ft.Column([
                    ft.Text("R-Peaks", size=9, color="grey"),
                    ft.Text(f"{len(r_analysis.peak_indices)}", size=18, weight="bold", color="white"),
                ], spacing=2),
                ft.Column([
                    ft.Text("RR Mean", size=9, color="grey"),
                    ft.Text(f"{r_analysis.rr_mean*1000:.0f}ms", size=18, weight="bold", color="white"),
                ], spacing=2),
            ], spacing=15),
            ft.Row([
                ft.Column([
                    ft.Text("CV", size=9, color="grey"),
                    ft.Text(f"{r_analysis.rr_cv:.1f}%", size=14,
                           color=THEME_GREEN if r_analysis.rr_cv < 10 else THEME_ORANGE),
                ], spacing=2),
                ft.Column([
                    ft.Text("Rhythm", size=9, color="grey"),
                    ft.Text("Regular" if r_analysis.is_regular else "Irregular",
                           size=14, weight="bold", color=THEME_GREEN if r_analysis.is_regular else THEME_ORANGE),
                ], spacing=2),
            ], spacing=15),
            ft.Divider(color="white24", height=1),
            ft.Text(f"Normal Rat HR: 250-500 BPM", size=9, color="grey", italic=True),
        ], spacing=8)

    def update_arrhythmia_panel_ui(arrhythmia_results):
        arrhythmia_items = []
        if len(arrhythmia_results.detected_arrhythmias) > 0:
            for arrhythmia in arrhythmia_results.detected_arrhythmias:
                arrhythmia_items.append(
                    ft.Container(
                        content=ft.Text(arrhythmia, size=11, color="white"),
                        bgcolor="#2a2d3a", padding=8, border_radius=5
                    )
                )
        else:
            arrhythmia_items.append(ft.Text("Normal Sinus Rhythm", size=11, color=THEME_GREEN, italic=True))

        recommendation_items = []
        for rec in arrhythmia_results.recommendations[:3]:
            recommendation_items.append(ft.Text(f"  {rec}", size=10, color="white"))

        arrhythmia_panel.content = ft.Column([
            ft.Row([
                ft.Text("ARRHYTHMIA DETECTION", size=14, weight="bold", color=THEME_CYAN),
                ft.Container(expand=True),
                ft.OutlinedButton(content=ft.Text("Details", color=THEME_CYAN, size=11), on_click=show_detailed_analysis)
            ]),
            ft.Divider(color="white24", height=1),
            ft.Column(arrhythmia_items, spacing=5, scroll=ft.ScrollMode.AUTO, height=120),
            ft.Divider(color="white24", height=1),
            ft.Text("RECOMMENDATIONS", size=12, weight="bold", color="white"),
            ft.Column(recommendation_items, spacing=3),
        ], spacing=8, scroll=ft.ScrollMode.AUTO)

    async def load_new_file(file_path, update_ui=True):
        nonlocal file_obj, is_mock, current_channel, current_r_analysis, current_arrhythmia_results, current_detector
        
        file_obj_new, is_mock_new = loader.load_file(file_path)
        file_obj = file_obj_new
        is_mock = is_mock_new
        current_channel = 0 # reset channel

        t, raw, fs, channel_name, channel_units = loader.get_channel_data(file_obj, current_channel)
        filtered, peaks, r_analysis, arrhythmia_results, detector = process_signal(raw, fs)

        current_r_analysis = r_analysis
        current_arrhythmia_results = arrhythmia_results
        current_detector = detector

        generate_chart_image(t, raw, filtered, peaks, channel_name)
        chart_image.src = "chart.png"
        if update_ui:
            chart_image.update()

        bpm_text.value = f"{r_analysis.heart_rate} BPM"
        channel_name_text.value = f"{channel_name} ({channel_units})"
        
        status_text_val = "MOCK DATA (Demo Mode)" if is_mock else f"FILE: {os.path.basename(file_path)} (RAT ECG)"
        status_color = "amber" if is_mock else THEME_GREEN
        status_info.value = status_text_val
        status_info.color = status_color

        severity_color = get_severity_color(arrhythmia_results.severity)
        severity_text.value = arrhythmia_results.severity
        severity_text.color = severity_color

        update_stats_panel_ui(r_analysis, fs, len(raw))
        update_arrhythmia_panel_ui(arrhythmia_results)
        
        if update_ui:
            page.update()

    # --- DIALOG EXPORT & CLOSE ---
    async def close_dialog(e):
        dlg = e.control.data # Get dialog from control data if possible, or use closure
        pass

    async def export_excel_action(e):
        if not current_r_analysis: return
        entries = current_detector.get_detailed_table(current_r_analysis, current_arrhythmia_results)
        filepath, error = export_to_excel(entries, current_r_analysis, current_arrhythmia_results)
        if error:
            page.snack_bar = ft.SnackBar(ft.Text(f"Error: {error}"), bgcolor=THEME_RED)
        else:
            page.snack_bar = ft.SnackBar(ft.Text(f"Exported: {os.path.abspath(filepath)}"), bgcolor=THEME_GREEN)
        page.snack_bar.open = True
        page.update()

    async def show_detailed_analysis(e):
        if not current_r_analysis: return
        entries = current_detector.get_detailed_table(current_r_analysis, current_arrhythmia_results)
        
        table_rows = []
        for entry in entries:
            status_text = "DETECTED" if entry.detected else "Normal"
            status_color = THEME_RED if entry.detected else THEME_GREEN
            row_bg = "#2a1015" if entry.detected else None
            table_rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(entry.name, size=11, weight="bold" if entry.detected else None)),
                ft.DataCell(ft.Container(ft.Text(entry.category, size=9), bgcolor="#333650", padding=5, border_radius=4)),
                ft.DataCell(ft.Text(status_text, size=10, weight="bold", color=status_color)),
                ft.DataCell(ft.Text(entry.criteria, size=9, color="#aaaaaa")),
                ft.DataCell(ft.Text(entry.reasoning, size=9, color=THEME_CYAN if entry.detected else "#888888")),
                ft.DataCell(ft.Container(ft.Text(entry.medical_description, size=9, color="#cccccc"), width=350)),
            ], color=row_bg))
        
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Row([
                ft.Text("Rat ECG Arrhythmia Analysis", color=THEME_CYAN, size=20, weight="bold"),
                ft.Container(expand=True),
                ft.Text(f"Status Legend: ", size=11, color="grey"),
                ft.Container(width=5),
                ft.Text("Normal", size=11, color=THEME_GREEN, weight="bold"),
                ft.Container(width=5),
                ft.Text("Warning", size=11, color=THEME_ORANGE, weight="bold"),
                ft.Container(width=5),
                ft.Text("Critical", size=11, color=THEME_RED, weight="bold"),
            ]),
            content=ft.Container(
                content=ft.Column([
                    ft.Text(f"HR: {current_r_analysis.heart_rate} BPM | Severity: {current_arrhythmia_results.severity}",
                            color=get_severity_color(current_arrhythmia_results.severity)),
                    ft.Divider(color="white24"),
                    ft.Container(
                        content=ft.Column([
                            ft.DataTable(
                                columns=[
                                    ft.DataColumn(ft.Text("Arrhythmia", weight="bold")),
                                    ft.DataColumn(ft.Text("Category", weight="bold")),
                                    ft.DataColumn(ft.Text("Status", weight="bold")),
                                    ft.DataColumn(ft.Text("Criteria", weight="bold")),
                                    ft.DataColumn(ft.Text("Analysis", weight="bold")),
                                    ft.DataColumn(ft.Text("Medical Description", weight="bold")),
                                ],
                                rows=table_rows,
                                heading_row_height=40, data_row_min_height=50,
                                border=ft.Border.all(1, "white24")
                            )
                        ], scroll=ft.ScrollMode.AUTO),
                        height=550, width=1400
                    )
                ], spacing=10),
                bgcolor=THEME_DARK_BG
            ),
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=THEME_DARK_BG
        )

        async def close_dlg_action(e):
            dlg.open = False
            page.update()
        
        dlg.actions = [
            ft.OutlinedButton(content=ft.Text("Export Report", color=THEME_GREEN), on_click=export_excel_action),
            ft.OutlinedButton(content=ft.Text("Close", color="white"), on_click=close_dlg_action)
        ]
        
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    # --- FILE PICKER ---
    async def pick_files_result(e):
        if e.files and len(e.files) > 0:
            path = e.files[0].path
            await load_new_file(path, update_ui=True)

    # Setup FilePicker via module
    # create_file_picker returns instance, we add it to page manually
    file_picker = create_file_picker(pick_files_result)
    
    async def open_file_action(e):
        await open_file_dialog(file_picker)

    # --- LAYOUT CONSTRUCTION ---
    # Header with buttons
    header = ft.Row([
        ft.Column([
            ft.Text("SABER RAT ECG ANALYSIS", size=28, weight="bold", color=THEME_CYAN),
            status_info,
        ], spacing=3),
        ft.Container(expand=True),
        # Buttons
        ft.OutlinedButton(
            content=ft.Row([ft.Icon(ft.Icons.FOLDER_OPEN, size=16), ft.Text("Open File")], spacing=5),
            on_click=open_file_action
        ),
        ft.OutlinedButton(
            content=ft.Row([ft.Icon(ft.Icons.DOWNLOAD, size=16), ft.Text("Export Report")], spacing=5),
            on_click=export_excel_action,
            style=ft.ButtonStyle(color=THEME_GREEN)
        ),
        ft.Container(width=20),
        ft.Column([
            bpm_text,
            channel_name_text,
        ], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=0),
        ft.Container(width=20),
        ft.Column([
            ft.Text("SEVERITY", size=10, color="grey"),
            severity_text,
        ], horizontal_alignment=ft.CrossAxisAlignment.END, spacing=0)
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

    # Initial Load
    await load_new_file(initial_file, update_ui=False)

    # Add FilePicker to overlay (required for non-visual controls like dialogs)
    page.overlay.append(file_picker)
    page.update()

    # Add Layout
    page.add(
        header,
        ft.Divider(height=15, color="white24"),
        ft.Row([
            ft.Container(content=chart_image, expand=6, padding=10, bgcolor="#0d0f14", border_radius=10),
            ft.Column([
                ft.Container(content=stats_panel, expand=1),
                ft.Container(height=10),
                ft.Container(content=arrhythmia_panel, expand=2),
            ], expand=4, spacing=0),
        ], expand=True, spacing=10),
    )
    page.update()

if __name__ == "__main__":
    ft.app(target=main)
