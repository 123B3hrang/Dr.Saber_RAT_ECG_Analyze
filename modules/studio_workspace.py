"""
Dr. Saber RAT ECG - Custom Arrhythmia Studio Workspace Module
============================================================
Provides an unconstrained, dedicated laboratory workspace for formulating, testing,
and persisting custom electrophysiological arrhythmia rules.
Aligned with DSI Ponemah, emka ecgAUTO, and Lambeth Conventions II (Curtis & Walker).
Persists directly to ~/Documents/Dakhm3/DrSaberECG/CustomArrhythmias/custom_rules.json.
"""

import os
import datetime
from typing import Optional
from nicegui import ui

from modules.custom_arrhythmia_builder import (
    CustomArrhythmiaRule,
    CustomRuleEvaluationResult,
    CustomArrhythmiaManager,
    DEFAULT_TEMPLATES
)


class StudioState:
    rule_id = None
    input_name = None
    select_cat = None
    select_mode = None
    select_burden = None
    num_hr_min = None
    num_hr_max = None
    num_cv_min = None
    num_cv_max = None
    num_pause = None
    num_premature = None
    chk_comp = None
    select_regular = None
    num_amp = None
    num_k_gate = None
    select_pattern = None
    num_consec = None
    select_severity = None
    num_lambeth = None
    input_desc = None
    result_card = None
    library_container = None
    rules_count_badge = None
    manager: Optional[CustomArrhythmiaManager] = None
    app_state = None


def _build_rule_from_form() -> CustomArrhythmiaRule:
    rule_id = StudioState.rule_id or f"rule_{int(datetime.datetime.now().timestamp())}"
    name = (StudioState.input_name.value or "Custom Rule").strip() if StudioState.input_name else "Custom Rule"
    cat = StudioState.select_cat.value or "Ventricular" if StudioState.select_cat else "Ventricular"
    mode = StudioState.select_mode.value or "BEAT_EPISODIC" if StudioState.select_mode else "BEAT_EPISODIC"
    burden = StudioState.select_burden.value or "BEAT_BURDEN_PERCENT" if StudioState.select_burden else "BEAT_BURDEN_PERCENT"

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
    if StudioState.select_regular and StudioState.select_regular.value == 'MUST BE REGULAR':
        reg_val = True
    elif StudioState.select_regular and StudioState.select_regular.value == 'MUST BE IRREGULAR':
        reg_val = False

    return CustomArrhythmiaRule(
        id=rule_id,
        name=name,
        category=cat,
        evaluation_mode=mode,
        burden_metric_type=burden,
        hr_min=_to_float(StudioState.num_hr_min.value) if StudioState.num_hr_min else None,
        hr_max=_to_float(StudioState.num_hr_max.value) if StudioState.num_hr_max else None,
        rr_cv_min=_to_float(StudioState.num_cv_min.value) if StudioState.num_cv_min else None,
        rr_cv_max=_to_float(StudioState.num_cv_max.value) if StudioState.num_cv_max else None,
        max_rr_pause_ms=_to_float(StudioState.num_pause.value) if StudioState.num_pause else None,
        premature_ratio=_to_float(StudioState.num_premature.value) if StudioState.num_premature else None,
        compensatory_pause=bool(StudioState.chk_comp.value) if StudioState.chk_comp else True,
        require_regular=reg_val,
        qrs_amp_min_uv=_to_float(StudioState.num_amp.value) if StudioState.num_amp else None,
        min_event_count=_to_int(StudioState.num_k_gate.value, 3) if StudioState.num_k_gate else 3,
        pattern_structure=str(StudioState.select_pattern.value or "ISOLATED") if StudioState.select_pattern else "ISOLATED",
        min_consecutive_beats=_to_int(StudioState.num_consec.value, 1) if StudioState.num_consec else 1,
        severity=str(StudioState.select_severity.value or "Moderate") if StudioState.select_severity else "Moderate",
        curtis_walker_score=_to_int(StudioState.num_lambeth.value, 0) if StudioState.num_lambeth else 0,
        medical_description=(StudioState.input_desc.value or "").strip() if StudioState.input_desc else "",
        description=f"{cat} rule tested in Dr. Saber Lab"
    )


