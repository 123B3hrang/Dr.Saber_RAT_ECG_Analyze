"""
Advanced Research Suite for Dr. Saber Rat ECG Analyze (Phase 11)
================================================================
Comprehensive biophysical algorithms tailored specifically for Rattus norvegicus:
1. Signal Quality Assessment (SQI - Skewness, Kurtosis, Relative Power)
2. Precise Wave Delineation (P-Q-R-S-T complexes, PR, QRS, QT, QTc intervals)
3. Heart Rate Variability (HRV - Time-Domain & Frequency-Domain LF/HF for rats)
4. ECG-Derived Respiration (EDR - Respiration Rate & Breathing Curve)
"""

import numpy as np
from scipy import signal, stats
from scipy.interpolate import interp1d
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional


# =====================================================================
# 1. SIGNAL QUALITY ASSESSMENT (SQI)
# =====================================================================
@dataclass
class SQIResult:
    overall_score: float         # 0 to 100%
    quality_grade: str          # "Excellent", "Good", "Marginal", "Unacceptable"
    skewness_sqi: float         # sSQI
    kurtosis_sqi: float         # kSQI
    relative_power_sqi: float   # pSQI (QRS band power vs total)
    baseline_wander_ratio: float# basSQI (<1Hz power vs total)
    details: str


class SignalQualityAssessor:
    """Evaluates the morphological and spectral quality of rat ECG recordings."""

    def __init__(self, fs: float):
        self.fs = fs

    def assess_quality(self, raw_signal: np.ndarray, filtered_signal: np.ndarray, r_peaks: np.ndarray) -> SQIResult:
        if len(filtered_signal) < int(self.fs * 2):
            return SQIResult(0.0, "Unacceptable", 0.0, 0.0, 0.0, 1.0, "سیگنال برای تحلیل کیفیت بسیار کوتاه است.")

        # 1. Skewness SQI (sSQI)
        # Normal rat ECG with prominent R-peaks exhibits positive skewness (> 0.5)
        ssqi = float(stats.skew(filtered_signal))

        # 2. Kurtosis SQI (kSQI)
        # Sharp QRS complexes result in high kurtosis (> 5)
        ksqi = float(stats.kurtosis(filtered_signal, fisher=False))

        # 3. Power Spectral SQI (pSQI) & Baseline Wander Ratio (basSQI)
        # Using Welch PSD
        nperseg = min(len(filtered_signal), int(self.fs * 4))
        freqs, psd = signal.welch(filtered_signal, fs=self.fs, nperseg=nperseg)
        total_power = np.trapezoid(psd, freqs) if hasattr(np, 'trapezoid') else np.trapz(psd, freqs)

        if total_power <= 0:
            total_power = 1e-12

        # QRS frequency band in rat: 8 to 35 Hz
        qrs_mask = (freqs >= 8.0) & (freqs <= 35.0)
        qrs_power = (np.trapezoid(psd[qrs_mask], freqs[qrs_mask]) if hasattr(np, 'trapezoid') 
                     else np.trapz(psd[qrs_mask], freqs[qrs_mask]))
        psqi = float(qrs_power / total_power)

        # Baseline wander band: < 1.0 Hz
        bas_mask = (freqs >= 0.0) & (freqs < 1.0)
        bas_power = (np.trapezoid(psd[bas_mask], freqs[bas_mask]) if hasattr(np, 'trapezoid') 
                     else np.trapz(psd[bas_mask], freqs[bas_mask]))
        bassqi = float(bas_power / total_power)

        # Score computation
        score = 0.0
        # sSQI score (ideal 0.5 to 3.0)
        if ssqi > 0.8:
            score += 25.0
        elif ssqi > 0.3:
            score += 15.0

        # kSQI score (ideal > 5.0)
        if ksqi > 5.0:
            score += 25.0
        elif ksqi > 3.0:
            score += 15.0

        # pSQI score (ideal > 0.45)
        if psqi > 0.40:
            score += 30.0
        elif psqi > 0.20:
            score += 20.0
        else:
            score += 10.0

        # Low baseline wander penalty
        if bassqi < 0.15:
            score += 20.0
        elif bassqi < 0.35:
            score += 10.0

        score = min(100.0, max(0.0, score))

        if score >= 85.0:
            grade = "Excellent"
            detail = "سیگنال باکیفیت و با حداقل نویز و وضوح بالای کمپلکس QRS."
        elif score >= 70.0:
            grade = "Good"
            detail = "کیفیت سیگنال مطلوب است؛ نویز بیس‌لاین در محدوده مجاز."
        elif score >= 50.0:
            grade = "Marginal"
            detail = "نویز بیس‌لاین یا تداخل حرکتی متوسط مشاهده شد."
        else:
            grade = "Unacceptable"
            detail = "آرتیفکت شدید حرکتی یا نویز فرکانس بالا؛ سیگنال نیاز به فیلتر مجدد دارد."

        return SQIResult(
            overall_score=round(score, 1),
            quality_grade=grade,
            skewness_sqi=round(ssqi, 2),
            kurtosis_sqi=round(ksqi, 2),
            relative_power_sqi=round(psqi, 3),
            baseline_wander_ratio=round(bassqi, 3),
            details=detail
        )


