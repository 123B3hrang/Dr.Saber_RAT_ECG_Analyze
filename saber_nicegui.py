"""
Saber Rat ECG Analysis Workstation - Enterprise Edition (v6.0.2)
================================================================
Main Application Orchestrator & Bootstrapper.
Adheres strictly to SOLID Principles:
- Single Responsibility: Orchestrates high-level layout, event routing, and page initialization.
- Open/Closed: Extensible via decoupled UI components and analytical service modules.
- Liskov Substitution & Interface Segregation: Modular contracts in modules/ui/.
- Dependency Inversion: Delegates domain logic to service.py and export_service.py.

Official Swarm Motto: «به احترام هر مغز فعالی، چه ماهیچه‌ای چه دیجیتالی»
"""

import os
import sys
import io
from nicegui import ui, app

# In GUI / windowed mode, sys.stdout and sys.stderr may be None
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

# --- Sovereign Modules & Services ---
from modules.storage_paths import ensure_workspace_initialized
from modules.ui.state import S, _ui
from modules.ui.export_service import (
    export_excel,
    export_excel_as,
    export_csv,
    export_csv_as,
)
from modules.ui.dialogs.builder_dialog import CustomArrhythmiaDialog
from modules.ui.dialogs.matrix_dialog import DetailedAnalysisDialog
from modules.ui.dialogs.file_picker_dialog import FilePickerDialog
from modules.ui.dialogs.metadata_dialog import MetadataDialog
from modules.ui.dialogs.references_dialog import ScientificReferencesDialog
from modules.ui.components.header import create_header
from modules.ui.components.time_window_bar import create_time_window_bar
from modules.ui.components.charts import create_charts_panel
from modules.ui.components.sidebar import create_sidebar
from modules.ui.components.footer import create_footer
from modules.ui.service import (
    load_and_process,
    apply_time_window,
    on_channel_changed,
    on_record_changed,
)

DEFAULT_FILE = "Sample/Sample 2.adicht"


@ui.page('/')
def main_page():
    ensure_workspace_initialized()

    # Invalidate old state references and re-bind UI dictionary
    _ui.clear()

    # -- Global Styling & Head Injections --
    ui.add_head_html('''
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css">
    <style>
    /* Vazirmatn Persian Font Integration */
    .font-vazir { font-family: 'Vazirmatn', sans-serif !important; }

    /* Quasar splitter layout and divider fixes */
    .q-splitter {
        height: 100% !important;
        width: 100% !important;
    }
    .q-splitter--vertical > .q-splitter__panel {
        height: 100% !important;
        overflow: hidden !important;
    }
    .q-splitter--horizontal > .q-splitter__panel {
        width: 100% !important;
        overflow: hidden !important;
    }
    .q-splitter__separator {
        background: #334155 !important;
        transition: background 0.2s ease;
        z-index: 10;
    }
    .q-splitter__separator:hover {
        background: #00E5FF !important;
    }
    .q-splitter--horizontal > .q-splitter__separator {
        height: 5px !important;
        cursor: row-resize !important;
    }
    .q-splitter--vertical > .q-splitter__separator {
        width: 5px !important;
        cursor: col-resize !important;
    }

    /* Dialog flex-wrapping fix (Prevent right-shift clipping) */
    .q-dialog .q-card {
        flex-wrap: nowrap !important;
    }

    /* Custom Scrollbar */
    ::-webkit-scrollbar { width: 5px; height: 5px; }
    ::-webkit-scrollbar-track { background: #0F172A; }
    ::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #00E5FF; }

    /* Viewport strict containment */
    html, body, #q-app {
        height: 100vh !important;
        max-height: 100vh !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        background-color: #0F172A !important;
    }
    .main-viewport {
        height: calc(100vh - 88px) !important;
        max-height: calc(100vh - 88px) !important;
        overflow: hidden !important;
    }
    </style>
    ''')

    # -- Instantiate Dialog Controllers --
    builder_dialog = CustomArrhythmiaDialog()
    _ui['builder_dialog'] = builder_dialog

    matrix_dialog = DetailedAnalysisDialog()
    _ui['matrix_dialog'] = matrix_dialog

    ref_dialog = ScientificReferencesDialog()
    _ui['ref_dialog'] = ref_dialog

    matrix_action = lambda: matrix_dialog.show(S.r_analysis, S.arrhythmia, S.detector)
    builder_action = builder_dialog.open

    fp_dialog = FilePickerDialog(
        on_select_callback=lambda path: load_and_process(path, builder_action, matrix_action)
    )

    # -- Mount Header (54px) --
    create_header(
        on_channel_changed=lambda ch: on_channel_changed(ch, builder_action, matrix_action),
        on_record_changed=lambda rec: on_record_changed(rec, builder_action, matrix_action),
        on_builder_clicked=builder_action,
        on_file_clicked=fp_dialog.open,
        on_info_clicked=lambda: MetadataDialog(S.metadata).open(),
        on_export_excel=export_excel,
        on_export_excel_as=export_excel_as,
        on_export_csv=export_csv,
        on_export_csv_as=export_csv_as,
    )

    # -- Mount Body Workstation (Resizable with Draggable Dividers) --
    with ui.row().classes('w-full h-full px-3 pt-1.5 pb-1 no-wrap main-viewport'):
        with ui.splitter(value=76, limits=(50, 85)).classes('w-full h-full no-wrap') as main_splitter:
            # LEFT PANEL: Time Window Bar + Top ECG + Bottom Research Tabs
            with main_splitter.before:
                with ui.column().classes('w-full h-full pr-1.5 gap-2 overflow-hidden no-wrap'):
                    create_time_window_bar(
                        on_apply_callback=lambda s, e: apply_time_window(s, e, builder_action, matrix_action)
                    )
                    create_charts_panel()

            # RIGHT PANEL: Clinical Telemetry & Diagnostics
            with main_splitter.after:
                create_sidebar(
                    on_builder_clicked=builder_action,
                    on_matrix_clicked=matrix_action,
                )

    # -- Mount Footer (34px) --
    create_footer(on_references_clicked=ref_dialog.open)

    # Auto-load default rodent sample if available
    if os.path.exists(DEFAULT_FILE):
        try:
            load_and_process(DEFAULT_FILE, builder_action, matrix_action)
        except Exception as _e:
            print(f"Auto-load error: {_e}")


# =====================================================================
# ENTRY POINT
# =====================================================================
if __name__ in {"__main__", "__mp_main__"}:
    from multiprocessing import freeze_support
    freeze_support()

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
