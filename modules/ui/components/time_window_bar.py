"""
Time Window Controller Bar Component (Dr. Saber Custom Range Feature).
Single Responsibility: Construct the time range control bar with guaranteed spacing.
"""

from typing import Callable
from nicegui import ui
from modules.ui.state import S, _ui


def create_time_window_bar(on_apply_callback: Callable[[float, float], None]):
    """
    Renders the Time Window Controller Bar with rock-solid layout:
    Guaranteed zero-overlap on 'From:' and 'To:' inputs, responsive range slider,
    and clinical quick-range preset buttons.
    """
    with ui.row().classes(
        'w-full bg-[#1E293B] border border-[#334155] rounded-lg px-3 py-1 items-center justify-between gap-3 text-xs shrink-0'
    ).style('height: 42px; min-height: 42px; max-height: 42px;'):
        # 1. Left Badge
        with ui.row().classes('items-center gap-2 no-wrap shrink-0'):
            ui.icon('timer', color='cyan', size='xs')
            ui.label('TIME WINDOW:').classes('text-cyan-400 font-bold text-xs')
            _ui['tw_badge'] = ui.badge('Full Record', color='cyan-9').classes(
                'text-[10px] px-2 py-0.5 font-bold font-mono'
            )

        # 2. Middle Range Controls (Self-contained pill boxes preventing any text overlap)
        with ui.row().classes('items-center gap-2 flex-grow max-w-[700px] no-wrap'):
            # "From" Pill
            with ui.row().classes(
                'items-center gap-1.5 shrink-0 bg-slate-900/80 px-2 py-0.5 rounded border border-slate-700/80 no-wrap'
            ):
                ui.label('From:').classes('text-slate-400 text-xs font-mono font-medium shrink-0')
                _ui['tw_start'] = ui.number(value=0.0, format='%.1f').props(
                    'dense dark borderless no-stepper hide-bottom-space input-class="text-center font-mono text-xs text-cyan-300 font-bold px-0 py-0"'
                ).style('width: 60px; height: 26px; min-height: 26px;')
                ui.label('s').classes('text-slate-500 text-[11px] font-mono shrink-0')

            # "To" Pill
            with ui.row().classes(
                'items-center gap-1.5 shrink-0 bg-slate-900/80 px-2 py-0.5 rounded border border-slate-700/80 no-wrap'
            ):
                ui.label('To:').classes('text-slate-400 text-xs font-mono font-medium shrink-0')
                _ui['tw_end'] = ui.number(value=0.0, format='%.1f').props(
                    'dense dark borderless no-stepper hide-bottom-space input-class="text-center font-mono text-xs text-cyan-300 font-bold px-0 py-0"'
                ).style('width: 60px; height: 26px; min-height: 26px;')
                ui.label('s').classes('text-slate-500 text-[11px] font-mono shrink-0')

            # Range Slider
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

        # 3. Quick Range Buttons & Analyze Trigger
        with ui.row().classes('items-center gap-1 no-wrap shrink-0'):
            ui.button('FULL', on_click=lambda: on_apply_callback(0.0, S.total_duration)).props(
                'dense outline size=xs color=gray'
            ).classes('text-[9px]')
            ui.button('FIRST 2M', on_click=lambda: on_apply_callback(0.0, min(120.0, S.total_duration))).props(
                'dense outline size=xs color=gray'
            ).classes('text-[9px]')
            ui.button('FIRST 5M', on_click=lambda: on_apply_callback(0.0, min(300.0, S.total_duration))).props(
                'dense outline size=xs color=gray'
            ).classes('text-[9px]')
            ui.button('LAST 5M', on_click=lambda: on_apply_callback(max(0.0, S.total_duration - 300.0), S.total_duration)).props(
                'dense outline size=xs color=gray'
            ).classes('text-[9px]')
            ui.button('ANALYZE', on_click=lambda: on_apply_callback(_ui['tw_start'].value, _ui['tw_end'].value)).props(
                'dense size=xs color=cyan icon=play_arrow'
            ).classes('text-[10px] font-bold')
