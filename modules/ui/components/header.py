"""
Header Toolbar Component (54px Fixed Single-Line).
Single Responsibility: Construct the top branding and global action toolbar.
"""

from typing import Callable
from nicegui import ui
from modules.ui.state import _ui


def create_header(
    on_channel_changed: Callable[[int], None],
    on_record_changed: Callable[[int], None],
    on_builder_clicked: Callable[[], None],
    on_file_clicked: Callable[[], None],
    on_info_clicked: Callable[[], None],
    on_export_excel: Callable[[], None],
    on_export_excel_as: Callable[[], None],
    on_export_csv: Callable[[], None],
    on_export_csv_as: Callable[[], None],
):
    """
    Renders top header toolbar with version badge v6.0.2, channel/record selects,
    and action buttons with native Save As export menu.
    """
    with ui.header().classes(
        'bg-[#0F172A] border-b border-[#334155] px-4 py-0 flex justify-between items-center h-[54px] z-50 no-wrap'
    ):
        # Left: Brand & Product Identity
        with ui.row().classes('items-center gap-2.5 no-wrap shrink-0'):
            ui.icon('monitor_heart', size='md', color='cyan').classes(
                'p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/40'
            )
            with ui.column().classes('gap-0'):
                with ui.row().classes('items-center gap-2 no-wrap'):
                    ui.label('DR. SABER RAT ECG ANALYSIS').classes(
                        'text-sm font-black text-cyan-400 tracking-wider font-sans'
                    )
                    ui.badge('v6.0.2', color='cyan-9').classes('text-[9px] px-1.5 py-0 font-bold font-mono')
                ui.label('Research & Clinical Workstation (Phases 7 - 12)').classes(
                    'text-[10px] text-slate-400 font-mono'
                )

        # Right: Selectors & Actions (Clean, tight spacing)
        with ui.row().classes('items-center gap-2 no-wrap shrink-0'):
            _ui['channel_select'] = ui.select(
                {0: 'ECG (uV)'},
                value=0,
                on_change=lambda e: on_channel_changed(e.value)
            ).props('dense options-dense dark standout="bg-slate-800 text-white"').classes(
                'w-[155px] text-xs font-mono'
            )

            _ui['record_select'] = ui.select(
                {1: 'Rec 1'},
                value=1,
                on_change=lambda e: on_record_changed(e.value)
            ).props('dense options-dense dark standout="bg-slate-800 text-white"').classes(
                'w-[155px] text-xs font-mono'
            )

            ui.button('BUILD ARRHYTHMIA', on_click=on_builder_clicked).props(
                'icon=tune outline color=accent size=sm dense'
            ).classes('px-2.5 font-bold text-xs')

            ui.button('FILE', on_click=on_file_clicked).props(
                'icon=folder_open outline color=cyan size=sm dense'
            ).classes('px-2 font-bold text-xs')

            ui.button('INFO', on_click=on_info_clicked).props(
                'icon=info outline color=yellow size=sm dense'
            ).classes('px-2 font-bold text-xs')

            with ui.button('EXPORT', color='green').props('icon=download size=sm dense').classes(
                'px-2.5 font-bold text-xs'
            ):
                with ui.menu():
                    ui.menu_item('Excel Report (Auto Documents)', on_click=on_export_excel)
                    ui.menu_item('Export Report Excel As...', on_click=on_export_excel_as)
                    ui.separator()
                    ui.menu_item('Raw Signal CSV (Auto Documents)', on_click=on_export_csv)
                    ui.menu_item('Save Raw Signal As...', on_click=on_export_csv_as)
