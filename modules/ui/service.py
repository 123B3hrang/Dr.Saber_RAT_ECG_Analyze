"""
Application Analytical Service & Pipeline Orchestrator.
Single Responsibility: Signal filtering, peak detection, multi-suite electrophysiological analysis,
and synchronizing analytical state with UI components.
"""

import os
from typing import Callable, Optional
import numpy as np
from scipy.signal import butter, filtfilt, iirnotch
from nicegui import ui

from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.advanced_research import (
    SignalQualityAssessor,
    WaveDelineator,
    HRVAnalyzer,
    EDRExtractor,
)
from modules.ui.state import S, loader, _ui
from modules.ui.theme import THEME
from modules.ui.components.charts import render_waveform_plot, render_research_suite
from modules.ui.components.sidebar import render_stats, render_arrhythmias


# ---------------------------------------------------------------------------
# Signal Filtering Primitives
# ---------------------------------------------------------------------------
def butter_bandpass(lowcut: float, highcut: float, fs: float, order: int = 3):
    nyq = 0.5 * fs
    low = max(0.001, lowcut / nyq)
    high = min(0.999, highcut / nyq)
    return butter(order, [low, high], btype='band')


def bandpass_filter(data: np.ndarray, lowcut: float, highcut: float, fs: float, order: int = 3) -> np.ndarray:
    b, a = butter_bandpass(lowcut, highcut, fs, order=order)
    padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
    return filtfilt(b, a, data, padlen=padlen)


def notch_filter(data: np.ndarray, freq: float, fs: float, Q: float = 30.0) -> np.ndarray:
    b, a = iirnotch(freq, Q, fs=fs)
    padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
    return filtfilt(b, a, data, padlen=padlen)


# ---------------------------------------------------------------------------
# Core Signal Processing Pipeline
# ---------------------------------------------------------------------------
def process_signal(
    raw_data: np.ndarray,
    fs: float,
    lowcut: float = 0.5,
    highcut: float = 40.0,
    apply_notch: bool = True,
    notch_freq: float = 50.0,
):
    """
    Complete electrophysiological analysis pipeline:
    Filtering -> Quantile-85 Prominence R-Peak Detection -> 25 Lambeth II Arrhythmias -> Research Suite.
    """
    data = np.asarray(raw_data, dtype=float)

    # 1. Bandpass filter (Butterworth 3rd order)
    filtered = bandpass_filter(data, lowcut, highcut, fs, order=3)

    # 2. Notch filter for mains electrical noise
    if apply_notch and fs > notch_freq * 2:
        try:
            filtered = notch_filter(filtered, notch_freq, fs, Q=30)
        except Exception:
            pass

    # 3. Robust R-Peak Detection (Quantile-85 Prominence Rescue)
    analyzer = ECGAnalyzer(fs=fs)
    peaks = analyzer.detect_r_peaks(filtered)

    # Base R-peak Analysis
    r_analysis = analyzer.analyze_r_peaks(filtered, peaks)

    # 25 Rat Arrhythmia Detection & Burden Suite (Lambeth Conventions II)
    detector = RatArrhythmiaDetector(fs)
    arrhythmia_results = detector.detect_all(r_analysis, filtered)

    # Advanced Research Suite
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


# ---------------------------------------------------------------------------
# Data Loading & Workflow Management
# ---------------------------------------------------------------------------
def load_and_process(file_path: str, on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
    """
    Loads an ADI file with re-entrancy protection, initializes channel metadata,
    and launches full pipeline processing.
    """
    if S.is_loading:
        return
    S.is_loading = True

    try:
        file_obj, meta = loader.load_file(file_path)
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

        _reload_channel(on_builder_cb, on_matrix_cb)
        ui.notify(f'Loaded {os.path.basename(file_path)} (Record {S.current_record})', color='positive')
    except Exception as exc:
        ui.notify(f'Processing Error: {exc}', color='negative')
        print(f'Processing Error: {exc}')
    finally:
        S.is_loading = False


def _reload_channel(on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
    """Extracts and analyzes data for the currently selected channel and record."""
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

        _refresh_ui(on_builder_cb, on_matrix_cb)
    except Exception as exc:
        ui.notify(f'Processing Error: {exc}', color='negative')
        print(f'Processing Error: {exc}')


def apply_time_window(start_sec: float, end_sec: float, on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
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
        _refresh_ui(on_builder_cb, on_matrix_cb)

        dur_str = f"{end_sec - start_sec:.1f}s"
        ui.notify(f"Time Window: {start_sec:.1f}s - {end_sec:.1f}s ({dur_str}) • {len(peaks)} beats", color='positive')
    except Exception as e:
        ui.notify(f"Time window error: {e}", color='negative')
        print(f"Time window error: {e}")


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


def _refresh_ui(on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
    """Pushes current analytical state into all UI cards, charts, and tabs."""
    lbl = _ui.get
    if lbl('status'):
        win_info = f" [Window: {S.window_start:.1f}s-{S.window_end:.1f}s]" if S.is_windowed else ""
        lbl('status').set_text(f"File: {os.path.basename(S.file_path or 'None')} | Ch: {S.channel_name} | Rec: {S.current_record}{win_info}")
    if lbl('bpm') and S.r_analysis:
        lbl('bpm').set_text(str(S.r_analysis.heart_rate))

    if S.arrhythmia:
        severity = S.arrhythmia.severity
        sev_color = (THEME['accent'] if severity in ('Normal', 'Mild')
                     else THEME['secondary'] if severity in ('Severe', 'CRITICAL')
                     else THEME['warning'])
        if lbl('severity'):
            lbl('severity').set_text(severity)
            lbl('severity').style(f'color:{sev_color}')

    # SQI Badge
    if lbl('sqi_badge') and S.sqi_result:
        lbl('sqi_badge').set_text(f"{S.sqi_result.overall_score}% SQI ({S.sqi_result.quality_grade})")

    # Waveform Plot
    render_waveform_plot()

    # R-Peak Metrics
    render_stats()

    # Arrhythmias Card
    builder_action = on_builder_cb if on_builder_cb else (lambda: _ui['builder_dialog'].open() if _ui.get('builder_dialog') else None)
    matrix_action = on_matrix_cb if on_matrix_cb else (
        lambda: _ui['matrix_dialog'].show(S.r_analysis, S.arrhythmia, S.detector) if _ui.get('matrix_dialog') else None
    )
    render_arrhythmias(builder_action, matrix_action)

    # Research Suite Tabs
    render_research_suite()


def on_channel_changed(ch_idx: int, on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
    """Callback when user selects a different channel."""
    if S.is_loading:
        return
    if ch_idx is not None and S.file_obj and ch_idx != S.current_channel:
        S.current_channel = ch_idx
        records = loader.get_records_info(S.file_obj, S.current_channel)
        if S.current_record not in records:
            S.current_record = records[-1] if records else 1
        _reload_channel(on_builder_cb, on_matrix_cb)


def on_record_changed(rec_idx: int, on_builder_cb: Optional[Callable] = None, on_matrix_cb: Optional[Callable] = None):
    """Callback when user selects a different record."""
    if S.is_loading:
        return
    if rec_idx is not None and S.file_obj and rec_idx != S.current_record:
        S.current_record = rec_idx
        _reload_channel(on_builder_cb, on_matrix_cb)