def _load_rule_into_form(rule: CustomArrhythmiaRule):
    StudioState.rule_id = rule.id
    if StudioState.input_name: StudioState.input_name.value = rule.name
    if StudioState.select_cat: StudioState.select_cat.value = rule.category
    if StudioState.select_mode: StudioState.select_mode.value = rule.evaluation_mode
    if StudioState.select_burden: StudioState.select_burden.value = rule.burden_metric_type
    if StudioState.num_hr_min: StudioState.num_hr_min.value = rule.hr_min
    if StudioState.num_hr_max: StudioState.num_hr_max.value = rule.hr_max
    if StudioState.num_cv_min: StudioState.num_cv_min.value = rule.rr_cv_min
    if StudioState.num_cv_max: StudioState.num_cv_max.value = rule.rr_cv_max
    if StudioState.num_pause: StudioState.num_pause.value = rule.max_rr_pause_ms
    if StudioState.num_premature: StudioState.num_premature.value = rule.premature_ratio
    if StudioState.chk_comp: StudioState.chk_comp.value = bool(rule.compensatory_pause)
    if StudioState.select_regular:
        if rule.require_regular is True:
            StudioState.select_regular.value = 'MUST BE REGULAR'
        elif rule.require_regular is False:
            StudioState.select_regular.value = 'MUST BE IRREGULAR'
        else:
            StudioState.select_regular.value = 'ANY'
    if StudioState.num_amp: StudioState.num_amp.value = rule.qrs_amp_min_uv
    if StudioState.num_k_gate: StudioState.num_k_gate.value = rule.min_event_count
    if StudioState.select_pattern: StudioState.select_pattern.value = rule.pattern_structure
    if StudioState.num_consec: StudioState.num_consec.value = rule.min_consecutive_beats
    if StudioState.select_severity: StudioState.select_severity.value = rule.severity
    if StudioState.num_lambeth: StudioState.num_lambeth.value = rule.curtis_walker_score
    if StudioState.input_desc: StudioState.input_desc.value = rule.medical_description or rule.description
    ui.notify(f"Loaded '{rule.name}' into studio form", color='info')


def _reset_form():
    StudioState.rule_id = None
    if StudioState.input_name: StudioState.input_name.value = 'New Custom Arrhythmia'
    if StudioState.select_cat: StudioState.select_cat.value = 'Ventricular'
    if StudioState.select_mode: StudioState.select_mode.value = 'BEAT_EPISODIC'
    if StudioState.select_burden: StudioState.select_burden.value = 'BEAT_BURDEN_PERCENT'
    if StudioState.num_hr_min: StudioState.num_hr_min.value = None
    if StudioState.num_hr_max: StudioState.num_hr_max.value = None
    if StudioState.num_cv_min: StudioState.num_cv_min.value = None
    if StudioState.num_cv_max: StudioState.num_cv_max.value = None
    if StudioState.num_pause: StudioState.num_pause.value = None
    if StudioState.num_premature: StudioState.num_premature.value = 0.75
    if StudioState.chk_comp: StudioState.chk_comp.value = True
    if StudioState.select_regular: StudioState.select_regular.value = 'ANY'
    if StudioState.num_amp: StudioState.num_amp.value = None
    if StudioState.num_k_gate: StudioState.num_k_gate.value = 3
    if StudioState.select_pattern: StudioState.select_pattern.value = 'ISOLATED'
    if StudioState.num_consec: StudioState.num_consec.value = 1
    if StudioState.select_severity: StudioState.select_severity.value = 'Moderate'
    if StudioState.num_lambeth: StudioState.num_lambeth.value = 1
    if StudioState.input_desc: StudioState.input_desc.value = ''
    _render_empty_result()
    ui.notify('Studio form reset', color='info')


def _render_empty_result():
    if not StudioState.result_card:
        return
    StudioState.result_card.clear()
    with StudioState.result_card:
        with ui.row().classes('w-full justify-between items-center border-b border-slate-800 pb-2'):
            ui.label('Live Diagnostic Output').classes('text-xs font-bold text-slate-400 uppercase tracking-wider font-sans')
            ui.badge('Awaiting Evaluation', color='slate-800').classes('text-[10px] text-slate-400 font-mono')
        with ui.column().classes('w-full items-center justify-center p-8 text-slate-500 gap-2'):
            ui.icon('science', size='lg', color='cyan-9')
            ui.label('Configure criteria on the left and click "TEST ON CURRENT SIGNAL / WINDOW"').classes('text-xs font-semibold text-slate-300')
            ui.label('Evaluates mathematical rules directly on Dr. Saber\'s rat ECG recording or active time window.').classes('text-[10px] text-slate-500 font-mono')