# =====================================================================
# 2. FULL WAVE DELINEATION (P-Q-R-S-T)
# =====================================================================
@dataclass
class WaveDelineationResult:
    pr_interval_ms: float       # Normal rat: 35-55 ms
    qrs_duration_ms: float      # Normal rat: 10-25 ms
    qt_interval_ms: float       # Normal rat: 60-90 ms
    qtc_interval_ms: float      # Bazett corrected: QT / sqrt(RR / 0.150)
    st_segment_mv: float        # ST elevation/depression
    p_amplitude_mv: float
    q_amplitude_mv: float
    r_amplitude_mv: float
    s_amplitude_mv: float
    t_amplitude_mv: float
    representative_beat_t: np.ndarray
    representative_beat_v: np.ndarray
    focal_points: Dict[str, float]


class WaveDelineator:
    """Delineates P, Q, R, S, T waves and clinical durations for rat ECG."""

    def __init__(self, fs: float):
        self.fs = fs

    def delineate(self, filtered_signal: np.ndarray, r_peaks: np.ndarray) -> WaveDelineationResult:
        if len(r_peaks) < 5:
            empty = np.zeros(100)
            return WaveDelineationResult(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, empty, empty, {})

        # Extract representative average beat window centered at R
        # In rat ECG (300-500 BPM, RR ~ 150ms):
        # Window: -60ms to +100ms around R
        pre_samples = int(0.060 * self.fs)
        post_samples = int(0.100 * self.fs)
        beat_len = pre_samples + post_samples

        beats = []
        for r in r_peaks[2:-2]:
            if r - pre_samples >= 0 and r + post_samples < len(filtered_signal):
                beats.append(filtered_signal[r - pre_samples : r + post_samples])

        if not beats:
            empty = np.zeros(beat_len)
            return WaveDelineationResult(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, empty, empty, {})

        avg_beat = np.mean(beats, axis=0)
        t_beat = np.linspace(-60, 100, beat_len)  # in milliseconds
        r_idx = pre_samples

        r_amp = float(avg_beat[r_idx])

        # 1. Q-wave: minimum in window [-25ms, 0ms] before R
        q_window_start = max(0, r_idx - int(0.025 * self.fs))
        q_local_idx = np.argmin(avg_beat[q_window_start:r_idx])
        q_idx = q_window_start + q_local_idx
        q_amp = float(avg_beat[q_idx])

        # 2. S-wave: minimum in window [0ms, +35ms] after R
        s_window_end = min(len(avg_beat), r_idx + int(0.035 * self.fs))
        s_local_idx = np.argmin(avg_beat[r_idx:s_window_end])
        s_idx = r_idx + s_local_idx
        s_amp = float(avg_beat[s_idx])

        # 3. P-wave: peak in window [-60ms, -20ms] before R
        p_window_end = max(0, q_idx - int(0.005 * self.fs))
        p_window_start = max(0, r_idx - int(0.055 * self.fs))
        if p_window_end > p_window_start:
            p_local_idx = np.argmax(avg_beat[p_window_start:p_window_end])
            p_idx = p_window_start + p_local_idx
            p_amp = float(avg_beat[p_idx])
        else:
            p_idx = p_window_start
            p_amp = float(avg_beat[p_idx])

        # 4. T-wave: peak in window [+20ms, +80ms] after R
        t_window_start = min(len(avg_beat) - 1, s_idx + int(0.015 * self.fs))
        t_window_end = min(len(avg_beat), r_idx + int(0.080 * self.fs))
        if t_window_end > t_window_start:
            t_local_idx = np.argmax(avg_beat[t_window_start:t_window_end])
            t_idx = t_window_start + t_local_idx
            t_amp = float(avg_beat[t_idx])
        else:
            t_idx = t_window_start
            t_amp = float(avg_beat[t_idx])

        # Calculate clinical intervals in milliseconds
        qrs_duration_ms = float((s_idx - q_idx) / self.fs * 1000.0)
        pr_interval_ms = float((r_idx - p_idx) / self.fs * 1000.0)
        qt_interval_ms = float((t_idx - q_idx) / self.fs * 1000.0)

        # Baseline ST segment measured 15ms after J-point (S-wave)
        st_measure_idx = min(len(avg_beat) - 1, s_idx + int(0.015 * self.fs))
        st_segment_mv = float(avg_beat[st_measure_idx] - avg_beat[q_idx])

        # QTc calculation using Bazett formula calibrated for rat (ref RR = 150ms)
        rr_intervals = np.diff(r_peaks) / self.fs
        mean_rr_sec = np.mean(rr_intervals) if len(rr_intervals) > 0 else 0.150
        qtc_ms = qt_interval_ms / np.sqrt(mean_rr_sec / 0.150) if mean_rr_sec > 0 else qt_interval_ms

        focal_points = {
            "P": float(t_beat[p_idx]),
            "Q": float(t_beat[q_idx]),
            "R": float(t_beat[r_idx]),
            "S": float(t_beat[s_idx]),
            "T": float(t_beat[t_idx]),
        }

        return WaveDelineationResult(
            pr_interval_ms=round(pr_interval_ms, 1),
            qrs_duration_ms=round(qrs_duration_ms, 1),
            qt_interval_ms=round(qt_interval_ms, 1),
            qtc_interval_ms=round(qtc_ms, 1),
            st_segment_mv=round(st_segment_mv, 3),
            p_amplitude_mv=round(p_amp, 3),
            q_amplitude_mv=round(q_amp, 3),
            r_amplitude_mv=round(r_amp, 3),
            s_amplitude_mv=round(s_amp, 3),
            t_amplitude_mv=round(t_amp, 3),
            representative_beat_t=t_beat,
            representative_beat_v=avg_beat,
            focal_points=focal_points
        )


