"""
Saber Rat ECG Analysis Tool - NiceGUI Version (Phase 5.5)
=========================================================
Native desktop application for rat ECG signal analysis.
Uses NiceGUI + Plotly for a stable, premium interface.
"""
from nicegui import ui, app
import plotly.graph_objects as go
import numpy as np
import os
import sys
from scipy.signal import butter, filtfilt, find_peaks

# --- Module Imports ---
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.data_loader import DataLoader
from modules.report_generator import export_to_excel

# =====================================================================
# CONFIGURATION
# =====================================================================
THEME = {
    'primary':   '#00F0FF',
    'secondary': '#FF0055',
    'accent':    '#00FF88',
    'bg':        '#191C24',
    'card':      '#1a1d28',
    'header':    '#0d0f14',
}
DEFAULT_FILE = "Sample/sample 4.adicht"


# =====================================================================
# SIGNAL PROCESSING
# =====================================================================
def process_signal(data, fs):
    """Process rat ECG signal: bandpass filter + adaptive R-peak detection."""
    nyquist = 0.5 * fs
    low  = 0.5 / nyquist
    high = min(40.0 / nyquist, 0.99)
    b, a = butter(2, [low, high], btype='band')
    filtered = filtfilt(b, a, data)

    min_distance = max(int(fs * 0.06), 1)
    signal_range = float(filtered.max() - filtered.min())
    prominence   = signal_range * 0.3

    peaks, _ = find_peaks(filtered, distance=min_distance, prominence=prominence)

    analyzer = ECGAnalyzer(fs)
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    detector = RatArrhythmiaDetector(fs)
    arrhythmia_results = detector.detect_all(r_analysis, filtered)

    return filtered, peaks, r_analysis, arrhythmia_results, detector


# =====================================================================
# FILE PICKER DIALOG  (local file browser – no browser upload needed)
# =====================================================================
class FilePickerDialog(ui.dialog):
    """Custom local file-system browser for picking .adicht files."""

    def __init__(self, on_select_callback):
        super().__init__()
        self._on_select = on_select_callback
        self._cur_path  = os.getcwd()

        with self, ui.card().classes(
            'w-[620px] max-h-[520px] bg-[#1a1d28] text-white '
            'border border-cyan-500 p-4 gap-2'
        ):
            # Title row
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('Open .adicht File').classes(
                    'text-lg font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props(
                    'flat round dense color=white')

            ui.separator().classes('bg-gray-700')

            # Breadcrumb bar
            self._crumbs = ui.row().classes('w-full gap-0 flex-wrap items-center')

            # Scrollable file list
            self._flist = ui.column().classes(
                'w-full overflow-y-auto p-1'
            ).style('max-height: 360px')

    # -- public ----------------------------------------------------------
    def open(self):
        """Reset to CWD every time the dialog opens."""
        self._cur_path = os.getcwd()
        self._rebuild()
        super().open()

    # -- private ---------------------------------------------------------
    def _rebuild(self):
        """Redraw breadcrumbs + file list for current path."""
        self._crumbs.clear()
        self._flist.clear()

        # ---- breadcrumbs ----
        parts = self._cur_path.replace('\\', '/').split('/')
        running = ''
        with self._crumbs:
            for i, part in enumerate(parts):
                if not part and i > 0:
                    continue
                if i == 0 and ':' in part:
                    running = part + '/'
                elif i == 0 and not part:
                    running = '/'
                else:
                    running = os.path.join(running, part)
                if part:
                    captured = running  # capture for closure
                    ui.button(
                        part,
                        on_click=lambda _e, p=captured: self._navigate(p),
                    ).props('flat dense size=sm color=cyan').classes('px-1 min-w-0')
                    if i < len(parts) - 1:
                        ui.label('/').classes('text-gray-600 mx-0')

        # ---- file list ----
        with self._flist:
            try:
                entries = sorted(
                    os.listdir(self._cur_path),
                    key=lambda x: (
                        not os.path.isdir(os.path.join(self._cur_path, x)),
                        x.lower(),
                    ),
                )
            except PermissionError:
                ui.label('Access denied').classes('text-red-400')
                return

            # parent directory
            parent = os.path.dirname(self._cur_path)
            if parent and parent != self._cur_path:
                ui.button(
                    '.. (up)',
                    on_click=lambda _e: self._navigate(parent),
                ).props('flat dense icon=arrow_upward color=yellow').classes(
                    'w-full text-left')

            for name in entries:
                full = os.path.join(self._cur_path, name)
                if os.path.isdir(full):
                    ui.button(
                        name,
                        on_click=lambda _e, p=full: self._navigate(p),
                    ).props('flat dense icon=folder color=yellow').classes(
                        'w-full text-left hover:bg-gray-700')
                elif name.lower().endswith('.adicht'):
                    ui.button(
                        name,
                        on_click=lambda _e, p=full: self._pick(p),
                    ).props('flat dense icon=description color=cyan').classes(
                        'w-full text-left hover:bg-gray-700 font-bold')

    def _navigate(self, path):
        self._cur_path = path
        self._rebuild()

    def _pick(self, path):
        self._on_select(path)
        self.close()