def _render_evaluation_result(res: CustomRuleEvaluationResult, app_state):
    if not StudioState.result_card:
        return
    StudioState.result_card.clear()
    with StudioState.result_card:
        is_detected = res.status == 'DETECTED'
        is_suspected = 'Suspected' in res.status
        border_cls = 'border-emerald-500 shadow-[0_0_25px_rgba(16,185,129,0.25)]' if is_detected else (
            'border-amber-500 shadow-[0_0_25px_rgba(245,158,11,0.25)]' if is_suspected else 'border-slate-700'
        )
        badge_color = 'emerald-9' if is_detected else ('amber-9' if is_suspected else 'slate-800')
        status_text_color = 'text-emerald-400' if is_detected else ('text-amber-400' if is_suspected else 'text-slate-400')
        icon_name = 'verified' if is_detected else ('warning' if is_suspected else 'do_not_disturb_on')

        StudioState.result_card.classes(remove='border-emerald-500 border-amber-500 border-slate-700 shadow-[0_0_25px_rgba(16,185,129,0.25)] shadow-[0_0_25px_rgba(245,158,11,0.25)]')
        StudioState.result_card.classes(border_cls)

        with ui.row().classes('w-full justify-between items-center border-b border-slate-800 pb-2'):
            with ui.row().classes('items-center gap-2'):
                ui.icon(icon_name, size='sm').classes(status_text_color)
                ui.label(res.rule.name).classes('text-base font-bold text-white')
            
            with ui.row().classes('items-center gap-2'):
                win_label = f"Window: {app_state.window_start:.1f}s - {app_state.window_end:.1f}s" if app_state.is_windowed else "Full Record"
                ui.badge(win_label, color='slate-800').classes('text-[10px] text-cyan-300 font-mono px-2 py-0.5 border border-cyan-800')
                ui.badge(res.status, color=badge_color).classes('text-xs font-black px-2.5 py-1')

        # Quantitative metrics grid
        with ui.grid(columns=4).classes('w-full gap-2 bg-slate-900/80 p-3 rounded-lg text-center my-1 border border-slate-800'):
            with ui.column().classes('gap-0 items-center'):
                ui.label('EVENTS COUNT').classes('text-[9px] text-slate-400 font-bold')
                ui.label(f"{res.event_count:,}").classes('text-xl font-black text-white font-mono')
            with ui.column().classes('gap-0 items-center'):
                ui.label('EVENT RATE').classes('text-[9px] text-slate-400 font-bold')
                ui.label(f"{res.frequency_per_min:.1f} / min").classes('text-xl font-black text-cyan-400 font-mono')
            with ui.column().classes('gap-0 items-center'):
                ui.label('BURDEN %').classes('text-[9px] text-slate-400 font-bold')
                ui.label(f"{res.burden_pct:.1f}%").classes('text-xl font-black text-emerald-400 font-mono')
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
                    for ts in res.matching_timestamps[:15]:
                        ui.badge(f"{ts:.2f}s", color='slate-800').classes('text-[9px] text-cyan-300 font-mono px-1.5 py-0.5 border border-slate-700')
                    if len(res.matching_timestamps) > 15:
                        ui.label(f"+ {len(res.matching_timestamps)-15} more...").classes('text-[9px] text-slate-500 self-center font-mono')

        # Diagnostic Verdict
        ui.label(res.summary_verdict).classes('text-xs text-slate-300 italic mt-1')


def _run_test():
    S = StudioState.app_state
    manager = StudioState.manager
    if S is None or S.r_analysis is None or S.filtered is None:
        ui.notify('Please open and load an ECG file first to test arrhythmia rules.', color='warning')
        return
    rule = _build_rule_from_form()
    res = manager.evaluate_rule(rule, S.r_analysis, S.filtered, S.fs)
    _render_evaluation_result(res, S)
    status_color = 'positive' if res.status == 'DETECTED' else 'warning' if 'Suspected' in res.status else 'info'
    ui.notify(f"Evaluated '{rule.name}': {res.status} ({res.event_count} events, {res.burden_pct:.1f}% burden)", color=status_color)