# =====================================================================
# 3. HEART RATE VARIABILITY (HRV) FOR RATS
# =====================================================================
@dataclass
class HRVResult:
    # Time Domain
    mean_rr_ms: float
    sdnn_ms: float
    rmssd_ms: float
    pnn10_pct: float
    cv_pct: float

    # Frequency Domain (Rat physiological bands)
    vlf_power: float     # 0.0 - 0.2 Hz
    lf_power: float      # 0.2 - 0.75 Hz
    hf_power: float      # 0.75 - 3.0 Hz
    total_power: float
    lf_hf_ratio: float   # Sympathovagal balance
    lf_nu: float         # Normalized LF
    hf_nu: float         # Normalized HF
    freq_axis: np.ndarray
    psd_curve: np.ndarray


class HRVAnalyzer:
    """Computes comprehensive Time and Frequency domain HRV metrics for laboratory rats."""

    def __init__(self, fs: float):
        self.fs = fs

    def analyze(self, r_peaks: np.ndarray) -> HRVResult:
        if len(r_peaks) < 10:
            empty = np.zeros(10)
            return HRVResult(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, empty, empty)

        # RR intervals in seconds and milliseconds
        rr_sec = np.diff(r_peaks) / self.fs
        # Filter physiological rat RR outliers (< 80ms or > 350ms)
        valid_mask = (rr_sec >= 0.080) & (rr_sec <= 0.350)
        rr_clean_sec = rr_sec[valid_mask]

        if len(rr_clean_sec) < 5:
            rr_clean_sec = rr_sec

        rr_ms = rr_clean_sec * 1000.0

        # Time Domain
        mean_rr = float(np.mean(rr_ms))
        sdnn = float(np.std(rr_ms, ddof=1))
        diff_rr = np.diff(rr_ms)
        rmssd = float(np.sqrt(np.mean(diff_rr ** 2))) if len(diff_rr) > 0 else 0.0
        # For rat, 10ms threshold is physiologically equivalent to human pNN50
        pnn10 = float(np.sum(np.abs(diff_rr) > 10.0) / len(diff_rr) * 100.0) if len(diff_rr) > 0 else 0.0
        cv = (sdnn / mean_rr * 100.0) if mean_rr > 0 else 0.0

        # Frequency Domain
        # Interpolate RR tachogram to uniform 10 Hz sampling rate
        time_points = np.cumsum(rr_clean_sec)
        time_points -= time_points[0]
        total_dur = time_points[-1]

        target_fs = 10.0  # 10 Hz interpolation rate
        uniform_time = np.arange(0, total_dur, 1.0 / target_fs)

        if len(uniform_time) > 32:
            interp_fn = interp1d(time_points, rr_ms, kind='linear', fill_value='extrapolate')
            uniform_rr = interp_fn(uniform_time)
            uniform_rr_detrended = signal.detrend(uniform_rr)

            nperseg = min(len(uniform_rr_detrended), 256)
            freqs, psd = signal.welch(uniform_rr_detrended, fs=target_fs, nperseg=nperseg)

            # Rat frequency bands:
            # VLF: 0.0 - 0.2 Hz
            # LF:  0.2 - 0.75 Hz
            # HF:  0.75 - 3.0 Hz
            vlf_mask = (freqs >= 0.0) & (freqs < 0.2)
            lf_mask  = (freqs >= 0.2) & (freqs < 0.75)
            hf_mask  = (freqs >= 0.75) & (freqs <= 3.0)

            trapz = np.trapezoid if hasattr(np, 'trapezoid') else np.trapz
            vlf_p = float(trapz(psd[vlf_mask], freqs[vlf_mask])) if np.any(vlf_mask) else 0.0
            lf_p  = float(trapz(psd[lf_mask], freqs[lf_mask])) if np.any(lf_mask) else 0.0
            hf_p  = float(trapz(psd[hf_mask], freqs[hf_mask])) if np.any(hf_mask) else 0.0
            tot_p = vlf_p + lf_p + hf_p

            lf_hf = float(lf_p / hf_p) if hf_p > 0 else 1.0
            lf_nu = float(lf_p / (lf_p + hf_p) * 100.0) if (lf_p + hf_p) > 0 else 50.0
            hf_nu = float(hf_p / (lf_p + hf_p) * 100.0) if (lf_p + hf_p) > 0 else 50.0

            freq_cut = freqs[freqs <= 3.5]
            psd_cut = psd[freqs <= 3.5]
        else:
            vlf_p = lf_p = hf_p = tot_p = 0.0
            lf_hf = 1.0
            lf_nu = hf_nu = 50.0
            freq_cut = np.linspace(0, 3.5, 20)
            psd_cut = np.zeros(20)

        return HRVResult(
            mean_rr_ms=round(mean_rr, 1),
            sdnn_ms=round(sdnn, 2),
            rmssd_ms=round(rmssd, 2),
            pnn10_pct=round(pnn10, 1),
            cv_pct=round(cv, 2),
            vlf_power=round(vlf_p, 2),
            lf_power=round(lf_p, 2),
            hf_power=round(hf_p, 2),
            total_power=round(tot_p, 2),
            lf_hf_ratio=round(lf_hf, 3),
            lf_nu=round(lf_nu, 1),
            hf_nu=round(hf_nu, 1),
            freq_axis=freq_cut,
            psd_curve=psd_cut
        )


