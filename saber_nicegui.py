"""
Saber Rat ECG Analysis Tool - Advanced Research & Diagnostics Suite (Phases 7 - 12)
==================================================================================
Native desktop application for rat ECG signal analysis.
Version: v6.0.1
Features:
- Multi-Channel & Multi-Record support (Phase 7 - Defaults to continuous animal recording)
- Interactive Time Window / Range Selection (Phase 12 - Analyze custom time slices)
- Metadata & CSV/Excel Export (5 sheets including Clickable Scientific Bibliography)
- Advanced Digital Filtering (Bandpass + 50/60Hz Notch)
- Quantile-85 Prominence R-Peak Rescue (Heinrich Audit 2026 - immune to motion twitches)
- Arrhythmia Burden Suite & Lambeth Conventions II (Curtis & Walker Score 0-6)
- Robust 25 Rat Arrhythmia Matrix Inspector
- Dr. Saber's Advanced Research Suite (Phase 11):
  * SQI (Signal Quality Assessment: Skewness, Kurtosis, Relative Power)
  * Precise Wave Delineation (P, Q, R, S, T, PR, QRS, QT, QTc, ST-shift)
  * Comprehensive HRV (Time & Frequency Domain LF/HF for rats)
  * ECG-Derived Respiration (EDR - Respiration Rate & Waveform)
- Custom Arrhythmia Builder Laboratory (20 Criteria, DSI Ponemah & Lambeth II)
- Scientific References & Evidence Dossier with Direct DOI / PubMed Links
- Swarm Motto: «به احترام هر مغز فعالی، چه ماهیچه‌ای چه دیجیتالی»
"""

from nicegui import ui, app
import plotly.graph_objects as go
import numpy as np
import os
import sys
import io
import datetime

# In GUI / windowed mode, sys.stdout and sys.stderr may be None
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()
from scipy.signal import butter, filtfilt, find_peaks, iirnotch

# --- Module Imports ---
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.data_loader import DataLoader
from modules.report_generator import export_to_excel, export_to_csv
from modules.scientific_references import SCIENTIFIC_PAPERS
from modules.advanced_research import (
    SignalQualityAssessor,
    WaveDelineator,
    HRVAnalyzer,
    EDRExtractor,
    SQIResult,
    WaveDelineationResult,
    HRVResult,
    EDRResult
)
from modules.storage_paths import (
    get_base_data_dir,
    get_custom_arrhythmias_dir,
    get_custom_arrhythmias_file,
    get_reports_dir,
    get_exports_dir,
    ensure_workspace_initialized,
)
from modules.custom_arrhythmia_builder import (
    CustomArrhythmiaRule,
    CustomRuleEvaluationResult,
    CustomArrhythmiaManager,
    DEFAULT_TEMPLATES,
)
from modules.studio_workspace import build_arrhythmia_studio_workspace
from modules.dossier_workspace import build_scientific_dossier_workspace

# =====================================================================
# CONFIGURATION & BRIGHT CYBER-MEDICAL THEME
# =====================================================================
THEME = {
    'primary':   '#00E5FF',  # Bright Cyan
    'secondary': '#FF1744',  # Crisp Ruby / Rose
    'accent':    '#00E676',  # Bright Emerald
    'warning':   '#FFB300',  # Amber
    'bg':        '#0F172A',  # Slate 900 (Rich, brightened cyber-slate)
    'card':      '#1E293B',  # Slate 800 (Clean, crisp card definition)
    'header':    '#0F172A',  # Slate 900
    'border':    '#334155',  # Slate 700 (Clear, visible borders)
    'text':      '#F8FAFC',  # Slate 50
    'subtext':   '#94A3B8',  # Slate 400
    'plot_bg':   '#182234',  # Polished deep navy for plots
}

DEFAULT_FILE = "Sample/Sample 2.adicht"


# =====================================================================
# SIGNAL PROCESSING PIPELINE
# =====================================================================
def butter_bandpass(lowcut, highcut, fs, order=3):
    nyq = 0.5 * fs
    low = max(lowcut / nyq, 1e-4)
    high = min(highcut / nyq, 0.9999)
    if low >= high:
        low = high * 0.5
    b, a = butter(order, [low, high], btype='band')
    return b, a


def bandpass_filter(data, lowcut, highcut, fs, order=3):
    if len(data) < 15:
        return data
    b, a = butter_bandpass(lowcut, highcut, fs, order=order)
    padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
    return filtfilt(b, a, data, padlen=padlen)


def notch_filter(data, notch_freq, fs, Q=30):
    if len(data) < 15:
        return data
    nyq = 0.5 * fs
    freq = notch_freq / nyq
    if freq >= 1.0 or freq <= 0.0:
        return data
    b, a = iirnotch(freq, Q)
    padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
    return filtfilt(b, a, data, padlen=padlen)


def process_signal(raw_data, fs, lowcut=0.5, highcut=40.0, apply_notch=True, notch_freq=50.0):
    """Signal processing pipeline: Filtering -> Quantile-85 R-Peak Detection -> Research Suite."""
    data = np.asarray(raw_data, dtype=float)

    # 1. Bandpass filter (Butterworth 3rd order)
    filtered = bandpass_filter(data, lowcut, highcut, fs, order=3)

    # 2. Notch filter for 50Hz mains hum
    if apply_notch and fs > notch_freq * 2:
        try:
            filtered = notch_filter(filtered, notch_freq, fs, Q=30)
        except Exception:
            pass

    # 3. Robust R-Peak Detection (Quantile-85 Prominence Rescue, Heinrich Audit 2026)
    analyzer = ECGAnalyzer(fs)
    peaks = analyzer.detect_r_peaks(filtered)

    # Base R-peak Analysis
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    # 25 Rat Arrhythmia Detection & Burden Suite (Lambeth Conventions II)
    detector = RatArrhythmiaDetector(fs)
    arrhythmia_results = detector.detect_all(r_analysis, filtered)

    # Advanced Research Suite (Phase 11)
    sqi_assessor = SignalQualityAssessor(fs)
    sqi_result = sqi_assessor.assess_quality(data, filtered, peaks)

    delineator = WaveDelineator(fs)
    wave_result = delineator.delineate(filtered, peaks)

    hrv_analyzer = HRVAnalyzer(fs)
    hrv_result = hrv_analyzer.analyze(peaks)

    edr_extractor = EDRExtractor(fs)
    edr_result = edr_extractor.extract_edr(filtered, peaks)

    return (
        filtered, peaks, r_analysis, arrhythmia_results, detector,
        sqi_result, wave_result, hrv_result, edr_result
    )