def _save_rule():
    manager = StudioState.manager
    rule = _build_rule_from_form()
    manager.add_rule(rule)
    StudioState.rule_id = rule.id
    _refresh_library()
    ui.notify(f"Rule '{rule.name}' saved to Documents/Dakhm3/DrSaberECG/CustomArrhythmias/custom_rules.json", color='positive')


def _refresh_library():
    manager = StudioState.manager
    if not StudioState.library_container or not manager:
        return
    StudioState.library_container.clear()
    with StudioState.library_container:
        if not manager.rules:
            ui.label('No custom rules saved yet.').classes('text-slate-500 text-xs italic')
            return
        for r in manager.rules:
            with ui.card().classes(
                'w-full bg-[#080C15] border border-slate-800 hover:border-cyan-500/50 p-3 rounded-xl flex flex-col gap-2 transition-all shadow'
            ):
                with ui.row().classes('w-full justify-between items-center'):
                    with ui.row().classes('items-center gap-2 flex-wrap'):
                        ui.label(r.name).classes('text-sm font-bold text-white')
                        ui.badge(r.category, color='blue-grey-9').classes('text-[10px] text-cyan-300 font-bold')
                        sev_color = 'red-9' if r.severity == 'Critical' else 'deep-orange-9' if r.severity == 'Severe' else 'amber-9'
                        ui.badge(r.severity, color=sev_color).classes('text-[10px]')
                        ui.badge(f"Lambeth: {r.curtis_walker_score}/6", color='slate-800').classes('text-[10px] text-slate-300 border border-slate-700 font-mono')
                    
                    with ui.row().classes('items-center gap-1'):
                        ui.button('Run on Signal', on_click=lambda rule=r: _on_run_rule(rule)).props(
                            'unelevated size=xs color=cyan-7 icon=play_arrow no-caps'
                        ).classes('font-bold text-[10px]')
                        ui.button(on_click=lambda rule=r: _on_delete_rule(rule)).props(
                            'flat round dense size=xs color=red-4 icon=delete'
                        )

                # Short formula summary
                summary_parts = []
                if r.hr_min is not None: summary_parts.append(f"HR < {r.hr_min}")
                if r.hr_max is not None: summary_parts.append(f"HR > {r.hr_max}")
                if r.premature_ratio is not None: summary_parts.append(f"Premature < {r.premature_ratio*100:.0f}%")
                if r.max_rr_pause_ms is not None: summary_parts.append(f"Pause > {r.max_rr_pause_ms:.0f}ms")
                if r.min_event_count: summary_parts.append(f"K ≥ {r.min_event_count}")
                if summary_parts:
                    ui.label(" • ".join(summary_parts)).classes('text-[11px] text-slate-400 font-mono')
                if r.medical_description or r.description:
                    ui.label(r.medical_description or r.description).classes('text-[10px] text-slate-500 italic')

    if StudioState.rules_count_badge:
        StudioState.rules_count_badge.set_text(f"{len(manager.rules)} rules")


def _on_run_rule(rule: CustomArrhythmiaRule):
    _load_rule_into_form(rule)
    _run_test()


def _on_delete_rule(rule: CustomArrhythmiaRule):
    manager = StudioState.manager
    manager.delete_rule(rule.id)
    _refresh_library()
    ui.notify(f"Rule '{rule.name}' deleted from library", color='warning')