# =====================================================================
# DETAILED ANALYSIS DIALOG  (25-row arrhythmia table)
# =====================================================================
class DetailedAnalysisDialog(ui.dialog):
    """Full arrhythmia analysis table (6 columns, 25 rows)."""

    def __init__(self, r_analysis, arrhythmia, detector):
        super().__init__()
        with self, ui.card().classes(
            'w-[95vw] max-w-[1200px] h-[85vh] bg-[#1a1d28] text-white '
            'border border-cyan-500 p-6 gap-4'
        ):
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('Rat ECG Arrhythmia Analysis').classes(
                    'text-2xl font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props(
                    'flat round dense color=white')

            ui.separator().classes('bg-gray-700')

            # Build table data
            entries = detector.get_detailed_table(r_analysis, arrhythmia)
            rows = []
            for entry in entries:
                rows.append({
                    'Arrhythmia':  entry.name,
                    'Category':    entry.category,
                    'Status':      'DETECTED' if entry.detected else 'Normal',
                    'Criteria':    entry.criteria,
                    'Analysis':    entry.reasoning,
                    'Description': entry.medical_description,
                })

            columns = [
                {'name': 'Arrhythmia',  'label': 'Arrhythmia',           'field': 'Arrhythmia',  'sortable': True,  'align': 'left',   'style': 'min-width:140px'},
                {'name': 'Category',    'label': 'Category',             'field': 'Category',    'sortable': True,  'align': 'left',   'style': 'min-width:90px'},
                {'name': 'Status',      'label': 'Status',               'field': 'Status',      'sortable': True,  'align': 'center', 'style': 'min-width:80px'},
                {'name': 'Criteria',    'label': 'Criteria',             'field': 'Criteria',                       'align': 'left',   'style': 'min-width:120px'},
                {'name': 'Analysis',    'label': 'Analysis',             'field': 'Analysis',                       'align': 'left',   'style': 'min-width:180px'},
                {'name': 'Description', 'label': 'Medical Description',  'field': 'Description',                   'align': 'left',   'style': 'min-width:220px'},
            ]

            ui.table(
                columns=columns, rows=rows, row_key='Arrhythmia',
            ).classes('w-full flex-grow').props(
                'dark flat dense separator=cell wrap-cells virtual-scroll'
            )


# =====================================================================
# APPLICATION STATE
# =====================================================================
loader = DataLoader()


class _State:
    file_path  = None
    raw        = None
    filtered   = None
    t          = None
    peaks      = None
    fs         = 1000
    r_analysis = None
    arrhythmia = None
    detector   = None


S = _State()

# UI element references (assigned inside main_page)
_ui = {}


# =====================================================================
# CORE LOGIC
# =====================================================================
def load_and_process(file_path: str):
    """Load an .adicht file, run analysis, update the UI."""
    print(f'I: Loading {file_path}...')
    try:
        file_obj, is_mock = loader.load_file(file_path)
        t, raw, fs, channel_name, units = loader.get_channel_data(file_obj, 0)
        filtered, peaks, r_ana, arr_res, det = process_signal(raw, fs)

        S.file_path  = file_path
        S.raw        = raw
        S.filtered   = filtered
        S.t          = t
        S.peaks      = peaks
        S.fs         = fs
        S.r_analysis = r_ana
        S.arrhythmia = arr_res
        S.detector   = det

        _refresh_ui()
        ui.notify(f'Loaded {os.path.basename(file_path)}', color='positive')
    except Exception as exc:
        ui.notify(f'Error: {exc}', color='negative')
        print(f'E: {exc}')