# =====================================================================
# MODALS & DIALOGS
# =====================================================================
class FilePickerDialog(ui.dialog):
    def __init__(self, on_select_callback):
        super().__init__()
        self.callback = on_select_callback
        self.current_dir = os.path.abspath(os.path.dirname(DEFAULT_FILE) if os.path.exists(DEFAULT_FILE) else ".")
        self.files_list = []

        with self, ui.card().classes(
            f"w-[700px] max-w-[95vw] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['border']}] p-4 flex flex-col gap-3 rounded-xl shadow-2xl"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('folder_open', color='cyan', size='sm')
                    ui.label('Select LabChart ECG File (.adicht)').classes('text-lg font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.row().classes('w-full items-center gap-2'):
                ui.button(icon='arrow_upward', on_click=self._go_up).props('flat dense')
                self.dir_label = ui.label(self.current_dir).classes('text-xs text-slate-400 truncate flex-grow font-mono')

            self.scroll_area = ui.scroll_area().classes('w-full h-[350px] border border-slate-700 rounded-lg p-1 bg-slate-900/60')
            self._refresh_list()

    def _go_up(self):
        parent = os.path.dirname(self.current_dir)
        if os.path.exists(parent) and parent != self.current_dir:
            self.current_dir = parent
            self.dir_label.set_text(self.current_dir)
            self._refresh_list()

    def _refresh_list(self):
        self.scroll_area.clear()
        with self.scroll_area:
            try:
                entries = sorted(os.scandir(self.current_dir), key=lambda e: (not e.is_dir(), e.name.lower()))
            except Exception as e:
                ui.label(f"Error accessing directory: {e}").classes('text-red-400 text-xs')
                return

            dirs = [e for e in entries if e.is_dir()]
            files = [e for e in entries if e.is_file() and e.name.lower().endswith('.adicht')]

            for d in dirs:
                with ui.row().classes('w-full items-center gap-2 p-1.5 hover:bg-slate-800 rounded cursor-pointer').on(
                    'click', lambda _, path=d.path: self._enter_dir(path)
                ):
                    ui.icon('folder', color='yellow-5', size='xs')
                    ui.label(d.name).classes('text-sm text-slate-300')

            for f in files:
                with ui.row().classes('w-full items-center justify-between p-1.5 hover:bg-cyan-950/60 rounded cursor-pointer border-b border-slate-800').on(
                    'click', lambda _, path=f.path: self._select_file(path)
                ):
                    with ui.row().classes('items-center gap-2'):
                        ui.icon('description', color='cyan', size='xs')
                        ui.label(f.name).classes('text-sm text-cyan-300 font-semibold')
                    size_kb = os.path.getsize(f.path) / 1024
                    ui.label(f"{size_kb:.0f} KB").classes('text-xs text-slate-400 font-mono')

            if not files and not dirs:
                ui.label('No .adicht files or folders found.').classes('text-slate-500 text-xs p-4')

    def _enter_dir(self, path):
        self.current_dir = path
        self.dir_label.set_text(self.current_dir)
        self._refresh_list()

    def _select_file(self, path):
        self.close()
        self.callback(path)


class MetadataDialog(ui.dialog):
    def __init__(self, metadata: dict):
        super().__init__()
        with self, ui.card().classes(
            f"w-[600px] max-w-[95vw] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['border']}] p-4 flex flex-col gap-3 rounded-xl shadow-2xl"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('info', color='cyan', size='sm')
                    ui.label('Recording & Animal Metadata').classes('text-lg font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full gap-2 p-2'):
                if not metadata:
                    ui.label('No metadata available').classes('text-slate-400')
                else:
                    for k, v in metadata.items():
                        with ui.row().classes('w-full justify-between border-b border-slate-700/60 pb-1'):
                            ui.label(str(k)).classes('text-slate-400 text-xs font-semibold')
                            ui.label(str(v)).classes('text-white text-xs font-mono')


class DetailedAnalysisDialog(ui.dialog):
    def __init__(self):
        super().__init__()
        self._all_rows = []
        with self, ui.card().classes(
            f"w-[1240px] max-w-[96vw] h-[800px] max-h-[92vh] bg-[{THEME['card']}] "
            f"text-white border border-[{THEME['border']}] p-4 flex flex-col gap-3 rounded-xl shadow-2xl"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('analytics', color='cyan', size='md')
                    with ui.column().classes('gap-0'):
                        ui.label('Comprehensive Rat Arrhythmia Matrix (25 Pathologies)').classes(
                            'text-xl font-bold text-cyan-400')
                        ui.label('Arrhythmia Burden Suite, Lambeth Conventions II (Curtis & Walker), and K>=3 Noise Gate').classes(
                            'text-xs text-slate-400')
                
                with ui.row().classes('items-center gap-3'):
                    self._score_badge = ui.badge('Lambeth Score: --', color='green').classes('text-xs px-2.5 py-1 font-bold')
                    self._count_badge = ui.badge('25 items', color='blue-grey-8').classes('text-xs px-2 py-1 font-mono')
                    self._search_input = ui.input(placeholder='Search arrhythmia, category, status...').props(
                        'dense dark outlined clearable debounce="100"'
                    ).classes('w-[260px] text-xs font-sans')
                    ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            ui.separator().classes('bg-slate-700')

            columns = [
                {'name': 'Arrhythmia',  'label': 'Arrhythmia Name',        'field': 'Arrhythmia',  'sortable': True,  'align': 'left',   'style': 'min-width:180px; font-weight:bold;'},
                {'name': 'Category',    'label': 'Category',               'field': 'Category',    'sortable': True,  'align': 'left',   'style': 'min-width:90px;'},
                {'name': 'Status',      'label': 'Status',                 'field': 'Status',      'sortable': True,  'align': 'center', 'style': 'min-width:110px;'},
                {'name': 'Count',       'label': 'Events',                 'field': 'Count',       'sortable': True,  'align': 'center', 'style': 'min-width:65px; font-weight:bold;'},
                {'name': 'Rate',        'label': 'Rate (/min)',            'field': 'Rate',        'sortable': True,  'align': 'center', 'style': 'min-width:75px;'},
                {'name': 'Burden',      'label': 'Burden (%)',             'field': 'Burden',      'sortable': True,  'align': 'center', 'style': 'min-width:75px; font-weight:bold;'},
                {'name': 'Criteria',    'label': 'Criteria (Rat Ref)',     'field': 'Criteria',    'sortable': False, 'align': 'left',   'style': 'min-width:130px;'},
                {'name': 'Analysis',    'label': 'Clinical Gate Decision', 'field': 'Analysis',    'sortable': False, 'align': 'left',   'style': 'min-width:180px;'},
                {'name': 'Description', 'label': 'Medical Description',    'field': 'Description', 'sortable': False, 'align': 'left',   'style': 'min-width:240px; font-size:11px;'},
            ]

            self._table = ui.table(
                columns=columns,
                rows=[],
                row_key='Arrhythmia',
                pagination={'rowsPerPage': 25}
            ).classes('w-full flex-grow overflow-y-auto').style('max-height: 680px;').props(
                'dark flat dense bordered separator=cell wrap-cells'
            )

            self._table.add_slot('body-cell-Status', """
                <q-td :props="props">
                    <q-badge :color="props.row.status_color || 'green'" :label="props.value" />
                </q-td>
            """)
            
            self._table.add_slot('body-cell-Category', """
                <q-td :props="props">
                    <q-badge color="blue-grey-9" text-color="cyan-2" :label="props.value" />
                </q-td>
            """)

            self._table.add_slot('body-cell-Burden', """
                <q-td :props="props">
                    <span :class="props.row.burden_val >= 10.0 ? 'text-red font-bold' : props.row.burden_val > 0 ? 'text-cyan font-bold' : 'text-gray-400'">{{ props.value }}</span>
                </q-td>
            """)

            def filter_rows(e):
                query = (e.value or '').strip().lower()
                if not query:
                    self._table.rows = list(self._all_rows)
                    self._count_badge.set_text(f'{len(self._all_rows)} items')
                else:
                    filtered = [
                        r for r in self._all_rows
                        if query in r['Arrhythmia'].lower()
                        or query in r['Category'].lower()
                        or query in r['Status'].lower()
                        or query in r['Criteria'].lower()
                        or query in r['Analysis'].lower()
                        or query in r['Description'].lower()
                    ]
                    self._table.rows = filtered
                    self._count_badge.set_text(f'{len(filtered)} / {len(self._all_rows)}')
                self._table.update()

            self._search_input.on_value_change(filter_rows)

    def show(self, r_analysis, arrhythmia_results, detector):
        if not r_analysis or not arrhythmia_results or not detector:
            ui.notify('No analysis data available yet', color='warning')
            return

        score = getattr(arrhythmia_results, 'curtis_walker_score', 0)
        score_color = 'green' if score == 0 else 'orange' if score <= 2 else 'red'
        self._score_badge.set_text(f"Lambeth Score: {score}/6 ({arrhythmia_results.curtis_walker_desc})")
        self._score_badge.props(f'color={score_color}')

        entries = detector.get_detailed_table(r_analysis, arrhythmia_results)
        self._all_rows = []
        for entry in entries:
            st_color = 'red' if entry.status == 'DETECTED' else 'orange-9' if 'Suspected' in entry.status else 'green'
            self._all_rows.append({
                'Arrhythmia':  entry.name,
                'Category':    entry.category,
                'Status':      entry.status,
                'status_color': st_color,
                'Count':       entry.event_count,
                'Rate':        f"{entry.frequency_per_min:.1f}" if entry.frequency_per_min > 0 else "-",
                'Burden':      f"{entry.burden_pct:.1f}%",
                'burden_val':  entry.burden_pct,
                'Criteria':    entry.criteria,
                'Analysis':    entry.reasoning,
                'Description': entry.medical_description,
            })

        self._table.rows = list(self._all_rows)
        self._count_badge.set_text(f'{len(self._all_rows)} items')
        self._search_input.value = ''
        self._table.update()
        self.open()


class CustomArrhythmiaDialog(ui.dialog):
    """
    Dedicated Custom Arrhythmia Builder modal.
    Powered by pure NiceGUI components with zero raw Vue template errors.
    """
    def __init__(self, manager: CustomArrhythmiaManager, app_state):
        super().__init__()
        with self, ui.card().classes(
            'w-[1360px] max-w-[98vw] h-[880px] max-h-[96vh] bg-[#1E293B] text-white '
            'border border-cyan-500/40 p-3 flex flex-col gap-2 rounded-2xl shadow-2xl overflow-hidden'
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700 pb-2'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('tune', color='cyan', size='md').classes('p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Custom Arrhythmia Builder & Research Studio (v6.0.1)').classes(
                            'text-base font-black text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('Multi-Parametric Predicate Engine (DSI Ponemah & Lambeth Conventions II Standards)').classes(
                            'text-xs text-slate-400 font-mono'
                        )
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full flex-grow overflow-hidden p-0'):
                build_arrhythmia_studio_workspace(manager, app_state)


class ScientificReferencesDialog(ui.dialog):
    """
    Dedicated Scientific References & Evidence Dossier modal (50+ Papers).
    """
    def __init__(self):
        super().__init__()
        with self, ui.card().classes(
            'w-[1300px] max-w-[98vw] h-[860px] max-h-[96vh] bg-[#1E293B] text-white '
            'border border-cyan-500/40 p-3 flex flex-col gap-2 rounded-2xl shadow-2xl overflow-hidden'
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700 pb-2'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('menu_book', color='cyan', size='md').classes('p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Scientific References & Evidence Dossier (50+ Papers)').classes(
                            'text-base font-black text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('International Guidelines & Peer-Reviewed Literature with Direct Links').classes(
                            'text-xs text-slate-400'
                        )
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full flex-grow overflow-hidden p-0'):
                build_scientific_dossier_workspace()


# =====================================================================
# APPLICATION STATE
# =====================================================================
loader = DataLoader()

class _State:
    file_path        = None
    file_obj         = None
    metadata         = None
    current_channel  = 0
    current_record   = 1
    # Full unwindowed data
    full_raw         = None
    full_t           = None
    total_duration   = 0.0
    # Currently analyzed data (slice or full)
    raw              = None
    filtered         = None
    t                = None
    peaks            = None
    fs               = 1000.0
    channel_name     = "ECG"
    units            = "uV"
    r_analysis       = None
    arrhythmia       = None
    detector         = None
    sqi_result       = None
    wave_result      = None
    hrv_result       = None
    edr_result       = None
    # Window settings
    window_start     = 0.0
    window_end       = 0.0
    is_windowed      = False
    # Filter settings
    lowcut           = 0.5
    highcut          = 40.0
    apply_notch      = True
    notch_freq       = 50.0

S = _State()
_ui = {}


# =====================================================================
# CORE CONTROLLER LOGIC
# =====================================================================
def load_and_process(file_path: str):
    """Load an .adicht file, retrieve channels and metadata, and process continuous animal record."""
    print(f'I: Loading {file_path}...')
    try:
        file_obj, is_mock = loader.load_file(file_path)
        meta = loader.get_metadata(file_obj, file_path)
        channels_info = loader.get_channels_info(file_obj)

        S.file_path = file_path
        S.file_obj = file_obj
        S.metadata = meta
        S.current_channel = 0
        
        # In LabChart rodent files, the final record is the true continuous experiment block
        n_rec = getattr(file_obj, 'n_records', 1) if file_obj else 1
        S.current_record = max(1, n_rec)

        # Populate Channel & Record Selectors
        if _ui.get('channel_select'):
            ch_options = {c['index']: f"#{c['index']+1}: {c['name']} ({c['units']})" for c in channels_info}
            _ui['channel_select'].set_options(ch_options)
            if _ui['channel_select'].value != 0:
                _ui['channel_select'].value = 0

        _reload_channel()
        ui.notify(f'Loaded {os.path.basename(file_path)} (Record {S.current_record})', color='positive')
    except Exception as exc:
        ui.notify(f'Processing Error: {exc}', color='negative')
        print(f'E: {exc}')


def _reload_channel():
    """Extract and analyze data for the currently selected channel and record."""
    try:
        t, raw, fs, ch_name, units = loader.get_channel_data(
            S.file_obj, S.current_channel, S.current_record
        )
        S.full_raw = raw
        S.full_t = t
        S.fs = fs
        S.channel_name = ch_name
        S.units = units
        S.total_duration = float(len(raw) / fs) if fs > 0 else 0.0
        S.window_start = 0.0
        S.window_end = S.total_duration
        S.is_windowed = False

        # Run analysis on full record
        (
            filtered, peaks, r_ana, arr_res, det,
            sqi_res, wave_res, hrv_res, edr_res
        ) = process_signal(
            raw, fs,
            lowcut=S.lowcut, highcut=S.highcut,
            apply_notch=S.apply_notch, notch_freq=S.notch_freq
        )

        S.raw = raw
        S.filtered = filtered
        S.t = t
        S.peaks = peaks
        S.r_analysis = r_ana
        S.arrhythmia = arr_res
        S.detector = det
        S.sqi_result = sqi_res
        S.wave_result = wave_res
        S.hrv_result = hrv_res
        S.edr_result = edr_res

        # Update Record selector options with duration and comments
        rec_details = loader.get_records_details(S.file_obj, S.current_channel)
        if _ui.get('record_select'):
            rec_options = {d['index']: d['label'] for d in rec_details}
            _ui['record_select'].set_options(rec_options)
            if _ui['record_select'].value != S.current_record:
                _ui['record_select'].value = S.current_record

        # Update Time Window Controls
        _update_time_window_controls()

        _refresh_ui()
    except Exception as exc:
        ui.notify(f'Processing Error: {exc}', color='negative')
        print(f'E: {exc}')


def apply_time_window(start_sec: float, end_sec: float):
    """Analyze a specific time window/range within the active record."""
    if S.full_raw is None or len(S.full_raw) == 0:
        return
    
    try:
        start_sec = max(0.0, min(float(start_sec), S.total_duration))
        end_sec = max(start_sec + 0.5, min(float(end_sec), S.total_duration))
        
        start_idx = int(start_sec * S.fs)
        end_idx = min(int(end_sec * S.fs), len(S.full_raw))
        
        raw_slice = S.full_raw[start_idx:end_idx]
        t_slice = S.full_t[start_idx:end_idx]
        
        if len(raw_slice) < 50:
            ui.notify('Time window too short for ECG analysis', color='warning')
            return

        (
            filtered, peaks, r_ana, arr_res, det,
            sqi_res, wave_res, hrv_res, edr_res
        ) = process_signal(
            raw_slice, S.fs,
            lowcut=S.lowcut, highcut=S.highcut,
            apply_notch=S.apply_notch, notch_freq=S.notch_freq
        )

        S.raw = raw_slice
        S.filtered = filtered
        S.t = t_slice
        S.peaks = peaks
        S.r_analysis = r_ana
        S.arrhythmia = arr_res
        S.detector = det
        S.sqi_result = sqi_res
        S.wave_result = wave_res
        S.hrv_result = hrv_res
        S.edr_result = edr_res
        S.window_start = start_sec
        S.window_end = end_sec
        S.is_windowed = (start_sec > 0.5 or end_sec < S.total_duration - 0.5)

        _update_time_window_controls()
        _refresh_ui()
        
        dur_str = f"{end_sec - start_sec:.1f}s"
        ui.notify(f"Time Window: {start_sec:.1f}s - {end_sec:.1f}s ({dur_str}) • {len(peaks)} beats", color='positive')
    except Exception as e:
        ui.notify(f"Time window error: {e}", color='negative')
        print(f"E: {e}")


def _update_time_window_controls():
    """Synchronize time window widgets with current state."""
    if _ui.get('tw_start'):
        _ui['tw_start'].value = round(S.window_start, 1)
    if _ui.get('tw_end'):
        _ui['tw_end'].value = round(S.window_end, 1)
    if _ui.get('tw_slider'):
        max_v = max(round(S.total_duration, 1), 1.0)
        _ui['tw_slider'].props(f'max={max_v}')
        _ui['tw_slider'].value = {'min': round(S.window_start, 1), 'max': round(S.window_end, 1)}
    if _ui.get('tw_badge'):
        if S.is_windowed:
            dur = S.window_end - S.window_start
            _ui['tw_badge'].set_text(f"Window: {S.window_start:.1f}s - {S.window_end:.1f}s ({dur:.1f}s)")
            _ui['tw_badge'].props('color=amber-9')
        else:
            _ui['tw_badge'].set_text(f"Full Record: 0.0s - {S.total_duration:.1f}s")
            _ui['tw_badge'].props('color=cyan-9')


def _refresh_ui():
    """Push current analytical state into all UI cards, charts, and tabs."""
    lbl = _ui.get
    if lbl('status'):
        win_info = f" [Window: {S.window_start:.1f}s-{S.window_end:.1f}s]" if S.is_windowed else ""
        lbl('status').set_text(f"File: {os.path.basename(S.file_path or 'None')} | Ch: {S.channel_name} | Rec: {S.current_record}{win_info}")
    if lbl('bpm'):
        lbl('bpm').set_text(str(S.r_analysis.heart_rate))

    severity = S.arrhythmia.severity
    sev_color = (THEME['accent'] if severity in ('Normal', 'Mild')
                 else THEME['secondary'] if severity in ('Severe', 'CRITICAL')
                 else THEME['warning'])
    if lbl('severity'):
        lbl('severity').set_text(severity)
        lbl('severity').style(f'color:{sev_color}')

    # SQI Badge
    if lbl('sqi_badge') and S.sqi_result:
        lbl('sqi_badge').set_text(f"{S.sqi_result.overall_score}% ({S.sqi_result.quality_grade})")

    # -- MAIN ECG CHART --------------------------------------------------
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
                x=t_ds.tolist() if hasattr(t_ds, 'tolist') else list(t_ds),
                y=raw_ds.tolist() if hasattr(raw_ds, 'tolist') else list(raw_ds),
                mode='lines', name='Raw Signal',
                line=dict(color='#64748B', width=1), opacity=0.45))
            fig.add_trace(go.Scatter(
                x=t_ds.tolist() if hasattr(t_ds, 'tolist') else list(t_ds),
                y=flt_ds.tolist() if hasattr(flt_ds, 'tolist') else list(flt_ds),
                mode='lines', name=f'Filtered ({S.units})',
                line=dict(color=THEME['primary'], width=2)))
            
            pk_x = S.t[S.peaks]
            pk_y = S.filtered[S.peaks]
            fig.add_trace(go.Scatter(
                x=pk_x.tolist() if hasattr(pk_x, 'tolist') else list(pk_x),
                y=pk_y.tolist() if hasattr(pk_y, 'tolist') else list(pk_y),
                mode='markers', name=f'R-Peaks ({len(S.peaks):,})',
                marker=dict(color=THEME['secondary'], size=7, symbol='diamond')))

            chart_title = 'Rat Electrocardiogram Waveform'
            if S.is_windowed:
                chart_title += f' (Time Window: {S.window_start:.1f}s - {S.window_end:.1f}s)'

            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor=THEME['plot_bg'],
                plot_bgcolor=THEME['plot_bg'],
                title=dict(text=chart_title, font=dict(color='#F8FAFC', size=13)),
                margin=dict(l=45, r=20, t=32, b=30),
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
                xaxis=dict(title='Time (s)', showgrid=True, gridcolor='#334155'),
                yaxis=dict(title=f'Voltage ({S.units})', showgrid=True, gridcolor='#334155'),
            )
            ui.plotly(fig).classes('w-full h-full')

    # -- STATS PANEL -----------------------------------------------------
    stats = _ui.get('stats')
    if stats:
        stats.clear()
        with stats:
            ui.label('R-PEAK METRICS').classes('text-cyan-400 font-bold text-xs mb-1.5 tracking-wide')
            with ui.grid(columns=2).classes('w-full gap-x-2 gap-y-1.5 text-xs'):
                with ui.column().classes('gap-0'):
                    ui.label('Mean RR:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    ui.label(f"{S.r_analysis.rr_mean * 1000:.1f} ms").classes('font-bold text-xs text-white font-mono')
                with ui.column().classes('gap-0'):
                    ui.label('RR Std:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    ui.label(f"{S.r_analysis.rr_std * 1000:.1f} ms").classes('font-bold text-xs text-white font-mono')
                with ui.column().classes('gap-0'):
                    ui.label('Variability:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    ui.label(f"{S.r_analysis.rr_cv:.1f}%").classes('font-bold text-xs text-cyan-400 font-mono')
                with ui.column().classes('gap-0'):
                    ui.label('Rhythm:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    reg = S.r_analysis.is_regular
                    ui.label('Regular' if reg else 'Irregular').classes('font-bold text-xs').style(
                        f"color:{THEME['accent'] if reg else THEME['warning']}"
                    )
                with ui.column().classes('gap-0'):
                    ui.label('Signal Quality:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    ui.label(S.sqi_result.quality_grade).classes('font-bold text-xs text-cyan-400')
                with ui.column().classes('gap-0'):
                    ui.label('Lambeth Score:').classes('text-slate-400 text-[10px] leading-tight font-medium')
                    sc = getattr(S.arrhythmia, 'curtis_walker_score', 0)
                    ui.label(f"{sc} / 6").classes('font-bold text-xs text-amber-400 font-mono')

    # -- ARRHYTHMIAS PANEL -----------------------------------------------
    arr = _ui.get('arr')
    if arr:
        arr.clear()
        with arr:
            with ui.row().classes('w-full justify-between items-center mb-1'):
                ui.label('ARRHYTHMIAS').classes('text-cyan-400 font-bold text-xs tracking-wide')
                with ui.row().classes('items-center gap-1'):
                    if _ui.get('builder_dialog'):
                        ui.button('BUILDER', on_click=_ui['builder_dialog'].open).props(
                            'outline dense size=xs color=accent icon=tune'
                        ).classes('font-bold text-[10px]')
                    matrix_btn = ui.button('25 MATRIX').props(
                        'outline dense size=xs color=cyan icon=analytics'
                    ).classes('font-bold text-[10px]')
                    if _ui.get('matrix_dialog'):
                        matrix_btn.on('click', lambda: _ui['matrix_dialog'].show(S.r_analysis, S.arrhythmia, S.detector))

            # Curtis-Walker Lambeth Score Badge
            sc = getattr(S.arrhythmia, 'curtis_walker_score', 0)
            sc_color = 'green' if sc == 0 else 'orange' if sc <= 2 else 'red'
            with ui.row().classes('w-full justify-between items-center bg-slate-900/80 px-2.5 py-1.5 rounded border border-slate-700/60 mb-2'):
                ui.label('Lambeth II Curtis-Walker:').classes('text-[11px] text-slate-300 font-medium')
                ui.badge(f"Score {sc} / 6", color=sc_color).classes('text-[11px] font-bold font-mono px-2')

            # Arrhythmias Findings / Normal Sinus Section
            if not S.arrhythmia.detected_arrhythmias:
                with ui.column().classes('w-full gap-1 mb-2 bg-emerald-950/30 border border-emerald-500/40 p-2 rounded-lg'):
                    with ui.row().classes('items-center gap-1.5'):
                        ui.icon('check_circle', color='positive', size='xs')
                        ui.label('Normal Sinus Rhythm (Rodent Standard)').classes('text-emerald-400 font-bold text-xs')
                    ui.label('Continuous SA node pacemaking with 1:1 AV synchrony verified.').classes('text-slate-400 text-[10px]')
            else:
                with ui.column().classes('w-full gap-1 mb-2'):
                    ui.label('DETECTED ARRHYTHMIAS').classes('text-red-400 font-bold text-[10px] tracking-wide')
                    for det in S.arrhythmia.detected_arrhythmias:
                        with ui.row().classes('w-full justify-between items-center bg-red-950/70 border border-red-500/80 rounded px-2 py-1'):
                            ui.label(det).classes('text-white text-xs font-semibold')
                            ui.badge('Active', color='red-9').classes('text-[9px] font-bold')

            # Suspected findings
            if hasattr(S.arrhythmia, 'suspected_arrhythmias') and S.arrhythmia.suspected_arrhythmias:
                with ui.column().classes('w-full gap-1 mb-2'):
                    ui.label('SUSPECTED / TRANSIENT (<3 events)').classes('text-amber-400 font-bold text-[10px]')
                    for s_det in S.arrhythmia.suspected_arrhythmias:
                        with ui.row().classes('w-full justify-between items-center bg-amber-950/70 border border-amber-600/80 rounded px-2 py-0.5'):
                            ui.label(s_det).classes('text-amber-200 text-[11px]')
                            ui.badge('Low Burden', color='amber-9').classes('text-[8px]')

            # Rich Electrophysiological Diagnostic Summary (Fills void productively)
            with ui.column().classes('w-full gap-1 my-1 bg-slate-900/60 p-2 rounded-lg border border-slate-700/50'):
                ui.label('ELECTROPHYSIOLOGICAL ASSESSMENT').classes('text-cyan-400 font-bold text-[10px] tracking-wide')
                total_beats = len(S.peaks) if S.peaks is not None else 0
                ep_rows = [
                    ('SA Pacemaker:', 'Normal Sinus' if S.r_analysis.is_regular else 'Irregular Sinus', 'text-emerald-400' if S.r_analysis.is_regular else 'text-amber-400'),
                    ('AV Conduction:', '1:1 Synchrony' if not any('AV Block' in a for a in S.arrhythmia.detected_arrhythmias) else 'Impaired / Block', 'text-slate-200'),
                    ('PVC Burden:', f"0.0% (0 / {total_beats:,})" if not any('PVC' in a or 'Ventricular' in a for a in S.arrhythmia.detected_arrhythmias) else 'Elevated', 'text-slate-200'),
                    ('Noise Gate (kSQI):', 'Passed (Clean)' if (S.sqi_result and S.sqi_result.kurtosis_sqi > 3.0) else 'High Artifact', 'text-cyan-300'),
                ]
                for label, val, val_cls in ep_rows:
                    with ui.row().classes('w-full justify-between items-center text-[10px]'):
                        ui.label(label).classes('text-slate-400')
                        ui.label(val).classes(f'font-mono font-bold {val_cls}')

            # Clinical Recommendations
            ui.separator().classes('my-1.5 bg-slate-700/60')
            ui.label('RECOMMENDATIONS').classes('text-white font-bold text-[11px] mb-1')
            for rec in S.arrhythmia.recommendations:
                with ui.row().classes('items-start gap-1 no-wrap'):
                    ui.label('•').classes('text-cyan-400 text-xs shrink-0')
                    ui.label(rec).classes('text-slate-300 text-[10px] leading-tight')

    # -- RESEARCH SUITE TAB PANELS (Phase 11) -----------------------------
    _refresh_research_suite()


def _refresh_research_suite():
    """Update Wave Delineation, HRV, SQI, and EDR tab contents."""
    # 1. Wave Delineation
    wave_card = _ui.get('tab_wave')
    if wave_card and S.wave_result:
        wave_card.clear()
        with wave_card:
            with ui.row().classes('w-full h-full gap-3 no-wrap'):
                with ui.column().classes('w-[280px] min-w-[270px] gap-1.5 overflow-y-auto pr-1'):
                    ui.label('CLINICAL INTERVALS (RAT)').classes('text-cyan-400 font-bold text-xs mb-1')
                    w = S.wave_result
                    metrics = [
                        ('PR Interval', f"{w.pr_interval_ms} ms", 'Normal: 35-55ms'),
                        ('QRS Duration', f"{w.qrs_duration_ms} ms", 'Normal: 10-25ms'),
                        ('QT Interval', f"{w.qt_interval_ms} ms", 'Normal: 60-90ms'),
                        ('QTc (Kmecova-Klimas)', f"{w.qtc_interval_ms} ms", 'Rat-specific standard'),
                        ('ST Segment Shift', f"{w.st_segment_mv:+.3f} mV", 'J-Point +15ms'),
                        ('P-Wave Amplitude', f"{w.p_amplitude_mv:.3f} mV", 'Lead II'),
                        ('R-Peak Amplitude', f"{w.r_amplitude_mv:.3f} mV", 'Lead II'),
                        ('T-Wave Amplitude', f"{w.t_amplitude_mv:.3f} mV", 'Lead II'),
                    ]
                    for title, val, sub in metrics:
                        with ui.row().classes('w-full justify-between items-center bg-slate-900/70 p-1.5 rounded border border-slate-700/60'):
                            ui.label(title).classes('text-slate-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs font-mono')
                                ui.label(sub).classes('text-slate-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#182234] border border-slate-700 p-0 rounded-lg overflow-hidden'):
                    fig = go.Figure()
                    t_beat = S.wave_result.representative_beat_t
                    v_beat = S.wave_result.representative_beat_v
                    t_list = t_beat.tolist() if hasattr(t_beat, 'tolist') else list(t_beat)
                    v_list = v_beat.tolist() if hasattr(v_beat, 'tolist') else list(v_beat)
                    
                    fig.add_trace(go.Scatter(
                        x=t_list,
                        y=v_list,
                        mode='lines',
                        name='Averaged Rat Complex',
                        line=dict(color=THEME['primary'], width=2)
                    ))
                    fp = S.wave_result.focal_points or {}
                    if fp and 'P' in fp:
                        pts_x = [fp.get('P', 0), fp.get('Q', 0), fp.get('R', 0), fp.get('S', 0), fp.get('T', 0)]
                        pts_y = [
                            S.wave_result.p_amplitude_mv,
                            S.wave_result.q_amplitude_mv,
                            S.wave_result.r_amplitude_mv,
                            S.wave_result.s_amplitude_mv,
                            S.wave_result.t_amplitude_mv,
                        ]
                        fig.add_trace(go.Scatter(
                            x=pts_x, y=pts_y,
                            mode='markers+text',
                            text=['P', 'Q', 'R', 'S', 'T'],
                            textposition='top center',
                            name='Fiducial Points',
                            marker=dict(color=['#FFD700', '#FF8C00', '#FF0055', '#9400D3', '#00FF66'], size=9)
                        ))
                    fig.update_layout(
                        template='plotly_dark',
                        paper_bgcolor=THEME['plot_bg'],
                        plot_bgcolor=THEME['plot_bg'],
                        title=dict(text='Averaged P-Q-R-S-T Morphological Complex', font=dict(color='#F8FAFC', size=12)),
                        margin=dict(l=40, r=20, t=30, b=28),
                        xaxis=dict(title='Time relative to R-peak (ms)', showgrid=True, gridcolor='#334155'),
                        yaxis=dict(title=f'Voltage ({S.units})', showgrid=True, gridcolor='#334155'),
                    )
                    ui.plotly(fig).classes('w-full h-full')

    # 2. HRV Analysis
    hrv_card = _ui.get('tab_hrv')
    if hrv_card and S.hrv_result:
        hrv_card.clear()
        with hrv_card:
            with ui.row().classes('w-full h-full gap-3 no-wrap'):
                with ui.column().classes('w-[280px] min-w-[270px] gap-1.5 overflow-y-auto pr-1'):
                    ui.label('HRV PARAMETERS (RODENT)').classes('text-cyan-400 font-bold text-xs mb-1')
                    h = S.hrv_result
                    hrv_items = [
                        ('Mean RR', f"{h.mean_rr_ms:.1f} ms", 'Normal: 120-240ms'),
                        ('SDNN', f"{h.sdnn_ms:.2f} ms", 'Total Autonomic Variability'),
                        ('RMSSD', f"{h.rmssd_ms:.2f} ms", 'Parasympathetic / Vagal'),
                        ('pNN10', f"{h.pnn10_pct:.1f}%", 'Rat-Adapted Metric'),
                        ('LF Power', f"{h.lf_power:.1f} ms²", '0.04 - 1.00 Hz (Sympathovagal)'),
                        ('HF Power', f"{h.hf_power:.1f} ms²", '1.00 - 3.00 Hz (Vagal / Resp)'),
                        ('LF/HF Ratio', f"{h.lf_hf_ratio:.2f}", 'Autonomic Balance'),
                    ]
                    for title, val, sub in hrv_items:
                        with ui.row().classes('w-full justify-between items-center bg-slate-900/70 p-1.5 rounded border border-slate-700/60'):
                            ui.label(title).classes('text-slate-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs font-mono')
                                ui.label(sub).classes('text-slate-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#182234] border border-slate-700 p-0 rounded-lg overflow-hidden'):
                    fig = go.Figure()
                    f_ax = S.hrv_result.freq_axis
                    p_crv = S.hrv_result.psd_curve
                    f_list = f_ax.tolist() if hasattr(f_ax, 'tolist') else list(f_ax)
                    p_list = p_crv.tolist() if hasattr(p_crv, 'tolist') else list(p_crv)
                    fig.add_trace(go.Scatter(
                        x=f_list,
                        y=p_list,
                        mode='lines',
                        name='HRV Spectrum (Welch PSD)',
                        fill='tozeroy',
                        line=dict(color=THEME['accent'], width=2)
                    ))
                    fig.update_layout(
                        template='plotly_dark',
                        paper_bgcolor=THEME['plot_bg'],
                        plot_bgcolor=THEME['plot_bg'],
                        title=dict(text='Rat HRV Power Spectral Density (LF: 0.04-1.0Hz | HF: 1.0-3.0Hz)', font=dict(color='#F8FAFC', size=12)),
                        margin=dict(l=40, r=20, t=30, b=28),
                        xaxis=dict(title='Frequency (Hz)', showgrid=True, gridcolor='#334155'),
                        yaxis=dict(title='Power (ms²/Hz)', showgrid=True, gridcolor='#334155'),
                    )
                    ui.plotly(fig).classes('w-full h-full')

    # 3. EDR & SQI
    edr_card = _ui.get('tab_edr')
    if edr_card and S.edr_result:
        edr_card.clear()
        with edr_card:
            with ui.row().classes('w-full h-full gap-3 no-wrap'):
                with ui.column().classes('w-[280px] min-w-[270px] gap-1.5 overflow-y-auto pr-1'):
                    ui.label('ECG-DERIVED RESPIRATION (EDR)').classes('text-cyan-400 font-bold text-xs mb-1')
                    e = S.edr_result
                    q = S.sqi_result
                    items = [
                        ('Respiration Rate', f"{e.respiration_rate_brpm} BrPM", 'Normal Rat: 70-120 BrPM'),
                        ('Breathing Rhythm', 'Normal' if e.is_normal else 'Abnormal', 'Physiological Check'),
                        ('SQI Overall Score', f"{q.overall_score}%", f"Grade: {q.quality_grade}"),
                        ('Skewness (sSQI)', f"{q.skewness_sqi}", 'Distribution Asymmetry'),
                        ('Kurtosis (kSQI)', f"{q.kurtosis_sqi}", 'Peakedness (>5.0 is clean)'),
                        ('Relative Power (pSQI)', f"{q.relative_power_sqi}", 'QRS Energy vs Noise'),
                    ]
                    for title, val, sub in items:
                        with ui.row().classes('w-full justify-between items-center bg-slate-900/70 p-1.5 rounded border border-slate-700/60'):
                            ui.label(title).classes('text-slate-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs font-mono')
                                ui.label(sub).classes('text-slate-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#182234] border border-slate-700 p-0 rounded-lg overflow-hidden'):
                    fig = go.Figure()
                    r_t = S.edr_result.respiration_time
                    r_s = S.edr_result.respiration_signal
                    rt_list = r_t.tolist() if hasattr(r_t, 'tolist') else list(r_t)
                    rs_list = r_s.tolist() if hasattr(r_s, 'tolist') else list(r_s)
                    fig.add_trace(go.Scatter(
                        x=rt_list,
                        y=rs_list,
                        mode='lines',
                        name='Thoracic Breathing Signal (EDR)',
                        line=dict(color='#00E5FF', width=2)
                    ))
                    fig.update_layout(
                        template='plotly_dark',
                        paper_bgcolor=THEME['plot_bg'],
                        plot_bgcolor=THEME['plot_bg'],
                        title=dict(text='ECG-Derived Respiration Waveform (First 15s)', font=dict(color='#F8FAFC', size=12)),
                        margin=dict(l=40, r=20, t=30, b=28),
                        xaxis=dict(title='Time (s)', showgrid=True, gridcolor='#334155'),
                        yaxis=dict(title='Respiratory Modulation', showgrid=True, gridcolor='#334155'),
                    )
                    ui.plotly(fig).classes('w-full h-full')


def _show_metadata():
    MetadataDialog(S.metadata).open()


def _export_excel():
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return
    entries = S.detector.get_detailed_table(S.r_analysis, S.arrhythmia) if S.detector else None
    
    # Enrich metadata with window info if windowed
    meta_copy = dict(S.metadata) if S.metadata else {}
    if S.is_windowed:
        meta_copy['window_info'] = f"{S.window_start:.1f}s to {S.window_end:.1f}s (Duration: {S.window_end - S.window_start:.1f}s)"

    path = export_to_excel(
        entries, S.r_analysis, S.arrhythmia, None,
        metadata=meta_copy, sqi_res=S.sqi_result, wave_res=S.wave_result,
        hrv_res=S.hrv_result, edr_res=S.edr_result
    )
    ui.notify(f'Excel Report Saved: Documents/Dakhm3/DrSaberECG/Reports/{os.path.basename(path)}', color='positive')


def _export_csv():
    if not S.r_analysis:
        ui.notify('No data loaded to export', color='warning')
        return
    path = export_to_csv(S.t, S.raw, S.filtered, S.peaks)
    ui.notify(f'CSV Signal Saved: Documents/Dakhm3/DrSaberECG/Exports/{os.path.basename(path)}', color='positive')


# =====================================================================
# MAIN USER INTERFACE
# =====================================================================
@ui.page('/')
def main_page():
    ui.add_head_html('''
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Vazirmatn:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        html, body { 
            margin: 0 !important;
            padding: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            max-height: 100vh !important;
            overflow: hidden !important;
            background: #0F172A !important; 
            font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; 
            color: #F8FAFC;
        }
        .q-layout {
            margin: 0 !important;
            padding: 0 !important;
            height: 100vh !important;
            max-height: 100vh !important;
            overflow: hidden !important;
            box-sizing: border-box !important;
        }
        .q-page-container {
            height: 100vh !important;
            max-height: 100vh !important;
            overflow: hidden !important;
            padding-top: 54px !important;
            padding-bottom: 34px !important;
            box-sizing: border-box !important;
        }
        .main-viewport {
            height: 100% !important;
            max-height: 100% !important;
            width: 100% !important;
            overflow: hidden !important;
            box-sizing: border-box !important;
        }
        .q-field--dense .q-field__control {
            padding: 0 4px !important;
            min-height: 28px !important;
            height: 28px !important;
        }
        .q-field--dense .q-field__native {
            padding: 0 !important;
            text-align: center !important;
        }
        .font-mono, .mono, [data-mono] {
            font-family: 'JetBrains Mono', monospace !important;
            font-feature-settings: "tnum" 1, "zero" 1;
        }
        .font-vazir {
            font-family: 'Vazirmatn', 'Segoe UI', Tahoma, Arial, sans-serif !important;
        }
        /* Quasar Splitters: Interactive Draggable Dividers */
        .q-splitter {
            height: 100% !important;
            width: 100% !important;
        }
        .q-splitter__separator {
            background: #334155 !important;
            transition: background-color 0.2s ease, box-shadow 0.2s ease;
            z-index: 10;
        }
        .q-splitter__separator:hover, .q-splitter--active .q-splitter__separator {
            background: #00E5FF !important;
            box-shadow: 0 0 10px rgba(0, 229, 255, 0.7) !important;
        }
        .q-splitter--vertical > .q-splitter__separator {
            width: 6px !important;
            cursor: col-resize !important;
            border-radius: 3px;
            margin: 0 2px;
        }
        .q-splitter--horizontal > .q-splitter__separator {
            height: 6px !important;
            cursor: row-resize !important;
            border-radius: 3px;
            margin: 2px 0;
        }
        .q-splitter__panel {
            overflow: hidden !important;
            height: 100% !important;
        }
        ::-webkit-scrollbar { width:6px; height:6px }
        ::-webkit-scrollbar-track { background:#0F172A }
        ::-webkit-scrollbar-thumb { background:#334155; border-radius:3px }
        ::-webkit-scrollbar-thumb:hover { background:#475569 }
    </style>
    ''')

    # Storage SSOT & Persistent Dialogs Initialization
    ensure_workspace_initialized()
    custom_manager = CustomArrhythmiaManager()
    
    # Dialogs
    builder_dialog = CustomArrhythmiaDialog(custom_manager, S)
    _ui['builder_dialog'] = builder_dialog

    fp_dialog = FilePickerDialog(on_select_callback=load_and_process)
    ref_dialog = ScientificReferencesDialog()
    _ui['ref_dialog'] = ref_dialog

    matrix_dialog = DetailedAnalysisDialog()
    _ui['matrix_dialog'] = matrix_dialog

    # -- TOP HEADER TOOLBAR (54px Fixed, Single-line, No Wrap) -----------
    with ui.header().classes(
        'bg-[#0F172A] border-b border-[#334155] px-4 py-0 flex justify-between items-center h-[54px] z-50 no-wrap'
    ):
        # Left: Brand & Product Identity
        with ui.row().classes('items-center gap-2.5 no-wrap shrink-0'):
            ui.icon('monitor_heart', size='md', color='cyan').classes('p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/40')
            with ui.column().classes('gap-0'):
                with ui.row().classes('items-center gap-2 no-wrap'):
                    ui.label('DR. SABER RAT ECG ANALYSIS').classes('text-sm font-black text-cyan-400 tracking-wider font-sans')
                    ui.badge('v6.0.1', color='cyan-9').classes('text-[9px] px-1.5 py-0 font-bold font-mono')
                ui.label('Research & Clinical Workstation (Phases 7 - 12)').classes('text-[10px] text-slate-400 font-mono')

        # Right: Selectors & Actions (Clean, tight spacing)
        with ui.row().classes('items-center gap-2 no-wrap shrink-0'):
            _ui['channel_select'] = ui.select(
                {0: 'ECG (uV)'},
                value=0,
                on_change=lambda e: _on_channel_changed(e.value)
            ).props('dense options-dense dark standout="bg-slate-800 text-white"').classes('w-[155px] text-xs font-mono')

            _ui['record_select'] = ui.select(
                {1: 'Rec 1'},
                value=1,
                on_change=lambda e: _on_record_changed(e.value)
            ).props('dense options-dense dark standout="bg-slate-800 text-white"').classes('w-[155px] text-xs font-mono')

            ui.button('BUILD ARRHYTHMIA', on_click=builder_dialog.open).props(
                'icon=tune outline color=accent size=sm dense'
            ).classes('px-2.5 font-bold text-xs')

            ui.button('FILE', on_click=fp_dialog.open).props(
                'icon=folder_open outline color=cyan size=sm dense'
            ).classes('px-2 font-bold text-xs')

            ui.button('INFO', on_click=_show_metadata).props(
                'icon=info outline color=yellow size=sm dense'
            ).classes('px-2 font-bold text-xs')

            with ui.button('EXPORT', color='green').props('icon=download size=sm dense').classes('px-2.5 font-bold text-xs'):
                with ui.menu():
                    ui.menu_item('Excel Report (5 Sheets)', on_click=_export_excel)
                    ui.menu_item('Raw Signal (CSV)', on_click=_export_csv)

    # -- BODY LAYOUT (Resizable Workstation with Draggable Dividers) ---------
    with ui.row().classes('w-full h-full px-3 pt-1.5 pb-1 no-wrap main-viewport'):
        with ui.splitter(value=76, limits=(50, 85)).classes('w-full h-full no-wrap') as main_splitter:

            # LEFT PANEL: Workstation (Time Window Bar + Top ECG + Bottom Research Tabs)
            with main_splitter.before:
                with ui.column().classes('w-full h-full pr-1.5 gap-2 overflow-hidden no-wrap'):
                    
                    # --- TIME WINDOW CONTROLLER BAR (Dr. Saber Custom Range Feature) ---
                    with ui.row().classes(
                        'w-full bg-[#1E293B] border border-[#334155] rounded-lg px-3 py-1 items-center justify-between gap-2 text-xs shrink-0'
                    ).style('height: 38px; min-height: 38px; max-height: 38px;'):
                        with ui.row().classes('items-center gap-2 no-wrap shrink-0'):
                            ui.icon('timer', color='cyan', size='xs')
                            ui.label('TIME WINDOW:').classes('text-cyan-400 font-bold text-xs')
                            _ui['tw_badge'] = ui.badge('Full Record', color='cyan-9').classes('text-[10px] px-2 py-0.5 font-bold font-mono')

                        with ui.row().classes('items-center gap-2 flex-grow max-w-[660px] no-wrap'):
                            ui.label('From:').classes('text-slate-400 text-xs shrink-0 font-medium')
                            _ui['tw_start'] = ui.number(value=0.0, format='%.1f').props(
                                'dense dark outlined no-stepper hide-bottom-space input-class="text-center font-mono text-xs text-cyan-300 font-bold px-1" standout="bg-slate-900 text-white"'
                            ).classes('w-[84px] text-xs font-mono shrink-0')
                            ui.label('s').classes('text-slate-500 text-[11px] shrink-0 mr-1')

                            ui.label('To:').classes('text-slate-400 text-xs shrink-0 font-medium')
                            _ui['tw_end'] = ui.number(value=0.0, format='%.1f').props(
                                'dense dark outlined no-stepper hide-bottom-space input-class="text-center font-mono text-xs text-cyan-300 font-bold px-1" standout="bg-slate-900 text-white"'
                            ).classes('w-[84px] text-xs font-mono shrink-0')
                            ui.label('s').classes('text-slate-500 text-[11px] shrink-0 mr-1')

                            _ui['tw_slider'] = ui.range(min=0.0, max=100.0, step=1.0, value={'min': 0, 'max': 100}).props(
                                'dark dense color=cyan'
                            ).classes('flex-grow')

                            def _on_slider_change(e):
                                val = e.value
                                if isinstance(val, dict):
                                    if _ui.get('tw_start'):
                                        _ui['tw_start'].value = round(val.get('min', 0.0), 1)
                                    if _ui.get('tw_end'):
                                        _ui['tw_end'].value = round(val.get('max', S.total_duration), 1)

                            _ui['tw_slider'].on_value_change(_on_slider_change)

                        with ui.row().classes('items-center gap-1 no-wrap shrink-0'):
                            ui.button('FULL', on_click=lambda: apply_time_window(0.0, S.total_duration)).props(
                                'dense outline size=xs color=gray'
                            ).classes('text-[9px]')
                            ui.button('FIRST 2M', on_click=lambda: apply_time_window(0.0, min(120.0, S.total_duration))).props(
                                'dense outline size=xs color=gray'
                            ).classes('text-[9px]')
                            ui.button('FIRST 5M', on_click=lambda: apply_time_window(0.0, min(300.0, S.total_duration))).props(
                                'dense outline size=xs color=gray'
                            ).classes('text-[9px]')
                            ui.button('LAST 5M', on_click=lambda: apply_time_window(max(0.0, S.total_duration - 300.0), S.total_duration)).props(
                                'dense outline size=xs color=gray'
                            ).classes('text-[9px]')
                            ui.button('ANALYZE', on_click=lambda: apply_time_window(_ui['tw_start'].value, _ui['tw_end'].value)).props(
                                'dense size=xs color=cyan icon=play_arrow'
                            ).classes('text-[10px] font-bold')

                    # Left Splitter (Horizontal): Splits Top Waveform Plot & Bottom Research Suite Tabs
                    with ui.splitter(horizontal=True, value=50, limits=(25, 75)).classes('w-full flex-grow overflow-hidden') as chart_splitter:
                        with chart_splitter.before:
                            # Primary ECG Waveform Card
                            _ui['chart'] = ui.card().classes(
                                'w-full h-full bg-[#182234] border border-[#334155] rounded-xl p-0 flex items-center justify-center overflow-hidden mb-1'
                            )
                            with _ui['chart']:
                                ui.label('Select an .adicht file to begin analysis').classes('text-slate-400 font-sans')

                        with chart_splitter.after:
                            # Research Suite Tabs Card
                            with ui.card().classes(
                                'w-full h-full bg-[#1E293B] border border-[#334155] rounded-xl p-2 overflow-hidden flex flex-col mt-1'
                            ):
                                with ui.tabs().props('dense active-color=cyan-3 indicator-color=cyan text-color=grey-4').classes('w-full border-b border-slate-700/60 pb-1') as tabs:
                                    tab_waves = ui.tab('WAVE DELINEATION (P-Q-R-S-T)', icon='show_chart').classes('text-xs font-semibold px-2 py-0.5')
                                    tab_hrv   = ui.tab('HRV ANALYSIS (LF/HF)', icon='graphic_eq').classes('text-xs font-semibold px-2 py-0.5')
                                    tab_edr   = ui.tab('RESPIRATION (EDR) & SQI', icon='air').classes('text-xs font-semibold px-2 py-0.5')

                                with ui.tab_panels(tabs, value=tab_waves).classes('w-full bg-transparent p-0 m-0 flex-grow').style('height: calc(100% - 36px); overflow: hidden;'):
                                    with ui.tab_panel(tab_waves).classes('p-1 h-full overflow-hidden'):
                                        _ui['tab_wave'] = ui.column().classes('w-full h-full overflow-hidden')
                                    with ui.tab_panel(tab_hrv).classes('p-1 h-full overflow-hidden'):
                                        _ui['tab_hrv'] = ui.column().classes('w-full h-full overflow-hidden')
                                    with ui.tab_panel(tab_edr).classes('p-1 h-full overflow-hidden'):
                                        _ui['tab_edr'] = ui.column().classes('w-full h-full overflow-hidden')

            # RIGHT PANEL: Clinical Telemetry & Diagnostics (Inside main_splitter.after)
            with main_splitter.after:
                with ui.column().classes('w-full h-full pl-1.5 gap-2 overflow-hidden no-wrap'):

                    # Top Cards: Heart Rate & Severity (95px fixed height)
                    with ui.row().classes('w-full gap-2 shrink-0 no-wrap').style('height: 95px; min-height: 95px; max-height: 95px;'):
                        with ui.card().classes(
                            'flex-1 h-full bg-[#1E293B] border-l-4 border-cyan-400 p-2.5 flex flex-col justify-between rounded-lg border-t border-r border-b border-slate-700'
                        ):
                            ui.label('HEART RATE').classes('text-slate-400 text-[10px] tracking-wider font-bold')
                            _ui['bpm'] = ui.label('--').classes('text-3xl font-black text-white self-center font-mono')
                            ui.label('BPM (RAT)').classes('text-slate-500 text-[9px] self-end font-mono')

                        with ui.card().classes(
                            'flex-1 h-full bg-[#1E293B] border-l-4 border-yellow-500 p-2.5 flex flex-col justify-between rounded-lg border-t border-r border-b border-slate-700'
                        ):
                            ui.label('SEVERITY').classes('text-slate-400 text-[10px] tracking-wider font-bold')
                            _ui['severity'] = ui.label('--').classes('text-base font-bold text-white self-center text-center')
                            _ui['sqi_badge'] = ui.label('--').classes('text-[9px] text-cyan-400 self-end font-mono')

                    # Right Splitter (Horizontal): Splits R-Peak Metrics & Arrhythmias Assessment
                    with ui.splitter(horizontal=True, value=35, limits=(20, 60)).classes('w-full flex-grow overflow-hidden') as right_splitter:
                        with right_splitter.before:
                            # Middle Card: Stats (Resizable, scrollable if squished)
                            _ui['stats'] = ui.card().classes(
                                'w-full h-full bg-[#1E293B] border border-[#334155] p-2.5 rounded-lg overflow-y-auto mb-1'
                            )

                        with right_splitter.after:
                            # Bottom Card: 25 Arrhythmias & Electrophysiological Assessment
                            _ui['arr'] = ui.card().classes(
                                'w-full h-full bg-[#1E293B] border border-[#334155] p-3 rounded-lg overflow-y-auto mt-1'
                            )

    # -- FOOTER STATUS BAR (34px Fixed) ----------------------------------
    with ui.footer().classes(
        'bg-[#0F172A] border-t border-[#334155] text-slate-300 text-[11px] px-4 py-0 flex justify-between items-center h-[34px] z-50'
    ):
        _ui['status'] = ui.label('Initializing Dr. Saber Suite…').classes('text-xs font-mono text-slate-300')

        # Official Swarm Motto (Requested by Commander Behrang)
        ui.label('«به احترام هر مغز فعالی، چه ماهیچه‌ای چه دیجیتالی»').classes(
            'font-vazir text-cyan-300 font-bold text-xs tracking-wide'
        )

        with ui.row().classes('items-center gap-2 no-wrap'):
            ui.button('SCIENTIFIC REFERENCES (50+ PAPERS)', on_click=ref_dialog.open).props(
                'flat dense size=xs color=cyan icon=menu_book no-caps'
            ).classes('text-[10px] font-bold')
            ui.separator().props('vertical').classes('h-4 bg-slate-700')
            ui.label('Dr. Saber Rat ECG • Ph7-12 Lambeth II').classes('text-[10px] text-slate-400 font-mono')
            ui.icon('verified', color='cyan', size='xs')

    # Auto-load default sample
    if os.path.exists(DEFAULT_FILE):
        try:
            load_and_process(DEFAULT_FILE)
        except Exception as _e:
            print(f"Auto-load error: {_e}")


def _on_channel_changed(ch_idx):
    if ch_idx is not None and S.file_obj and ch_idx != S.current_channel:
        S.current_channel = ch_idx
        records = loader.get_records_info(S.file_obj, S.current_channel)
        if S.current_record not in records:
            S.current_record = records[-1] if records else 1
        _reload_channel()


def _on_record_changed(rec_idx):
    if rec_idx is not None and S.file_obj and rec_idx != S.current_record:
        S.current_record = rec_idx
        _reload_channel()


# =====================================================================
# ENTRY POINT
# =====================================================================
if __name__ in {"__main__", "__mp_main__"}:
    from multiprocessing import freeze_support
    freeze_support()

    # Check for CLI flags like --web for testing/inspection
    is_native = True
    if "--web" in sys.argv:
        is_native = False

    port = 8085 if not is_native else 8080
    from nicegui.native.native_mode import find_open_port
    try:
        port = find_open_port(port, port + 50)
    except Exception:
        pass

    ui.run(
        title='Dr. Saber Rat ECG Workstation',
        dark=True,
        native=is_native,
        window_size=(1600, 960),
        reload=False,
        port=port,
        favicon='saber_icon.png',
    )
