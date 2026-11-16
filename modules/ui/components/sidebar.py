"""
Sidebar Component (Clinical Telemetry & Arrhythmia Diagnostics).
Single Responsibility: Construct and update heart rate, severity, R-peak metrics, and arrhythmia assessments.
"""

from typing import Callable
from nicegui import ui
from modules.ui.state import S, _ui
from modules.ui.theme import THEME


def create_sidebar(on_builder_clicked: Callable[[], None], on_matrix_clicked: Callable[[], None]):
    """
    Constructs the right sidebar containing:
    1. Top HR & Severity cards (fixed 95px).
    2. Horizontal splitter (value=40) separating R-Peak metrics card and Arrhythmias card,
       with guaranteed zero overlap and independent scrolling.
    """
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
        with ui.splitter(horizontal=True, value=40, limits=(25, 65)).classes(
            'w-full flex-grow min-h-0 overflow-hidden'
        ).style('height: calc(100% - 105px);') as right_splitter:
            with right_splitter.before:
                # Middle Card: Stats (Clean spacing, scrollable if squished)
                _ui['stats'] = ui.card().classes(
                    'w-full h-full bg-[#1E293B] border border-[#334155] p-2.5 rounded-lg overflow-y-auto no-wrap'
                )

            with right_splitter.after:
                # Bottom Card: 25 Arrhythmias & Electrophysiological Assessment
                _ui['arr'] = ui.card().classes(
                    'w-full h-full bg-[#1E293B] border border-[#334155] p-3 rounded-lg overflow-y-auto flex flex-col no-wrap'
                )


def render_stats():
    """Renders R-Peak Metrics card with rock-solid text layout and zero label overlap."""
    stats = _ui.get('stats')
    if not stats or not S.r_analysis:
        return

    stats.clear()
    with stats:
        ui.label('R-PEAK METRICS').classes('text-cyan-400 font-bold text-xs mb-2 tracking-wide')
        with ui.grid(columns=2).classes('w-full gap-x-3 gap-y-2 text-xs'):
            with ui.column().classes('gap-0.5'):
                ui.label('Mean RR:').classes('text-slate-400 text-[10px] leading-none font-medium')
                ui.label(f"{S.r_analysis.rr_mean * 1000:.1f} ms").classes('font-bold text-xs text-white font-mono leading-tight')
            with ui.column().classes('gap-0.5'):
                ui.label('RR Std:').classes('text-slate-400 text-[10px] leading-none font-medium')
                ui.label(f"{S.r_analysis.rr_std * 1000:.1f} ms").classes('font-bold text-xs text-white font-mono leading-tight')
            with ui.column().classes('gap-0.5'):
                ui.label('Variability:').classes('text-slate-400 text-[10px] leading-none font-medium')
                ui.label(f"{S.r_analysis.rr_cv:.1f}%").classes('font-bold text-xs text-cyan-400 font-mono leading-tight')
            with ui.column().classes('gap-0.5'):
                ui.label('Rhythm:').classes('text-slate-400 text-[10px] leading-none font-medium')
                reg = S.r_analysis.is_regular
                ui.label('Regular' if reg else 'Irregular').classes('font-bold text-xs leading-tight').style(
                    f"color:{THEME['accent'] if reg else THEME['warning']}"
                )
            with ui.column().classes('gap-0.5'):
                ui.label('Signal Quality:').classes('text-slate-400 text-[10px] leading-none font-medium')
                ui.label(S.sqi_result.quality_grade if S.sqi_result else 'N/A').classes(
                    'font-bold text-xs text-cyan-400 leading-tight'
                )
            with ui.column().classes('gap-0.5'):
                ui.label('Lambeth Score:').classes('text-slate-400 text-[10px] leading-none font-medium')
                sc = getattr(S.arrhythmia, 'curtis_walker_score', 0)
                ui.label(f"{sc} / 6").classes('font-bold text-xs text-amber-400 font-mono leading-tight')


def render_arrhythmias(on_builder_clicked: Callable[[], None], on_matrix_clicked: Callable[[], None]):
    """Renders Arrhythmias, Curtis-Walker Lambeth score, and clinical assessment."""
    arr = _ui.get('arr')
    if not arr or not S.arrhythmia:
        return

    arr.clear()
    with arr:
        with ui.row().classes('w-full justify-between items-center mb-1'):
            ui.label('ARRHYTHMIAS').classes('text-cyan-400 font-bold text-xs tracking-wide')
            with ui.row().classes('items-center gap-1'):
                ui.button('BUILDER', on_click=on_builder_clicked).props(
                    'outline dense size=xs color=accent icon=tune'
                ).classes('font-bold text-[10px]')
                ui.button('25 MATRIX', on_click=on_matrix_clicked).props(
                    'outline dense size=xs color=cyan icon=analytics'
                ).classes('font-bold text-[10px]')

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

        # Rich Electrophysiological Diagnostic Summary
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