def _refresh_ui():
    """Push current state into every UI element."""

    # -- header info -----------------------------------------------------
    lbl = _ui.get
    if lbl('status'):
        lbl('status').set_text(f'File: {os.path.basename(S.file_path)}')
    if lbl('bpm'):
        lbl('bpm').set_text(str(S.r_analysis.heart_rate))

    severity  = S.arrhythmia.severity
    sev_color = (THEME['accent'] if severity in ('Normal', 'Mild')
                 else THEME['secondary'] if severity in ('Severe', 'CRITICAL')
                 else '#FF9500')
    if lbl('severity'):
        lbl('severity').set_text(severity)
        lbl('severity').style(f'color:{sev_color}')

    # -- chart -----------------------------------------------------------
    chart_card = _ui.get('chart')
    if chart_card:
        chart_card.clear()
        with chart_card:
            step = max(1, len(S.t) // 5000)
            t_ds   = S.t[::step]
            raw_ds = S.raw[::step]
            flt_ds = S.filtered[::step]

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=t_ds, y=raw_ds, mode='lines', name='Raw',
                line=dict(color='gray', width=1), opacity=0.4))
            fig.add_trace(go.Scatter(
                x=t_ds, y=flt_ds, mode='lines', name='Filtered',
                line=dict(color=THEME['primary'], width=2)))
            fig.add_trace(go.Scatter(
                x=S.t[S.peaks], y=S.filtered[S.peaks],
                mode='markers', name=f'R-Peaks ({len(S.peaks)})',
                marker=dict(color=THEME['secondary'], size=7)))

            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor=THEME['bg'],
                plot_bgcolor=THEME['bg'],
                margin=dict(l=40, r=10, t=10, b=30),
                legend=dict(orientation='h', y=1.02, x=1, xanchor='right'),
                dragmode='zoom',
                xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.08)'),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.08)'),
            )
            ui.plotly(fig).classes('w-full h-full')

    # -- stats panel -----------------------------------------------------
    stats = _ui.get('stats')
    if stats:
        stats.clear()
        with stats:
            ui.label('R-PEAK ANALYSIS').classes('text-cyan-400 font-bold mb-2')
            with ui.row().classes('gap-6'):
                for title, value in [
                    ('R-Peaks', str(len(S.r_analysis.peak_indices))),
                    ('RR Mean', f'{S.r_analysis.rr_mean*1000:.0f}ms'),
                    ('CV',      f'{S.r_analysis.rr_cv:.1f}%'),
                ]:
                    with ui.column().classes('gap-0'):
                        ui.label(title).classes('text-gray-500 text-xs')
                        ui.label(value).classes('text-white text-xl font-bold')

            ui.separator().classes('my-2 bg-gray-700')
            ui.label('RHYTHM').classes('text-gray-500 text-xs')
            reg = S.r_analysis.is_regular
            ui.label('Regular' if reg else 'Irregular').classes(
                'text-xl font-bold'
            ).style(f"color:{THEME['accent'] if reg else '#FFA500'}")

    # -- arrhythmia panel ------------------------------------------------
    arr = _ui.get('arr')
    if arr:
        arr.clear()
        with arr:
            with ui.row().classes('w-full justify-between items-center mb-2'):
                ui.label('ARRHYTHMIA DETECTION').classes(
                    'text-cyan-400 font-bold')
                ui.button('DETAILS', on_click=_show_details).props(
                    'outline dense size=sm color=cyan icon=analytics')

            if not S.arrhythmia.detected_arrhythmias:
                ui.label('Normal Sinus Rhythm').classes(
                    'text-green-400 italic')
            else:
                for det in S.arrhythmia.detected_arrhythmias:
                    ui.label(det).classes(
                        'text-white bg-red-900/50 border border-red-500 '
                        'rounded px-2 py-1 mt-1 text-sm')

            ui.separator().classes('my-2 bg-gray-700')
            ui.label('RECOMMENDATIONS').classes('text-white font-bold mb-1')
            for rec in S.arrhythmia.recommendations:
                ui.label(f'• {rec}').classes('text-gray-400 text-xs')


def _show_details():
    if S.r_analysis:
        DetailedAnalysisDialog(S.r_analysis, S.arrhythmia, S.detector).open()


def _export():
    if not S.r_analysis:
        ui.notify('No data loaded', color='warning')
        return
    entries = S.detector.get_detailed_table(S.r_analysis, S.arrhythmia)
    path, err = export_to_excel(entries, S.r_analysis, S.arrhythmia)
    if err:
        ui.notify(f'Export error: {err}', color='negative')
    else:
        ui.notify(f'Saved to {path}', color='positive')


