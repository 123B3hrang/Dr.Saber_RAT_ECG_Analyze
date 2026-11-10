"""
Saber Rat ECG Analysis Tool - Advanced Research & Diagnostics Suite (Phases 7 - 12)
==================================================================================
Native desktop application for rat ECG signal analysis.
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

# =====================================================================
# CONFIGURATION & THEME
# =====================================================================
THEME = {
    'primary':   '#00F0FF',
    'secondary': '#FF0055',
    'accent':    '#00FF66',
    'bg':        '#12151E',
    'card':      '#1A1E2E',
    'header':    '#161926',
    'border':    '#2A324B',
    'text':      '#E2E8F0',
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
# FILE PICKER DIALOG (Local Browser)
# =====================================================================
class FilePickerDialog(ui.dialog):
    def __init__(self, on_select_callback):
        super().__init__()
        self._on_select = on_select_callback
        self._cur_path  = os.getcwd()

        with self, ui.card().classes(
            f"w-[660px] max-h-[540px] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['primary']}] p-4 gap-2"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('Open ADInstruments LabChart File (.adicht)').classes(
                    'text-lg font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props(
                    'flat round dense color=white')

            ui.separator().classes('bg-gray-700')
            self._crumbs = ui.row().classes('w-full gap-0 flex-wrap items-center')
            self._flist = ui.column().classes(
                'w-full overflow-y-auto p-1'
            ).style('max-height: 380px')

    def open(self):
        self._cur_path = os.getcwd()
        self._rebuild()
        super().open()

    def _rebuild(self):
        self._crumbs.clear()
        self._flist.clear()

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
                    running = running.rstrip('/') + '/' + part

                target = running

                def make_crumb_cb(p):
                    return lambda: self._navigate_to(p)

                ui.button(
                    part or '/', on_click=make_crumb_cb(target)
                ).props('flat dense size=sm color=cyan').classes('px-1 min-w-0 text-xs')
                if i < len(parts) - 1:
                    ui.label('/').classes('text-gray-500 text-xs')

        with self._flist:
            parent = os.path.dirname(self._cur_path)
            if parent and parent != self._cur_path:
                with ui.row().classes(
                    'w-full items-center p-1.5 hover:bg-gray-800 rounded cursor-pointer gap-2'
                ).on('click', lambda: self._navigate_to(parent)):
                    ui.icon('arrow_upward', color='gray', size='xs')
                    ui.label('.. (parent directory)').classes('text-gray-400 text-xs')

            try:
                entries = sorted(os.scandir(self._cur_path), key=lambda e: (not e.is_dir(), e.name.lower()))
            except PermissionError:
                ui.label('Permission Denied').classes('text-red-400 italic text-xs')
                return

            for ent in entries:
                if ent.is_dir():
                    if ent.name.startswith('.') and ent.name not in ('.', '..'):
                        continue
                    dpath = ent.path

                    def make_dir_cb(p):
                        return lambda: self._navigate_to(p)

                    with ui.row().classes(
                        'w-full items-center p-1.5 hover:bg-gray-800 rounded cursor-pointer gap-2'
                    ).on('click', make_dir_cb(dpath)):
                        ui.icon('folder', color='amber', size='xs')
                        ui.label(ent.name).classes('text-white text-xs')

                elif ent.is_file() and ent.name.lower().endswith('.adicht'):
                    fpath = ent.path

                    def make_file_cb(p):
                        return lambda: self._choose(p)

                    with ui.row().classes(
                        'w-full items-center p-1.5 hover:bg-cyan-950/60 rounded cursor-pointer '
                        'justify-between border-b border-gray-800/40'
                    ).on('click', make_file_cb(fpath)):
                        with ui.row().classes('items-center gap-2'):
                            ui.icon('insert_chart', color='cyan', size='xs')
                            ui.label(ent.name).classes('text-cyan-300 font-mono text-xs')
                        sz = ent.stat().st_size / (1024 * 1024)
                        ui.label(f"{sz:.1f} MB").classes('text-gray-500 text-[10px]')

    def _navigate_to(self, path):
        if os.path.exists(path) and os.path.isdir(path):
            self._cur_path = path
            self._rebuild()

    def _choose(self, path):
        self.close()
        if self._on_select:
            self._on_select(path)


# =====================================================================
# METADATA MODAL (File & Channels Inspector)
# =====================================================================
class MetadataDialog(ui.dialog):
    def __init__(self, metadata: dict):
        super().__init__()
        with self, ui.card().classes(
            f"w-[640px] max-w-[90vw] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['primary']}] p-4 gap-3"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('LabChart File Metadata').classes('text-lg font-bold text-cyan-400')
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            ui.separator().classes('bg-gray-700')

            if metadata:
                with ui.column().classes('w-full gap-1.5 text-xs'):
                    with ui.row().classes('w-full justify-between'):
                        ui.label('File:').classes('text-gray-400')
                        ui.label(metadata.get('file_name', 'N/A')).classes('font-bold text-white')
                    with ui.row().classes('w-full justify-between'):
                        ui.label('Size:').classes('text-gray-400')
                        ui.label(f"{metadata.get('file_size_mb', 0)} MB").classes('text-white')
                    with ui.row().classes('w-full justify-between'):
                        ui.label('Channels Count:').classes('text-gray-400')
                        ui.label(str(metadata.get('n_channels', 0))).classes('text-white font-bold')
                    with ui.row().classes('w-full justify-between'):
                        ui.label('Total Records:').classes('text-gray-400')
                        ui.label(str(metadata.get('n_records', 0))).classes('text-white font-bold')
                    with ui.row().classes('w-full justify-between'):
                        ui.label('Default Duration:').classes('text-gray-400')
                        ui.label(f"{metadata.get('duration_seconds', 0):.2f} s").classes('text-white')
                    with ui.row().classes('w-full justify-between'):
                        ui.label('Sampling Rate:').classes('text-gray-400')
                        ui.label(f"{metadata.get('sampling_rate', 1000)} Hz").classes('text-cyan-400 font-bold')

                ui.separator().classes('bg-gray-800 my-1')

                with ui.row().classes('w-full gap-3'):
                    with ui.column().classes('flex-1 gap-1'):
                        ui.label('Channels / Tracks:').classes('text-cyan-400 font-bold text-xs')
                        with ui.column().classes('w-full max-h-[140px] overflow-y-auto gap-1'):
                            for ch in metadata.get('channels_info', []):
                                with ui.row().classes('w-full justify-between bg-gray-900/40 p-2 rounded text-xs'):
                                    ui.label(f"#{ch['index']+1}: {ch['name']}").classes('font-bold text-white')
                                    ui.label(f"{ch['units']} | {ch['fs']}Hz").classes('text-gray-400')

                    with ui.column().classes('flex-1 gap-1'):
                        ui.label('Records / Blocks:').classes('text-cyan-400 font-bold text-xs')
                        with ui.column().classes('w-full max-h-[140px] overflow-y-auto gap-1'):
                            for r in metadata.get('records_info', []):
                                with ui.row().classes('w-full justify-between bg-gray-900/40 p-2 rounded text-xs'):
                                    ui.label(f"Rec {r['index']}").classes('font-bold text-white')
                                    ui.label(f"{r['duration_str']} ({r['samples']:,} pts)").classes('text-gray-400')

                if metadata.get('comments'):
                    ui.separator().classes('bg-gray-800 my-1')
                    ui.label('Comments & Annotations:').classes('text-cyan-400 font-bold text-xs')
                    for c in metadata['comments']:
                        ui.label(f"• {c}").classes('text-gray-300 text-xs')
            else:
                ui.label('No metadata loaded').classes('text-gray-500 italic')


# =====================================================================
# DETAILED ARRHYTHMIA MODAL & BURDEN MATRIX
# =====================================================================
class DetailedAnalysisDialog(ui.dialog):
    def __init__(self):
        super().__init__()
        self._all_rows = []

        with self, ui.card().classes(
            f"w-[1280px] max-w-[97vw] h-[840px] max-h-[95vh] bg-[{THEME['card']}] "
            f"text-white border border-[{THEME['primary']}] p-4 flex flex-col gap-3"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('analytics', color='cyan', size='md')
                    with ui.column().classes('gap-0'):
                        ui.label('25 Rat Arrhythmias Assessment Matrix').classes(
                            'text-xl font-bold text-cyan-400')
                        ui.label('Arrhythmia Burden Suite, Lambeth Conventions II (Curtis & Walker), and K>=3 Noise Gate').classes(
                            'text-xs text-gray-400')
                
                with ui.row().classes('items-center gap-3'):
                    self._score_badge = ui.badge('Lambeth Score: --', color='green').classes('text-xs px-2.5 py-1 font-bold')
                    self._count_badge = ui.badge('25 items', color='blue-grey-8').classes('text-xs px-2 py-1')
                    self._search_input = ui.input(placeholder='Search arrhythmia, category, status...').props(
                        'dense dark outlined clearable debounce="100"'
                    ).classes('w-[260px] text-xs')
                    ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            ui.separator().classes('bg-gray-700')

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

            self._table.add_slot('body-cell-Status', '''
                <q-td :props="props">
                    <q-badge :color="props.row.status_color || 'green'" :label="props.value" />
                </q-td>
            ''')
            
            self._table.add_slot('body-cell-Category', '''
                <q-td :props="props">
                    <q-badge color="blue-grey-9" text-color="cyan-2" :label="props.value" />
                </q-td>
            ''')

            self._table.add_slot('body-cell-Burden', '''
                <q-td :props="props">
                    <span :class="props.row.burden_val >= 10.0 ? 'text-red font-bold' : props.row.burden_val > 0 ? 'text-cyan font-bold' : 'text-gray-400'">{{ props.value }}</span>
                </q-td>
            ''')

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


# =====================================================================
# SCIENTIFIC REFERENCES MODAL (50+ Peer-Reviewed Papers with Links)
# =====================================================================
class ScientificReferencesDialog(ui.dialog):
    def __init__(self):
        super().__init__()
        with self, ui.card().classes(
            f"w-[1280px] max-w-[97vw] h-[840px] max-h-[95vh] bg-[{THEME['card']}] "
            f"text-white border border-[{THEME['primary']}] p-4 flex flex-col gap-3"
        ):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('menu_book', color='cyan', size='md')
                    with ui.column().classes('gap-0'):
                        ui.label('Scientific References & Evidence Dossier (50+ Papers)').classes(
                            'text-xl font-bold text-cyan-400')
                        ui.label('International Guidelines, Biophysical Rat Standards & Peer-Reviewed Literature with Direct Links').classes(
                            'text-xs text-gray-400')

                with ui.row().classes('items-center gap-3'):
                    badge = ui.badge(f"{len(SCIENTIFIC_PAPERS)} papers", color='cyan-9').classes('text-xs px-2.5 py-1')
                    search = ui.input(placeholder='Search papers, authors, guidelines...').props(
                        'dense dark outlined clearable debounce="100"'
                    ).classes('w-[280px] text-xs')
                    ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            ui.separator().classes('bg-gray-700')

            all_rows = []
            for p in SCIENTIFIC_PAPERS:
                all_rows.append({
                    'id': p['id'],
                    'category': p['category'],
                    'authors': p['authors'],
                    'year': p['year'],
                    'title': p['title'],
                    'journal': p['journal'],
                    'url': p.get('url', '#'),
                    'relevance': p['relevance']
                })

            cols = [
                {'name': 'id',        'label': '#',                  'field': 'id',        'sortable': True,  'align': 'center', 'style': 'width:40px; font-weight:bold;'},
                {'name': 'category',  'label': 'Pillar Category',    'field': 'category',  'sortable': True,  'align': 'left',   'style': 'min-width:130px;'},
                {'name': 'authors',   'label': 'Authors',            'field': 'authors',   'sortable': True,  'align': 'left',   'style': 'min-width:140px; font-weight:bold;'},
                {'name': 'year',      'label': 'Year',               'field': 'year',      'sortable': True,  'align': 'center', 'style': 'width:60px;'},
                {'name': 'title',     'label': 'Publication Title (Click to Open)', 'field': 'title', 'sortable': True, 'align': 'left', 'style': 'min-width:260px;'},
                {'name': 'journal',   'label': 'Journal / Standard', 'field': 'journal',   'sortable': True,  'align': 'left',   'style': 'min-width:170px; font-style:italic;'},
                {'name': 'link',      'label': 'Web Link',           'field': 'url',       'sortable': False, 'align': 'center', 'style': 'width:90px;'},
                {'name': 'relevance', 'label': 'Biophysical Relevance in SaberECG', 'field': 'relevance', 'sortable': False, 'align': 'left', 'style': 'min-width:250px; font-size:11px; color:#A5F3FC;'}
            ]

            table = ui.table(
                columns=cols,
                rows=list(all_rows),
                row_key='id',
                pagination={'rowsPerPage': 50}
            ).classes('w-full flex-grow overflow-y-auto').style('max-height: 680px;').props(
                'dark flat dense bordered separator=cell wrap-cells'
            )

            table.add_slot('body-cell-category', '''
                <q-td :props="props">
                    <q-badge color="blue-grey-9" text-color="cyan-3" :label="props.value" />
                </q-td>
            ''')
            table.add_slot('body-cell-year', '''
                <q-td :props="props">
                    <q-badge color="grey-9" text-color="amber-3" :label="String(props.value)" />
                </q-td>
            ''')
            table.add_slot('body-cell-title', '''
                <q-td :props="props">
                    <a :href="props.row.url" target="_blank" class="text-cyan-300 hover:text-white underline font-semibold cursor-pointer" title="Click to open paper online">{{ props.value }}</a>
                </q-td>
            ''')
            table.add_slot('body-cell-link', '''
                <q-td :props="props">
                    <q-btn flat dense size="xs" color="cyan" icon="open_in_new" label="OPEN" :href="props.value" target="_blank" />
                </q-td>
            ''')

            def on_filter(e):
                q = (e.value or '').strip().lower()
                if not q:
                    table.rows = list(all_rows)
                    badge.set_text(f'{len(all_rows)} papers')
                else:
                    filtered = [
                        r for r in all_rows
                        if q in r['category'].lower()
                        or q in r['authors'].lower()
                        or q in str(r['year'])
                        or q in r['title'].lower()
                        or q in r['journal'].lower()
                        or q in r['relevance'].lower()
                    ]
                    table.rows = filtered
                    badge.set_text(f'{len(filtered)} / {len(all_rows)}')
                table.update()

            search.on_value_change(on_filter)


class CustomArrhythmiaDialog(ui.dialog):
    """
    Interactive Custom Arrhythmia Builder & Research Studio (Dr. Saber Laboratory).
    Implements multi-parametric predicate rule engine aligned with DSI Ponemah & Lambeth Conventions II.
    Persists definitions to Documents/Dakhm3/DrSaberECG/CustomArrhythmias/custom_rules.json.
    """
    def __init__(self, manager: CustomArrhythmiaManager):
        super().__init__()
        self.manager = manager
        self.active_rule_id = None
        
        with self, ui.card().classes(
            'w-[1360px] max-w-[98vw] h-[870px] max-h-[96vh] bg-[#0B0F19] text-white '
            'border border-cyan-500/40 p-4 flex flex-col gap-3 rounded-2xl shadow-2xl overflow-hidden'
        ):
            # HEADER
            with ui.row().classes('w-full justify-between items-center border-b border-slate-800 pb-2'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('tune', color='cyan', size='md').classes('p-1.5 bg-cyan-950/60 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Custom Arrhythmia Builder & Research Studio').classes(
                            'text-lg font-black text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('Multi-Parametric Predicate Engine (DSI Ponemah & Lambeth Conventions II Standards)').classes(
                            'text-[11px] text-slate-400 font-mono'
                        )

                with ui.row().classes('items-center gap-3'):
                    with ui.row().classes('items-center gap-1.5 px-3 py-1 bg-slate-900 border border-slate-700/80 rounded-lg'):
                        ui.icon('folder_special', color='amber', size='xs')
                        ui.label('Documents/Dakhm3/DrSaberECG/CustomArrhythmias/').classes('text-[11px] text-slate-300 font-mono')
                    ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            # BODY (2 COLUMNS)
            with ui.row().classes('w-full flex-grow gap-4 overflow-hidden'):
                
                # LEFT COLUMN: Rule Criteria Formulation (580px width, scrollable)
                with ui.column().classes('w-[580px] h-full gap-3 overflow-y-auto pr-1'):
                    with ui.card().classes('w-full bg-[#111827]/90 border border-slate-800 p-3.5 rounded-xl flex flex-col gap-3'):
                        
                        # Section 1: Identification & Mandatory Core (5 Fields)
                        with ui.row().classes('w-full justify-between items-center'):
                            ui.label('1. Core Identity & Dimensions (Mandatory)').classes('text-xs font-bold text-cyan-300 tracking-wider uppercase')
                            ui.badge('5 Mandatory Fields', color='cyan-9').classes('text-[10px] px-2 py-0.5 font-bold')

                        with ui.row().classes('w-full gap-2'):
                            self.input_name = ui.input('Rule Name', value='Post-Ischemia Premature Ectopy').props(
                                'outlined dense dark placeholder="e.g. Ventricular Couplet"'
                            ).classes('flex-grow text-xs')
                            
                            self.select_cat = ui.select(
                                ['Ventricular', 'Atrial', 'Sinus', 'AV_Block', 'ST_QT', 'Critical'],
                                value='Ventricular', label='Category'
                            ).props('outlined dense dark options-dense').classes('w-[160px] text-xs')

                        with ui.row().classes('w-full gap-2'):
                            self.select_mode = ui.select(
                                ['BEAT_EPISODIC', 'RHYTHM_CONTINUOUS', 'MORPHOLOGY_INTERVAL'],
                                value='BEAT_EPISODIC', label='Evaluation Mode'
                            ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                            self.select_burden = ui.select(
                                ['BEAT_BURDEN_PERCENT', 'TEMPORAL_BURDEN_PERCENT', 'MORPHOLOGY_DEVIATION'],
                                value='BEAT_BURDEN_PERCENT', label='Burden Metric'
                            ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                        ui.separator().classes('bg-slate-800 my-1')

                        # Section 2: Primary Thresholds & Physiological Bounds
                        ui.label('2. Physiological Triggers & Bounds').classes('text-xs font-bold text-emerald-400 tracking-wider uppercase')

                        with ui.row().classes('w-full gap-2'):
                            self.num_hr_min = ui.number('Min Heart Rate (BPM)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 220"'
                            ).classes('w-1/2 text-xs')
                            self.num_hr_max = ui.number('Max Heart Rate (BPM)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 650"'
                            ).classes('w-1/2 text-xs')

                        with ui.row().classes('w-full gap-2'):
                            self.num_cv_min = ui.number('Min CV% (Irregularity)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 15.0"'
                            ).classes('w-1/2 text-xs')
                            self.num_cv_max = ui.number('Max CV% (Regularity)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 5.0"'
                            ).classes('w-1/2 text-xs')

                        with ui.row().classes('w-full gap-2'):
                            self.num_pause = ui.number('Max Conduction Pause (ms)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 600"'
                            ).classes('w-1/2 text-xs')
                            self.num_premature = ui.number('Premature Ratio (RR/mean)', value=0.75).props(
                                'outlined dense dark clearable placeholder="e.g. 0.75"'
                            ).classes('w-1/2 text-xs')

                        with ui.row().classes('w-full gap-2 items-center justify-between'):
                            self.chk_comp = ui.checkbox('Require Compensatory Pause', value=True).props(
                                'dark dense color=cyan'
                            ).classes('text-xs text-slate-300')
                            self.select_regular = ui.select(
                                ['ANY', 'MUST BE REGULAR', 'MUST BE IRREGULAR'],
                                value='ANY', label='Regularity Check'
                            ).props('outlined dense dark options-dense').classes('w-[180px] text-xs')

                        with ui.row().classes('w-full gap-2'):
                            self.num_amp = ui.number('Min Amplitude (uV)', value=None).props(
                                'outlined dense dark clearable placeholder="e.g. 20.0"'
                            ).classes('w-1/2 text-xs')
                            self.num_k_gate = ui.number('Cluster K-Gate (Min Events)', value=3).props(
                                'outlined dense dark'
                            ).classes('w-1/2 text-xs')

                        # Section 3: Advanced Accordion (Lambeth II, Pattern & Scoring)
                        with ui.expansion('🔬 Advanced Morphology & Scoring (Lambeth II)', icon='science').classes(
                            'w-full border border-slate-800 rounded-lg bg-slate-950/40 text-xs'
                        ):
                            with ui.column().classes('w-full gap-2 p-1'):
                                with ui.row().classes('w-full gap-2'):
                                    self.select_pattern = ui.select(
                                        ['ISOLATED', 'COUPLET', 'SALVO', 'BIGEMINY', 'TRIGEMINY', 'RUN'],
                                        value='ISOLATED', label='Pattern Structure'
                                    ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                                    self.num_consec = ui.number('Min Consecutive Beats', value=1).props(
                                        'outlined dense dark'
                                    ).classes('w-1/2 text-xs')

                                with ui.row().classes('w-full gap-2'):
                                    self.select_severity = ui.select(
                                        ['Normal', 'Mild', 'Moderate', 'Severe', 'Critical'],
                                        value='Moderate', label='Severity'
                                    ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                                    self.num_lambeth = ui.number('Curtis-Walker Score (0-6)', value=1, min=0, max=6).props(
                                        'outlined dense dark'
                                    ).classes('w-1/2 text-xs')

                                self.input_desc = ui.textarea(
                                    'Biophysical / ISI Publication Notes',
                                    placeholder='Physiological mechanism, drug condition (e.g. Isoproterenol, Testosterone)...'
                                ).props('outlined dense dark rows=2').classes('w-full text-xs')

                        # ACTION BUTTONS
                        with ui.row().classes('w-full gap-2 mt-1'):
                            self.btn_test = ui.button(
                                'TEST ON CURRENT SIGNAL / WINDOW', on_click=self.test_current_rule
                            ).props('icon=science color=cyan unelevated no-caps').classes('flex-grow font-bold text-xs py-2')

                            self.btn_save = ui.button(
                                'SAVE TO LIBRARY', on_click=self.save_current_rule
                            ).props('icon=save color=green unelevated no-caps').classes('font-bold text-xs px-4')

                        with ui.row().classes('w-full gap-2 justify-between items-center text-xs'):
                            with ui.row().classes('items-center gap-1'):
                                ui.label('Presets:').classes('text-slate-400 text-[11px]')
                                for tpl in DEFAULT_TEMPLATES[:3]:
                                    ui.button(
                                        tpl.name.split()[0],
                                        on_click=lambda t=tpl: self.load_rule_to_form(t)
                                    ).props('flat dense size=xs color=cyan-3 no-caps').classes('text-[10px]')

                            ui.button('Reset Form', on_click=self.reset_form).props(
                                'flat dense size=xs color=grey no-caps icon=refresh'
                            )

                # RIGHT COLUMN: Live Test Result Card + Saved Rules Table (Flex-Grow)
                with ui.column().classes('flex-grow h-full gap-3 overflow-y-auto pl-1'):
                    
                    # Top: LIVE EVALUATION VERDICT CARD
                    self.result_card = ui.card().classes(
                        'w-full bg-[#111827]/90 border border-slate-800 p-4 rounded-xl flex flex-col gap-2.5 transition-all'
                    )
                    self._render_empty_result()

                    # Bottom: SAVED RULES LIBRARY
                    with ui.card().classes('w-full flex-grow bg-[#111827]/90 border border-slate-800 p-3.5 rounded-xl flex flex-col gap-2'):
                        with ui.row().classes('w-full justify-between items-center'):
                            with ui.row().classes('items-center gap-2'):
                                ui.icon('library_books', color='cyan', size='sm')
                                ui.label('Saved Rules Library (Persistent in Documents)').classes('text-xs font-bold text-cyan-400')
                            
                            self.rules_count_badge = ui.badge(f"{len(self.manager.rules)} rules", color='slate-800').classes(
                                'text-[10px] px-2 py-0.5 border border-slate-700'
                            )

                        # Rules Table
                        table_cols = [
                            {'name': 'name',     'label': 'Arrhythmia Name',  'field': 'name',     'align': 'left',   'sortable': True, 'style': 'font-weight:bold; color:#E2E8F0;'},
                            {'name': 'category', 'label': 'Category',         'field': 'category', 'align': 'center', 'sortable': True},
                            {'name': 'mode',     'label': 'Mode',             'field': 'mode',     'align': 'center'},
                            {'name': 'severity', 'label': 'Severity',         'field': 'severity', 'align': 'center'},
                            {'name': 'lambeth',  'label': 'Lambeth',          'field': 'lambeth',  'align': 'center'},
                            {'name': 'actions',  'label': 'Actions',          'field': 'id',       'align': 'center', 'style': 'width:120px;'}
                        ]
                        
                        self.table_rows = []
                        for r in self.manager.rules:
                            self.table_rows.append({
                                'id': r.id,
                                'name': r.name,
                                'category': r.category,
                                'mode': r.evaluation_mode,
                                'severity': r.severity,
                                'lambeth': f"{r.curtis_walker_score}/6",
                                'rule_obj': r
                            })

                        self.rules_table = ui.table(
                            columns=table_cols,
                            rows=self.table_rows,
                            row_key='id',
                            pagination={'rowsPerPage': 5}
                        ).props('dark flat dense bordered wrap-cells').classes('w-full flex-grow')

                        self.rules_table.add_slot('body-cell-category', '''
                            <q-td :props="props">
                                <q-badge color="blue-grey-9" text-color="cyan-3" :label="props.value" />
                            </q-td>
                        ''')
                        self.rules_table.add_slot('body-cell-severity', '''
                            <q-td :props="props">
                                <q-badge :color="props.value === 'Critical' ? 'red-9' : props.value === 'Severe' ? 'deep-orange-9' : 'amber-9'" :label="props.value" />
                            </q-td>
                        ''')
                        self.rules_table.add_slot('body-cell-actions', '''
                            <q-td :props="props">
                                <div class="row items-center justify-center q-gutter-xs">
                                    <q-btn flat dense size="xs" color="cyan" icon="play_arrow" label="Test" @click="() => $parent.$emit('test_rule', props.row.id)" />
                                    <q-btn flat dense size="xs" color="red-4" icon="delete" @click="() => $parent.$emit('delete_rule', props.row.id)" />
                                </div>
                            </q-td>
                        ''')

                        self.rules_table.on('test_rule', lambda e: self.on_table_test_rule(e.args))
                        self.rules_table.on('delete_rule', lambda e: self.on_table_delete_rule(e.args))

    def _render_empty_result(self):
        self.result_card.clear()
        with self.result_card:
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('Live Evaluation Output').classes('text-xs font-bold text-slate-400 uppercase tracking-wider')
                ui.badge('Awaiting Evaluation', color='slate-800').classes('text-[10px] text-slate-400')
            with ui.column().classes('w-full items-center justify-center p-6 text-slate-500 gap-1'):
                ui.icon('science', size='lg', color='slate-700')
                ui.label('Configure criteria on the left and click "TEST ON CURRENT SIGNAL / WINDOW"').classes('text-xs')
                ui.label('Evaluates against active rat ECG recording or time window in real time.').classes('text-[10px] text-slate-600')

    def _build_rule_from_form(self) -> CustomArrhythmiaRule:
        rule_id = self.active_rule_id or f"rule_{int(datetime.datetime.now().timestamp())}"
        name = (self.input_name.value or "Custom Rule").strip()
        cat = self.select_cat.value or "Ventricular"
        mode = self.select_mode.value or "BEAT_EPISODIC"
        burden = self.select_burden.value or "BEAT_BURDEN_PERCENT"

        def _to_float(v):
            if v is None or v == "":
                return None
            try:
                return float(v)
            except Exception:
                return None

        def _to_int(v, default=1):
            if v is None or v == "":
                return default
            try:
                return int(v)
            except Exception:
                return default

        reg_val = None
        if self.select_regular.value == 'MUST BE REGULAR':
            reg_val = True
        elif self.select_regular.value == 'MUST BE IRREGULAR':
            reg_val = False

        return CustomArrhythmiaRule(
            id=rule_id,
            name=name,
            category=cat,
            evaluation_mode=mode,
            burden_metric_type=burden,
            hr_min=_to_float(self.num_hr_min.value),
            hr_max=_to_float(self.num_hr_max.value),
            rr_cv_min=_to_float(self.num_cv_min.value),
            rr_cv_max=_to_float(self.num_cv_max.value),
            max_rr_pause_ms=_to_float(self.num_pause.value),
            premature_ratio=_to_float(self.num_premature.value),
            compensatory_pause=bool(self.chk_comp.value),
            require_regular=reg_val,
            qrs_amp_min_uv=_to_float(self.num_amp.value),
            min_event_count=_to_int(self.num_k_gate.value, 3),
            pattern_structure=str(self.select_pattern.value or "ISOLATED"),
            min_consecutive_beats=_to_int(self.num_consec.value, 1),
            severity=str(self.select_severity.value or "Moderate"),
            curtis_walker_score=_to_int(self.num_lambeth.value, 0),
            medical_description=(self.input_desc.value or "").strip(),
            description=f"{cat} arrhythmia rule tested by Dr. Saber"
        )

    def test_current_rule(self):
        if S.r_analysis is None or S.filtered is None:
            ui.notify('Please open and load an ECG file first to test arrhythmia rules.', color='warning')
            return
            
        rule = self._build_rule_from_form()
        res = self.manager.evaluate_rule(rule, S.r_analysis, S.filtered, S.fs)
        self._render_evaluation_result(res)
        
        status_color = 'positive' if res.status == 'DETECTED' else 'warning' if 'Suspected' in res.status else 'info'
        ui.notify(f"Evaluated '{rule.name}': {res.status} ({res.event_count} events, {res.burden_pct:.1f}% burden)", color=status_color)

    def _render_evaluation_result(self, res: CustomRuleEvaluationResult):
        self.result_card.clear()
        with self.result_card:
            is_detected = res.status == 'DETECTED'
            is_suspected = 'Suspected' in res.status
            border_cls = 'border-emerald-500 shadow-[0_0_20px_rgba(16,185,129,0.2)]' if is_detected else (
                'border-amber-500 shadow-[0_0_20px_rgba(245,158,11,0.2)]' if is_suspected else 'border-slate-700'
            )
            badge_color = 'emerald-9' if is_detected else ('amber-9' if is_suspected else 'slate-800')
            status_text_color = 'text-emerald-400' if is_detected else ('text-amber-400' if is_suspected else 'text-slate-400')
            icon_name = 'verified' if is_detected else ('warning' if is_suspected else 'do_not_disturb_on')

            self.result_card.classes(remove='border-emerald-500 border-amber-500 border-slate-700 border-slate-800 shadow-[0_0_20px_rgba(16,185,129,0.2)] shadow-[0_0_20px_rgba(245,158,11,0.2)]')
            self.result_card.classes(border_cls)

            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon(icon_name, size='sm').classes(status_text_color)
                    ui.label(res.rule.name).classes('text-sm font-bold text-white')
                
                with ui.row().classes('items-center gap-2'):
                    win_label = f"Window: {S.window_start:.1f}s - {S.window_end:.1f}s" if S.is_windowed else "Full Record"
                    ui.badge(win_label, color='slate-800').classes('text-[10px] text-cyan-300 font-mono px-2 py-0.5 border border-cyan-800')
                    ui.badge(res.status, color=badge_color).classes('text-xs font-black px-2.5 py-1')

            # Quantitative metrics grid
            with ui.grid(columns=4).classes('w-full gap-2 bg-slate-900/60 p-2.5 rounded-lg text-center my-1'):
                with ui.column().classes('gap-0 items-center'):
                    ui.label('EVENTS COUNT').classes('text-[9px] text-slate-400 font-bold')
                    ui.label(f"{res.event_count:,}").classes('text-lg font-black text-white font-mono')
                with ui.column().classes('gap-0 items-center'):
                    ui.label('EVENT RATE').classes('text-[9px] text-slate-400 font-bold')
                    ui.label(f"{res.frequency_per_min:.1f} / min").classes('text-lg font-black text-cyan-400 font-mono')
                with ui.column().classes('gap-0 items-center'):
                    ui.label('BURDEN %').classes('text-[9px] text-slate-400 font-bold')
                    ui.label(f"{res.burden_pct:.1f}%").classes('text-lg font-black text-emerald-400 font-mono')
                with ui.column().classes('gap-0 items-center'):
                    ui.label('K-GATE STATUS').classes('text-[9px] text-slate-400 font-bold')
                    k_str = f"Passed (≥{res.rule.min_event_count})" if res.event_count >= res.rule.min_event_count else f"Failed (<{res.rule.min_event_count})"
                    ui.label(k_str).classes(f"text-sm font-bold {'text-emerald-400' if res.event_count >= res.rule.min_event_count else 'text-amber-400'}")

            # Passed / Failed Conditions Chips
            with ui.row().classes('w-full gap-2 items-start'):
                with ui.column().classes('w-1/2 gap-1'):
                    ui.label(f"Passed Conditions ({len(res.passed_conditions)})").classes('text-[10px] font-bold text-emerald-400')
                    if res.passed_conditions:
                        for cond in res.passed_conditions:
                            with ui.row().classes('items-center gap-1 bg-emerald-950/40 border border-emerald-800/60 px-2 py-0.5 rounded text-[10px] text-emerald-200'):
                                ui.icon('check', size='xs', color='emerald')
                                ui.label(cond)
                    else:
                        ui.label('None satisfied').classes('text-[10px] text-slate-500 italic')

                with ui.column().classes('w-1/2 gap-1'):
                    ui.label(f"Failed Conditions ({len(res.failed_conditions)})").classes('text-[10px] font-bold text-red-400')
                    if res.failed_conditions:
                        for cond in res.failed_conditions:
                            with ui.row().classes('items-center gap-1 bg-red-950/40 border border-red-800/60 px-2 py-0.5 rounded text-[10px] text-red-200'):
                                ui.icon('close', size='xs', color='red')
                                ui.label(cond)
                    else:
                        ui.label('Zero condition failures').classes('text-[10px] text-slate-500 italic')

            # Detected Timestamps Pill List
            if res.matching_timestamps:
                with ui.column().classes('w-full gap-1 mt-1'):
                    ui.label(f"Sample Detected Timestamps ({len(res.matching_timestamps)} shown):").classes('text-[10px] font-bold text-cyan-400')
                    with ui.row().classes('w-full gap-1 flex-wrap'):
                        for ts in res.matching_timestamps[:12]:
                            ui.badge(f"{ts:.2f}s", color='slate-800').classes('text-[9px] text-cyan-300 font-mono px-1.5 py-0.5 border border-slate-700')
                        if len(res.matching_timestamps) > 12:
                            ui.label(f"+ {len(res.matching_timestamps)-12} more...").classes('text-[9px] text-slate-500 self-center')

            # Diagnostic Verdict
            ui.label(res.summary_verdict).classes('text-xs text-slate-300 italic mt-1')

    def save_current_rule(self):
        rule = self._build_rule_from_form()
        self.manager.add_rule(rule)
        self.active_rule_id = rule.id
        self._refresh_table()
        ui.notify(f"Rule '{rule.name}' saved to Documents/Dakhm3/DrSaberECG/CustomArrhythmias/custom_rules.json", color='positive')

    def load_rule_to_form(self, rule: CustomArrhythmiaRule):
        self.active_rule_id = rule.id
        self.input_name.value = rule.name
        self.select_cat.value = rule.category
        self.select_mode.value = rule.evaluation_mode
        self.select_burden.value = rule.burden_metric_type
        self.num_hr_min.value = rule.hr_min
        self.num_hr_max.value = rule.hr_max
        self.num_cv_min.value = rule.rr_cv_min
        self.num_cv_max.value = rule.rr_cv_max
        self.num_pause.value = rule.max_rr_pause_ms
        self.num_premature.value = rule.premature_ratio
        self.chk_comp.value = bool(rule.compensatory_pause)
        if rule.require_regular is True:
            self.select_regular.value = 'MUST BE REGULAR'
        elif rule.require_regular is False:
            self.select_regular.value = 'MUST BE IRREGULAR'
        else:
            self.select_regular.value = 'ANY'
        self.num_amp.value = rule.qrs_amp_min_uv
        self.num_k_gate.value = rule.min_event_count
        self.select_pattern.value = rule.pattern_structure
        self.num_consec.value = rule.min_consecutive_beats
        self.select_severity.value = rule.severity
        self.num_lambeth.value = rule.curtis_walker_score
        self.input_desc.value = rule.medical_description or rule.description
        ui.notify(f"Loaded '{rule.name}' into builder", color='info')

    def on_table_test_rule(self, rule_id):
        matching = [r for r in self.manager.rules if r.id == rule_id]
        if matching:
            self.load_rule_to_form(matching[0])
            self.test_current_rule()

    def on_table_delete_rule(self, rule_id):
        self.manager.delete_rule(rule_id)
        self._refresh_table()
        ui.notify('Rule deleted from library', color='warning')

    def _refresh_table(self):
        self.table_rows = []
        for r in self.manager.rules:
            self.table_rows.append({
                'id': r.id,
                'name': r.name,
                'category': r.category,
                'mode': r.evaluation_mode,
                'severity': r.severity,
                'lambeth': f"{r.curtis_walker_score}/6",
                'rule_obj': r
            })
        self.rules_table.rows = self.table_rows
        self.rules_table.update()
        if hasattr(self, 'rules_count_badge'):
            self.rules_count_badge.set_text(f"{len(self.manager.rules)} rules")

    def reset_form(self):
        self.active_rule_id = None
        self.input_name.value = 'New Custom Arrhythmia'
        self.select_cat.value = 'Ventricular'
        self.select_mode.value = 'BEAT_EPISODIC'
        self.select_burden.value = 'BEAT_BURDEN_PERCENT'
        self.num_hr_min.value = None
        self.num_hr_max.value = None
        self.num_cv_min.value = None
        self.num_cv_max.value = None
        self.num_pause.value = None
        self.num_premature.value = 0.75
        self.chk_comp.value = True
        self.select_regular.value = 'ANY'
        self.num_amp.value = None
        self.num_k_gate.value = 3
        self.select_pattern.value = 'ISOLATED'
        self.num_consec.value = 1
        self.select_severity.value = 'Moderate'
        self.num_lambeth.value = 1
        self.input_desc.value = ''
        self._render_empty_result()
        ui.notify('Form reset to blank state', color='info')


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
        
        # In LabChart rodent files, the final record is the true multi-minute continuous experiment block
        n_rec = getattr(file_obj, 'n_records', 1) if file_obj else 1
        S.current_record = max(1, n_rec)

        # Populate Channel & Record Selectors
        if _ui.get('channel_select'):
            ch_options = {c['index']: f"#{c['index']+1}: {c['name']} ({c['units']})" for c in channels_info}
            _ui['channel_select'].set_options(ch_options)
            _ui['channel_select'].value = 0

        _reload_channel()
        ui.notify(f'Loaded {os.path.basename(file_path)} (Record {S.current_record})', color='positive')
    except Exception as exc:
        ui.notify(f'Error loading file: {exc}', color='negative')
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
                 else '#FF9500')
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
                x=t_ds, y=raw_ds, mode='lines', name='Raw Signal',
                line=dict(color='gray', width=1), opacity=0.35))
            fig.add_trace(go.Scatter(
                x=t_ds, y=flt_ds, mode='lines', name=f'Filtered ({S.units})',
                line=dict(color=THEME['primary'], width=2)))
            fig.add_trace(go.Scatter(
                x=S.t[S.peaks], y=S.filtered[S.peaks],
                mode='markers', name=f'R-Peaks ({len(S.peaks):,})',
                marker=dict(color=THEME['secondary'], size=7, symbol='diamond')))

            chart_title = 'Rat Electrocardiogram Waveform'
            if S.is_windowed:
                chart_title += f' (Time Window: {S.window_start:.1f}s - {S.window_end:.1f}s)'

            fig.update_layout(
                template='plotly_dark',
                paper_bgcolor=THEME['bg'],
                plot_bgcolor=THEME['bg'],
                title=chart_title,
                margin=dict(l=40, r=20, t=30, b=30),
                legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
                xaxis=dict(title='Time (s)', showgrid=True, gridcolor='#222736'),
                yaxis=dict(title=f'Voltage ({S.units})', showgrid=True, gridcolor='#222736'),
            )
            ui.plotly(fig).classes('w-full h-full')

    # -- STATS PANEL -----------------------------------------------------
    stats = _ui.get('stats')
    if stats:
        stats.clear()
        with stats:
            ui.label('R-PEAK METRICS').classes('text-cyan-400 font-bold text-xs mb-2')
            with ui.grid(columns=2).classes('w-full gap-2 text-xs'):
                with ui.column().classes('gap-0'):
                    ui.label('Mean RR:').classes('text-gray-500 text-xs')
                    ui.label(f"{S.r_analysis.rr_mean * 1000:.1f} ms").classes('font-bold text-sm text-white')
                with ui.column().classes('gap-0'):
                    ui.label('RR Std:').classes('text-gray-500 text-xs')
                    ui.label(f"{S.r_analysis.rr_std * 1000:.1f} ms").classes('font-bold text-sm text-white')
                with ui.column().classes('gap-0'):
                    ui.label('Variability:').classes('text-gray-500 text-xs')
                    ui.label(f"{S.r_analysis.rr_cv:.1f}%").classes('font-bold text-sm text-cyan-400')
                with ui.column().classes('gap-0'):
                    ui.label('Rhythm:').classes('text-gray-500 text-xs')
                    reg = S.r_analysis.is_regular
                    ui.label('Regular' if reg else 'Irregular').classes('font-bold text-sm').style(
                        f"color:{THEME['accent'] if reg else '#FFA500'}"
                    )
                with ui.column().classes('gap-0'):
                    ui.label('Signal Quality:').classes('text-gray-500 text-xs')
                    ui.label(S.sqi_result.quality_grade).classes('font-bold text-sm text-cyan-400')
                with ui.column().classes('gap-0'):
                    ui.label('Lambeth Score:').classes('text-gray-500 text-xs')
                    sc = getattr(S.arrhythmia, 'curtis_walker_score', 0)
                    ui.label(f"{sc} / 6").classes('font-bold text-sm text-yellow-400')

    # -- ARRHYTHMIAS PANEL -----------------------------------------------
    arr = _ui.get('arr')
    if arr:
        arr.clear()
        with arr:
            with ui.row().classes('w-full justify-between items-center mb-1'):
                ui.label('ARRHYTHMIAS').classes('text-cyan-400 font-bold')
                with ui.row().classes('items-center gap-1'):
                    if _ui.get('builder_dialog'):
                        ui.button('BUILDER', on_click=_ui['builder_dialog'].open).props(
                            'outline dense size=xs color=accent icon=tune'
                        )
                    matrix_btn = ui.button('25 MATRIX').props(
                        'outline dense size=xs color=cyan icon=analytics'
                    )
                    if _ui.get('matrix_dialog'):
                        matrix_btn.on('click', lambda: _ui['matrix_dialog'].show(S.r_analysis, S.arrhythmia, S.detector))

            # Curtis-Walker Lambeth Score Badge
            sc = getattr(S.arrhythmia, 'curtis_walker_score', 0)
            sc_color = 'green' if sc == 0 else 'orange' if sc <= 2 else 'red'
            with ui.row().classes('w-full justify-between items-center bg-gray-900/60 px-2 py-1 rounded mb-1'):
                ui.label('Lambeth Score:').classes('text-[10px] text-gray-400')
                ui.badge(f"{sc}/6", color=sc_color).classes('text-[10px] font-bold')

            if not S.arrhythmia.detected_arrhythmias:
                ui.label('Normal Sinus Rhythm (Rat)').classes('text-green-400 italic text-xs')
            else:
                for det in S.arrhythmia.detected_arrhythmias:
                    ui.label(det).classes(
                        'text-white bg-red-900/50 border border-red-500 '
                        'rounded px-2 py-0.5 mt-0.5 text-xs')

            # Suspected findings
            if hasattr(S.arrhythmia, 'suspected_arrhythmias') and S.arrhythmia.suspected_arrhythmias:
                ui.label('SUSPECTED / TRANSIENT (<3 events)').classes('text-orange-400 font-bold text-[10px] mt-1.5')
                for s_det in S.arrhythmia.suspected_arrhythmias:
                    ui.label(s_det).classes(
                        'text-white bg-orange-950/50 border border-orange-600 '
                        'rounded px-2 py-0.5 mt-0.5 text-[11px]')

            ui.separator().classes('my-2 bg-gray-700')
            ui.label('RECOMMENDATIONS').classes('text-white font-bold text-xs mb-1')
            for rec in S.arrhythmia.recommendations:
                ui.label(f'• {rec}').classes('text-gray-400 text-[11px]')

    # -- RESEARCH SUITE TAB PANELS (Phase 11) -----------------------------
    _refresh_research_suite()


def _refresh_research_suite():
    """Update Wave Delineation, HRV, SQI, and EDR tab contents."""
    # 1. Wave Delineation
    wave_card = _ui.get('tab_wave')
    if wave_card and S.wave_result:
        wave_card.clear()
        with wave_card:
            with ui.row().classes('w-full h-full gap-4'):
                with ui.column().classes('w-[280px] gap-2'):
                    ui.label('CLINICAL INTERVALS (RAT)').classes('text-cyan-400 font-bold text-xs')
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
                        with ui.row().classes('w-full justify-between items-center bg-gray-900/60 p-1.5 rounded'):
                            ui.label(title).classes('text-gray-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs')
                                ui.label(sub).classes('text-gray-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#12151E] p-0'):
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=S.wave_result.representative_beat_t,
                        y=S.wave_result.representative_beat_v,
                        mode='lines',
                        name='Averaged Rat Complex',
                        line=dict(color=THEME['primary'], width=2)
                    ))
                    fp = S.wave_result.focal_points
                    pts_x = [fp['P'], fp['Q'], fp['R'], fp['S'], fp['T']]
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
                        paper_bgcolor=THEME['bg'],
                        plot_bgcolor=THEME['bg'],
                        title='Averaged P-Q-R-S-T Morphological Complex',
                        margin=dict(l=40, r=20, t=35, b=30),
                        xaxis=dict(title='Time relative to R-peak (ms)', showgrid=True),
                        yaxis=dict(title=f'Voltage ({S.units})', showgrid=True),
                    )
                    ui.plotly(fig).classes('w-full h-full')

    # 2. HRV Analysis
    hrv_card = _ui.get('tab_hrv')
    if hrv_card and S.hrv_result:
        hrv_card.clear()
        with hrv_card:
            with ui.row().classes('w-full h-full gap-4'):
                with ui.column().classes('w-[280px] gap-2'):
                    ui.label('HRV PARAMETERS (RODENT)').classes('text-cyan-400 font-bold text-xs')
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
                        with ui.row().classes('w-full justify-between items-center bg-gray-900/60 p-1.5 rounded'):
                            ui.label(title).classes('text-gray-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs')
                                ui.label(sub).classes('text-gray-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#12151E] p-0'):
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=S.hrv_result.freq_axis,
                        y=S.hrv_result.psd_curve,
                        mode='lines',
                        name='HRV Spectrum (Welch PSD)',
                        fill='tozeroy',
                        line=dict(color=THEME['accent'], width=2)
                    ))
                    fig.update_layout(
                        template='plotly_dark',
                        paper_bgcolor=THEME['bg'],
                        plot_bgcolor=THEME['bg'],
                        title='Rat HRV Power Spectral Density (LF: 0.04-1.0Hz | HF: 1.0-3.0Hz)',
                        margin=dict(l=40, r=20, t=35, b=30),
                        xaxis=dict(title='Frequency (Hz)', showgrid=True),
                        yaxis=dict(title='Power (ms²/Hz)', showgrid=True),
                    )
                    ui.plotly(fig).classes('w-full h-full')

    # 3. EDR & SQI
    edr_card = _ui.get('tab_edr')
    if edr_card and S.edr_result:
        edr_card.clear()
        with edr_card:
            with ui.row().classes('w-full h-full gap-4'):
                with ui.column().classes('w-[300px] gap-2'):
                    ui.label('ECG-DERIVED RESPIRATION (EDR)').classes('text-cyan-400 font-bold text-xs')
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
                        with ui.row().classes('w-full justify-between items-center bg-gray-900/60 p-1.5 rounded'):
                            ui.label(title).classes('text-gray-400 text-xs')
                            with ui.column().classes('items-end gap-0'):
                                ui.label(val).classes('font-bold text-white text-xs')
                                ui.label(sub).classes('text-gray-500 text-[9px]')

                with ui.card().classes('flex-grow h-full bg-[#12151E] p-0'):
                    fig = go.Figure()
                    fig.add_trace(go.Scatter(
                        x=S.edr_result.respiration_time,
                        y=S.edr_result.respiration_signal,
                        mode='lines',
                        name='Thoracic Breathing Signal (EDR)',
                        line=dict(color='#00F0FF', width=2)
                    ))
                    fig.update_layout(
                        template='plotly_dark',
                        paper_bgcolor=THEME['bg'],
                        plot_bgcolor=THEME['bg'],
                        title='ECG-Derived Respiration Waveform (First 15s)',
                        margin=dict(l=40, r=20, t=35, b=30),
                        xaxis=dict(title='Time (s)', showgrid=True),
                        yaxis=dict(title='Respiratory Modulation', showgrid=True),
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
    ui.notify(f'Excel Report (5 Sheets) Saved: Documents/Dakhm3/DrSaberECG/Reports/{os.path.basename(path)}', color='positive')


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
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Vazirmatn:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { 
            background: #0B0F19 !important; 
            font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; 
            color: #F3F4F6;
        }
        .font-mono, .mono, [data-mono] {
            font-family: 'JetBrains Mono', monospace !important;
            font-feature-settings: "tnum" 1, "zero" 1;
        }
        .font-vazir {
            font-family: 'Vazirmatn', -apple-system, sans-serif !important;
        }
        .glass-card {
            background: rgba(17, 24, 39, 0.75) !important;
            backdrop-filter: blur(12px) !important;
            -webkit-backdrop-filter: blur(12px) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
        }
        .glass-panel {
            background: rgba(15, 23, 42, 0.85) !important;
            backdrop-filter: blur(16px) !important;
            -webkit-backdrop-filter: blur(16px) !important;
            border: 1px solid rgba(255, 255, 255, 0.07) !important;
        }
        ::-webkit-scrollbar { width:6px; height:6px }
        ::-webkit-scrollbar-track { background:#0B0F19 }
        ::-webkit-scrollbar-thumb { background:#1E293B; border-radius:3px }
        ::-webkit-scrollbar-thumb:hover { background:#334155 }
    </style>
    ''')

    # Storage SSOT & Persistent Dialogs Initialization
    ensure_workspace_initialized()
    custom_manager = CustomArrhythmiaManager()
    builder_dialog = CustomArrhythmiaDialog(custom_manager)
    _ui['builder_dialog'] = builder_dialog

    fp_dialog = FilePickerDialog(on_select_callback=load_and_process)
    ref_dialog = ScientificReferencesDialog()
    matrix_dialog = DetailedAnalysisDialog()
    _ui['matrix_dialog'] = matrix_dialog

    # -- TOP HEADER TOOLBAR ----------------------------------------------
    with ui.header().classes(
        f"bg-[{THEME['header']}] border-b border-[{THEME['border']}] "
        'px-4 py-1 flex justify-between items-center h-[56px]'
    ):
        with ui.row().classes('items-center gap-2'):
            ui.icon('monitor_heart', size='md', color='cyan')
            with ui.column().classes('gap-0'):
                ui.label('DR. SABER RAT ECG ANALYSIS').classes('text-base font-black text-cyan-400 tracking-wider')
                ui.label('Research & Clinical Workstation (v5.9 - Ph12)').classes('text-[10px] text-gray-500 font-mono')

        # Multi-Channel & Multi-Record Toolbar (Phase 7-12)
        with ui.row().classes('items-center gap-2'):
            _ui['channel_select'] = ui.select(
                {0: 'ECG (uV)'},
                value=0,
                on_change=lambda e: _on_channel_changed(e.value)
            ).props('dense options-dense dark standout="bg-gray-800 text-white"').classes('w-[180px] text-xs')

            _ui['record_select'] = ui.select(
                {1: 'Rec 1'},
                value=1,
                on_change=lambda e: _on_record_changed(e.value)
            ).props('dense options-dense dark standout="bg-gray-800 text-white"').classes('w-[170px] text-xs')

            ui.button('BUILD ARRHYTHMIA', on_click=builder_dialog.open).props('icon=tune outline color=accent size=sm').classes('font-bold')
            ui.button('FILE', on_click=fp_dialog.open).props('icon=folder_open outline color=cyan size=sm')
            ui.button('INFO', on_click=_show_metadata).props('icon=info outline color=yellow size=sm')
            
            with ui.button('EXPORT', color='green').props('icon=download size=sm'):
                with ui.menu():
                    ui.menu_item('Excel Report (5 Sheets)', on_click=_export_excel)
                    ui.menu_item('Raw Signal (CSV)', on_click=_export_csv)

    # -- BODY LAYOUT -----------------------------------------------------
    with ui.row().classes('w-full py-2 px-3 gap-3 no-wrap').style('height:calc(100vh - 88px)'):

        # LEFT COLUMN: Time Window Bar + Main Chart + Advanced Research Tabs (Flex Grow)
        with ui.column().classes('flex-grow h-full gap-2'):
            
            # --- TIME WINDOW CONTROLLER BAR (Dr. Saber Custom Range Feature) ---
            with ui.row().classes(
                'w-full bg-[#161926] border border-[#2A324B] rounded px-3 py-1 items-center justify-between gap-2 text-xs'
            ).style('min-height: 38px'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('timer', color='cyan', size='xs')
                    ui.label('TIME WINDOW:').classes('text-cyan-400 font-bold text-xs')
                    _ui['tw_badge'] = ui.badge('Full Record', color='cyan-9').classes('text-[10px] px-2 py-0.5 font-bold')

                with ui.row().classes('items-center gap-2 flex-grow max-w-[580px]'):
                    ui.label('From:').classes('text-gray-400 text-[11px]')
                    _ui['tw_start'] = ui.number(value=0.0, format='%.1f').props('dense dark outlined standout="bg-gray-900 text-white"').classes('w-[70px] text-xs')
                    ui.label('s  To:').classes('text-gray-400 text-[11px]')
                    _ui['tw_end'] = ui.number(value=0.0, format='%.1f').props('dense dark outlined standout="bg-gray-900 text-white"').classes('w-[70px] text-xs')
                    ui.label('s').classes('text-gray-400 text-[11px]')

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

                with ui.row().classes('items-center gap-1'):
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

            # Primary ECG Waveform Card (60% height)
            _ui['chart'] = ui.card().classes(
                f"w-full bg-[{THEME['header']}] border border-[{THEME['border']}] "
                'p-0 flex items-center justify-center'
            ).style('flex: 6 1 0')
            with _ui['chart']:
                ui.label('Select an .adicht file to begin analysis').classes('text-gray-500')

            # Research Suite Tabs Card (Phase 11 - 40% height)
            with ui.card().classes(
                f"w-full bg-[{THEME['card']}] border border-[{THEME['border']}] p-2"
            ).style('flex: 4 1 0'):
                with ui.tabs().classes('text-cyan-400') as tabs:
                    tab_waves = ui.tab('Wave Delineation (P-Q-R-S-T)', icon='show_chart')
                    tab_hrv   = ui.tab('HRV Analysis (LF/HF)', icon='graphic_eq')
                    tab_edr   = ui.tab('Respiration (EDR) & SQI', icon='air')

                with ui.tab_panels(tabs, value=tab_waves).classes('w-full h-[calc(100%-48px)] bg-transparent'):
                    with ui.tab_panel(tab_waves).classes('p-1 h-full'):
                        _ui['tab_wave'] = ui.column().classes('w-full h-full')
                    with ui.tab_panel(tab_hrv).classes('p-1 h-full'):
                        _ui['tab_hrv'] = ui.column().classes('w-full h-full')
                    with ui.tab_panel(tab_edr).classes('p-1 h-full'):
                        _ui['tab_edr'] = ui.column().classes('w-full h-full')

        # RIGHT COLUMN: Clinical Panels & Arrhythmias (Width 320px)
        with ui.column().classes('w-[320px] min-w-[310px] h-full gap-2'):

            # Top Cards: Heart Rate & Severity
            with ui.row().classes('w-full gap-2 h-[95px]'):
                with ui.card().classes(
                    f"w-1/2 h-full bg-[{THEME['card']}] border-l-4 "
                    'border-cyan-400 p-2.5 flex flex-col justify-between'
                ):
                    ui.label('HEART RATE').classes('text-gray-500 text-[10px] tracking-wider font-bold')
                    _ui['bpm'] = ui.label('--').classes('text-3xl font-black text-white self-center')
                    ui.label('BPM (RAT)').classes('text-gray-600 text-[9px] self-end')

                with ui.card().classes(
                    f"w-1/2 h-full bg-[{THEME['card']}] border-l-4 "
                    'border-yellow-500 p-2.5 flex flex-col justify-between'
                ):
                    ui.label('SEVERITY').classes('text-gray-500 text-[10px] tracking-wider font-bold')
                    _ui['severity'] = ui.label('--').classes('text-base font-bold text-white self-center text-center')
                    _ui['sqi_badge'] = ui.label('--').classes('text-[9px] text-cyan-400 self-end')

            # Middle Card: Stats
            _ui['stats'] = ui.card().classes(
                f"w-full bg-[{THEME['card']}] border border-[{THEME['border']}] p-3"
            ).style('flex: 1 1 0')

            # Bottom Card: 25 Arrhythmias
            _ui['arr'] = ui.card().classes(
                f"w-full bg-[{THEME['card']}] border border-[{THEME['border']}] p-3 overflow-y-auto"
            ).style('flex: 2 1 0')

    # -- FOOTER STATUS BAR -----------------------------------------------
    with ui.footer().classes(
        f"bg-[{THEME['header']}] border-t border-[{THEME['border']}] "
        'text-gray-400 text-[11px] px-4 py-0 flex justify-between items-center h-[30px]'
    ):
        _ui['status'] = ui.label('Initializing Dr. Saber Suite…').classes('text-xs')

        # Official Swarm Motto (Requested by Commander Behrang)
        ui.label('«به احترام هر مغز فعالی، چه ماهیچه‌ای چه دیجیتالی»').classes(
            'font-vazir text-cyan-300 font-bold text-xs tracking-wide'
        )

        with ui.row().classes('items-center gap-2'):
            ui.button('SCIENTIFIC REFERENCES (50+ PAPERS)', on_click=ref_dialog.open).props(
                'flat dense size=xs color=cyan icon=menu_book no-caps'
            ).classes('text-[10px] font-bold')
            ui.separator().props('vertical').classes('h-4 bg-gray-700')
            ui.label('Dr. Saber Rat ECG • Ph7-12 Lambeth II').classes('text-[10px] text-gray-500')
            ui.icon('verified', color='cyan', size='xs')

    # Auto-load default sample
    if os.path.exists(DEFAULT_FILE):
        ui.timer(0.2, lambda: load_and_process(DEFAULT_FILE), once=True)


def _on_channel_changed(ch_idx):
    if ch_idx is not None and S.file_obj:
        S.current_channel = ch_idx
        records = loader.get_records_info(S.file_obj, S.current_channel)
        if S.current_record not in records:
            S.current_record = records[-1] if records else 1
        _reload_channel()


def _on_record_changed(rec_idx):
    if rec_idx is not None and S.file_obj:
        S.current_record = rec_idx
        _reload_channel()


# =====================================================================
# ENTRY POINT
# =====================================================================
if __name__ in {"__main__", "__mp_main__"}:
    from multiprocessing import freeze_support
    freeze_support()

    from nicegui.native.native_mode import find_open_port
    try:
        app_port = find_open_port(8080, 8100)
    except Exception:
        app_port = 8080

    ui.run(
        title='Dr. Saber Rat ECG Workstation',
        dark=True,
        native=True,
        window_size=(1400, 880),
        reload=False,
        port=app_port,
        favicon='saber_icon.png',
    )