def build_arrhythmia_studio_workspace(manager: CustomArrhythmiaManager, app_state):
    """Builds the full unconstrained laboratory studio inside Workspace 3."""
    StudioState.manager = manager
    StudioState.app_state = app_state

    with ui.row().classes('w-full h-full min-h-0 gap-4 overflow-hidden p-2 no-wrap'):
        # LEFT COLUMN: Rule Criteria Formulation (48% width, scrollable)
        with ui.column().classes('w-[48%] h-full min-h-0 gap-3 overflow-y-auto pr-2 no-wrap'):
            with ui.card().classes('w-full bg-[#0E1524] border border-[#1E293B] p-4 rounded-xl flex flex-col gap-3 shadow-lg'):
                
                # Header & Mandatory Badge
                with ui.row().classes('w-full justify-between items-center border-b border-slate-800 pb-2'):
                    with ui.row().classes('items-center gap-2'):
                        ui.icon('tune', color='cyan', size='sm')
                        ui.label('1. Core Identity & Dimensions (Mandatory)').classes('text-xs font-bold text-cyan-300 tracking-wider uppercase font-sans')
                    ui.badge('5 Mandatory Fields', color='cyan-9').classes('text-[10px] px-2 py-0.5 font-bold font-mono')

                with ui.row().classes('w-full gap-2'):
                    StudioState.input_name = ui.input('Rule Name', value='Post-Ischemia Premature Ectopy').props(
                        'outlined dense dark placeholder="e.g. Ventricular Couplet"'
                    ).classes('flex-grow text-xs')
                    
                    StudioState.select_cat = ui.select(
                        ['Ventricular', 'Atrial', 'Sinus', 'AV_Block', 'ST_QT', 'Critical'],
                        value='Ventricular', label='Category'
                    ).props('outlined dense dark options-dense').classes('w-[160px] text-xs')

                with ui.row().classes('w-full gap-2'):
                    StudioState.select_mode = ui.select(
                        ['BEAT_EPISODIC', 'RHYTHM_CONTINUOUS', 'MORPHOLOGY_INTERVAL'],
                        value='BEAT_EPISODIC', label='Evaluation Mode'
                    ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                    StudioState.select_burden = ui.select(
                        ['BEAT_BURDEN_PERCENT', 'TEMPORAL_BURDEN_PERCENT', 'MORPHOLOGY_DEVIATION'],
                        value='BEAT_BURDEN_PERCENT', label='Burden Metric'
                    ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                ui.separator().classes('bg-slate-800 my-1')

                # Section 2: Primary Thresholds & Physiological Bounds
                ui.label('2. Physiological Triggers & Bounds').classes('text-xs font-bold text-emerald-400 tracking-wider uppercase font-sans')

                with ui.row().classes('w-full gap-2'):
                    StudioState.num_hr_min = ui.number('Min Heart Rate (BPM)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 220"'
                    ).classes('w-1/2 text-xs font-mono')
                    StudioState.num_hr_max = ui.number('Max Heart Rate (BPM)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 650"'
                    ).classes('w-1/2 text-xs font-mono')

                with ui.row().classes('w-full gap-2'):
                    StudioState.num_cv_min = ui.number('Min CV% (Irregularity)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 15.0"'
                    ).classes('w-1/2 text-xs font-mono')
                    StudioState.num_cv_max = ui.number('Max CV% (Regularity)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 5.0"'
                    ).classes('w-1/2 text-xs font-mono')

                with ui.row().classes('w-full gap-2'):
                    StudioState.num_pause = ui.number('Max Conduction Pause (ms)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 600"'
                    ).classes('w-1/2 text-xs font-mono')
                    StudioState.num_premature = ui.number('Premature Ratio (RR/mean)', value=0.75).props(
                        'outlined dense dark clearable placeholder="e.g. 0.75"'
                    ).classes('w-1/2 text-xs font-mono')

                with ui.row().classes('w-full gap-2 items-center justify-between'):
                    StudioState.chk_comp = ui.checkbox('Require Compensatory Pause', value=True).props(
                        'dark dense color=cyan'
                    ).classes('text-xs text-slate-300')
                    StudioState.select_regular = ui.select(
                        ['ANY', 'MUST BE REGULAR', 'MUST BE IRREGULAR'],
                        value='ANY', label='Regularity Check'
                    ).props('outlined dense dark options-dense').classes('w-[180px] text-xs')

                with ui.row().classes('w-full gap-2'):
                    StudioState.num_amp = ui.number('Min Amplitude (uV)', value=None).props(
                        'outlined dense dark clearable placeholder="e.g. 20.0"'
                    ).classes('w-1/2 text-xs font-mono')
                    StudioState.num_k_gate = ui.number('Cluster K-Gate (Min Events)', value=3).props(
                        'outlined dense dark'
                    ).classes('w-1/2 text-xs font-mono')

                # Section 3: Advanced Accordion (Lambeth II & Scoring)
                with ui.expansion('🔬 Advanced Morphology & Scoring (Lambeth II)', icon='science').classes(
                    'w-full border border-slate-800 rounded-lg bg-slate-950/60 text-xs'
                ):
                    with ui.column().classes('w-full gap-2 p-1'):
                        with ui.row().classes('w-full gap-2'):
                            StudioState.select_pattern = ui.select(
                                ['ISOLATED', 'COUPLET', 'SALVO', 'BIGEMINY', 'TRIGEMINY', 'RUN'],
                                value='ISOLATED', label='Pattern Structure'
                            ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                            StudioState.num_consec = ui.number('Min Consecutive Beats', value=1).props(
                                'outlined dense dark'
                            ).classes('w-1/2 text-xs font-mono')

                        with ui.row().classes('w-full gap-2'):
                            StudioState.select_severity = ui.select(
                                ['Normal', 'Mild', 'Moderate', 'Severe', 'Critical'],
                                value='Moderate', label='Severity'
                            ).props('outlined dense dark options-dense').classes('w-1/2 text-xs')

                            StudioState.num_lambeth = ui.number('Curtis-Walker Score (0-6)', value=1, min=0, max=6).props(
                                'outlined dense dark'
                            ).classes('w-1/2 text-xs font-mono')

                        StudioState.input_desc = ui.textarea(
                            'Biophysical / ISI Publication Notes',
                            placeholder='Physiological mechanism, drug condition (e.g. Isoproterenol, Testosterone)...'
                        ).props('outlined dense dark rows=2').classes('w-full text-xs')

                # ACTION BUTTONS
                with ui.row().classes('w-full gap-2 mt-1'):
                    ui.button(
                        'TEST ON CURRENT SIGNAL / WINDOW', on_click=_run_test
                    ).props('icon=science color=cyan unelevated no-caps').classes('flex-grow font-bold text-xs py-2 shadow-md')

                    ui.button(
                        'SAVE TO LIBRARY', on_click=_save_rule
                    ).props('icon=save color=green unelevated no-caps').classes('font-bold text-xs px-4 shadow-md')

                with ui.row().classes('w-full gap-2 justify-between items-center text-xs'):
                    with ui.row().classes('items-center gap-1'):
                        ui.label('Presets:').classes('text-slate-400 text-[11px]')
                        for tpl in DEFAULT_TEMPLATES:
                            ui.button(
                                tpl.name.split()[0],
                                on_click=lambda t=tpl: _load_rule_into_form(t)
                            ).props('flat dense size=xs color=cyan-3 no-caps').classes('text-[10px]')

                    ui.button('Reset Form', on_click=_reset_form).props(
                        'flat dense size=xs color=grey no-caps icon=refresh'
                    )

        # RIGHT COLUMN: Live Test Result Card + Saved Rules Table (52% width, scrollable)
        with ui.column().classes('w-[52%] h-full min-h-0 gap-3 overflow-y-auto pl-1 no-wrap'):
            # Top: LIVE EVALUATION VERDICT CARD
            StudioState.result_card = ui.card().classes(
                'w-full bg-[#0E1524] border border-slate-800 p-4 rounded-xl flex flex-col gap-2.5 transition-all shadow-lg'
            )
            _render_empty_result()

            # Bottom: SAVED RULES LIBRARY
            with ui.card().classes('w-full flex-grow bg-[#0E1524] border border-slate-800 p-4 rounded-xl flex flex-col gap-2 shadow-lg'):
                with ui.row().classes('w-full justify-between items-center border-b border-slate-800 pb-2'):
                    with ui.row().classes('items-center gap-2'):
                        ui.icon('library_books', color='cyan', size='sm')
                        ui.label('Saved Rules Library (Persistent in Documents)').classes('text-xs font-bold text-cyan-400 font-sans')
                    
                    StudioState.rules_count_badge = ui.badge(f"{len(manager.rules)} rules", color='slate-800').classes(
                        'text-[10px] px-2 py-0.5 border border-slate-700 font-mono'
                    )

                # Saved Rules Cards Container
                StudioState.library_container = ui.column().classes('w-full gap-2.5 max-h-[380px] overflow-y-auto pr-1')
                _refresh_library()
