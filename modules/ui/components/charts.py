"""
Charts & Visualization Panel Component.
Single Responsibility: Construct and update waveform plots and research sub-tabs.
"""

from nicegui import ui
import plotly.graph_objects as go
from modules.ui.state import S, _ui
from modules.ui.theme import THEME


def create_charts_panel():
    """
    Constructs the left horizontal splitter containing the main ECG Plotly waveform
    and the research suite tabs (Wave Delineation, HRV, SQI/EDR).
    """
    with ui.splitter(horizontal=True, value=50, limits=(25, 75)).classes(
        'w-full flex-grow min-h-0 overflow-hidden'
    ).style('height: calc(100% - 50px);') as chart_splitter:
        with chart_splitter.before:
            # Primary ECG Waveform Card
            _ui['chart'] = ui.card().classes(
                'w-full h-full bg-[#182234] border border-[#334155] rounded-xl p-0 flex items-center justify-center overflow-hidden'
            )
            with _ui['chart']:
                ui.label('Select an .adicht file to begin analysis').classes('text-slate-400 font-sans')

        with chart_splitter.after:
            # Research Suite Tabs Card
            with ui.card().classes(
                'w-full h-full bg-[#1E293B] border border-[#334155] rounded-xl p-2 overflow-hidden flex flex-col no-wrap'
            ):
                with ui.tabs().props(
                    'dense active-color=cyan-3 indicator-color=cyan text-color=grey-4'
                ).classes('w-full border-b border-slate-700/60 pb-1') as tabs:
                    tab_waves = ui.tab('WAVE DELINEATION (P-Q-R-S-T)', icon='show_chart').classes('text-xs font-semibold px-2 py-0.5')
                    tab_hrv   = ui.tab('HRV ANALYSIS (LF/HF)', icon='graphic_eq').classes('text-xs font-semibold px-2 py-0.5')
                    tab_edr   = ui.tab('RESPIRATION (EDR) & SQI', icon='air').classes('text-xs font-semibold px-2 py-0.5')

                with ui.tab_panels(tabs, value=tab_waves).classes('w-full bg-transparent p-0 m-0 flex-grow').style(
                    'height: calc(100% - 36px); overflow: hidden;'
                ):
                    with ui.tab_panel(tab_waves).classes('p-1 h-full overflow-hidden'):
                        _ui['tab_wave'] = ui.column().classes('w-full h-full overflow-hidden')
                    with ui.tab_panel(tab_hrv).classes('p-1 h-full overflow-hidden'):
                        _ui['tab_hrv'] = ui.column().classes('w-full h-full overflow-hidden')
                    with ui.tab_panel(tab_edr).classes('p-1 h-full overflow-hidden'):
                        _ui['tab_edr'] = ui.column().classes('w-full h-full overflow-hidden')


def render_waveform_plot():
    """Renders the main Plotly ECG waveform inside _ui['chart']."""
    chart_card = _ui.get('chart')
    if not chart_card or S.t is None:
        return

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


def render_research_suite():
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