# =====================================================================
# 4. ECG-DERIVED RESPIRATION (EDR)
# =====================================================================
@dataclass
class EDRResult:
    respiration_rate_brpm: float  # Normal rat: 70 - 120 Breaths Per Minute
    is_normal: bool
    respiration_time: np.ndarray
    respiration_signal: np.ndarray


class EDRExtractor:
    """Extracts respiration surrogate and breathing rate from rat ECG R-peak modulation."""

    def __init__(self, fs: float):
        self.fs = fs

    def extract_edr(self, filtered_signal: np.ndarray, r_peaks: np.ndarray) -> EDRResult:
        if len(r_peaks) < 15:
            empty = np.zeros(50)
            return EDRResult(0.0, False, empty, empty)

        # 1. Measure R-peak amplitudes and local QRS area
        t_peaks = r_peaks / self.fs
        amplitudes = filtered_signal[r_peaks]

        # 2. Resample EDR to uniform 20 Hz
        edr_fs = 20.0
        dur = t_peaks[-1] - t_peaks[0]
        uniform_t = np.linspace(t_peaks[0], t_peaks[-1], int(dur * edr_fs))

        if len(uniform_t) < 40:
            empty = np.zeros(len(uniform_t))
            return EDRResult(0.0, False, uniform_t, empty)

        interp = interp1d(t_peaks, amplitudes, kind='cubic', fill_value='extrapolate')
        raw_edr = interp(uniform_t)

        # 3. Bandpass filter for rat respiration: 1.0 Hz to 2.5 Hz (60 to 150 breaths/min)
        nyq = 0.5 * edr_fs
        low = min(0.95, 1.0 / nyq)
        high = min(0.99, 2.5 / nyq)

        if low >= high:
            low = 0.05
            high = 0.45

        b, a = signal.butter(2, [low, high], btype='band')
        edr_filtered = signal.filtfilt(b, a, raw_edr)

        # 4. Find respiratory peaks
        min_dist = max(1, int(edr_fs * 0.35)) # At least 350ms between breaths (< 170 BrPM)
        prominence = float(np.ptp(edr_filtered) * 0.25)
        resp_peaks, _ = signal.find_peaks(edr_filtered, distance=min_dist, prominence=prominence)

        if len(resp_peaks) > 1:
            breath_intervals = np.diff(resp_peaks) / edr_fs
            mean_breath_dur = float(np.mean(breath_intervals))
            brpm = float(60.0 / mean_breath_dur) if mean_breath_dur > 0 else 85.0
        else:
            # Fallback to FFT peak in respiration band
            freqs, psd = signal.welch(edr_filtered, fs=edr_fs, nperseg=min(len(edr_filtered), 256))
            resp_band = (freqs >= 1.0) & (freqs <= 2.5)
            if np.any(resp_band):
                dominant_freq = freqs[resp_band][np.argmax(psd[resp_band])]
                brpm = float(dominant_freq * 60.0)
            else:
                brpm = 85.0

        # Normal rat respiration: 70 to 120 BrPM
        is_normal = (70.0 <= brpm <= 125.0)

        # Slice to first 15 seconds for crisp UI rendering
        mask = uniform_t <= (uniform_t[0] + 15.0)
        t_disp = uniform_t[mask] - uniform_t[0]
        sig_disp = edr_filtered[mask]

        return EDRResult(
            respiration_rate_brpm=round(brpm, 1),
            is_normal=is_normal,
            respiration_time=t_disp,
            respiration_signal=sig_disp
        )