# =====================================================================
# MAIN PAGE
# =====================================================================
@ui.page('/')
def main_page():

    # -- global CSS ------------------------------------------------------
    ui.add_head_html('''<style>
        body { background: #191C24 !important; }
        ::-webkit-scrollbar       { width:8px; height:8px }
        ::-webkit-scrollbar-track { background:#1a1d28 }
        ::-webkit-scrollbar-thumb { background:#374151; border-radius:4px }
        ::-webkit-scrollbar-thumb:hover { background:#4b5563 }
    </style>''')

    # -- dialogs ---------------------------------------------------------
    fp_dialog = FilePickerDialog(on_select_callback=load_and_process)

    # -- HEADER ----------------------------------------------------------
    with ui.header().classes(
        f"bg-[{THEME['header']}] border-b border-gray-800 "
        'px-4 py-2 flex justify-between items-center h-[60px]'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('monitor_heart', size='sm', color='cyan')
            ui.label('DR. SABER RAT ECG ANALYSIS').classes(
                'text-xl font-black text-cyan-400 tracking-wider')

        with ui.row().classes('items-center gap-3'):
            _ui['status'] = ui.label('Ready…').classes(
                'text-gray-500 italic text-xs')
            ui.button('OPEN FILE', on_click=fp_dialog.open).props(
                'icon=folder_open outline color=cyan size=sm')
            ui.button('EXPORT', on_click=_export).props(
                'icon=download color=green size=sm')

    # -- BODY GRID -------------------------------------------------------
    with ui.row().classes(
        'w-full py-6 px-4 gap-4 no-wrap'
    ).style('height:calc(100vh - 100px)'):

        # LEFT: chart
        _ui['chart'] = ui.card().classes(
            f"flex-grow h-full bg-[{THEME['header']}] border border-gray-800 "
            'p-0 flex items-center justify-center'
        )
        with _ui['chart']:
            ui.label('Load a file to view ECG').classes('text-gray-600')

        # RIGHT: panels
        with ui.column().classes('w-[320px] min-w-[300px] h-full gap-3'):

            # BPM + Severity row
            with ui.row().classes('w-full gap-3 h-[110px]'):
                with ui.card().classes(
                    f"w-1/2 h-full bg-[{THEME['card']}] border-l-4 "
                    'border-cyan-400 p-3 flex flex-col justify-between'
                ):
                    ui.label('HEART RATE').classes(
                        'text-gray-500 text-[10px] tracking-widest font-bold')
                    _ui['bpm'] = ui.label('--').classes(
                        'text-4xl font-bold text-white self-center')
                    ui.label('BPM').classes('text-gray-600 text-[10px] self-end')

                with ui.card().classes(
                    f"w-1/2 h-full bg-[{THEME['card']}] border-l-4 "
                    'border-yellow-500 p-3 flex flex-col justify-between'
                ):
                    ui.label('SEVERITY').classes(
                        'text-gray-500 text-[10px] tracking-widest font-bold')
                    _ui['severity'] = ui.label('--').classes(
                        'text-xl font-bold text-white self-center text-center')

            # Stats card
            _ui['stats'] = ui.card().classes(
                f"w-full bg-[{THEME['card']}] border border-gray-800 p-4 "
                'overflow-y-auto'
            ).style('flex:1 1 0')

            # Arrhythmia card
            _ui['arr'] = ui.card().classes(
                f"w-full bg-[{THEME['card']}] border border-gray-800 p-4 "
                'overflow-y-auto'
            ).style('flex:2 1 0')

    # -- FOOTER ----------------------------------------------------------
    with ui.footer().classes(
        f"bg-[{THEME['header']}] border-t border-gray-800 text-gray-600 "
        'text-[10px] px-4 py-0 flex justify-between items-center h-[28px]'
    ):
        ui.label('Dr. Saber Analysis Tool v5.5')
        with ui.row().classes('items-center gap-1'):
            ui.label('Powered By Kim B3hrang Dr. Saber')
            ui.icon('favorite', color='red', size='xs').classes('animate-pulse')

    # -- AUTO-LOAD default file ------------------------------------------
    if os.path.exists(DEFAULT_FILE):
        ui.timer(0.2, lambda: load_and_process(DEFAULT_FILE), once=True)


# =====================================================================
# ENTRY POINT
# =====================================================================
if __name__ in {"__main__", "__mp_main__"}:
    # CRITICAL for PyInstaller/NiceGUI on Windows
    from multiprocessing import freeze_support
    freeze_support()

    ui.run(
        title='Dr. Saber Rat ECG Analysis',
        dark=True,
        native=True,
        window_size=(1280, 800),
        reload=False,
        port=8080,
        favicon='saber_icon.png',
    )
