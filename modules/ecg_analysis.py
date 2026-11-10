"""
ECG Analysis Module
Provides advanced ECG signal analysis including R-peak, P-wave detection, and rhythm analysis.
"""

import numpy as np
from scipy.signal import find_peaks
from dataclasses import dataclass
from typing import List, Tuple, Optional

@dataclass
class RPeakAnalysis:
    """Results of R-peak analysis"""
    peak_indices: np.ndarray
    peak_amplitudes: np.ndarray
    rr_intervals: np.ndarray  # in seconds
    rr_mean: float
    rr_std: float
    rr_cv: float  # Coefficient of Variation
    is_regular: bool
    heart_rate: int

@dataclass
class PWaveAnalysis:
    """Results of P-wave analysis"""
    peak_indices: np.ndarray
    peak_amplitudes: np.ndarray
    pp_intervals: np.ndarray
    pr_intervals: np.ndarray
    p_count: int

class ECGAnalyzer:
    """
    Advanced ECG signal analyzer
    """
    
    def __init__(self, fs: float = 1000.0, sample_rate: Optional[float] = None):
        """
        Initialize analyzer
        
        Args:
            fs: Sampling frequency in Hz
            sample_rate: Alias for fs
        """
        self.fs = float(sample_rate if sample_rate is not None else fs)
    
    def detect_r_peaks(self, filtered_signal: np.ndarray) -> np.ndarray:
        """
        Quantile-85 Dynamic Prominence R-Peak Detection (Heinrich Audit, 2026).
        Immune to large movement twitches, motion artifacts and dirty spikes in rodents.
        """
        min_distance = max(int(self.fs * 0.06), 1)  # At least 60ms between peaks (< 1000 BPM)
        p85 = float(np.percentile(np.abs(filtered_signal), 85))
        prominence = max(p85 * 1.2, 20.0)  # At least 20 uV
        peaks, _ = find_peaks(filtered_signal, distance=min_distance, prominence=prominence)
        return peaks

    def analyze_r_peaks(self, filtered_signal: np.ndarray, 
                       r_peak_indices: np.ndarray) -> RPeakAnalysis:
        """
        Perform detailed R-peak analysis
        
        Args:
            filtered_signal: Filtered ECG signal
            r_peak_indices: Indices of detected R-peaks
            
        Returns:
            RPeakAnalysis object with detailed statistics
        """
        # Get R-peak amplitudes
        peak_amplitudes = filtered_signal[r_peak_indices]
        
        # Calculate RR intervals (in seconds)
        rr_intervals = np.diff(r_peak_indices) / self.fs
        
        # Calculate statistics
        rr_mean = np.mean(rr_intervals)
        rr_std = np.std(rr_intervals)
        rr_cv = (rr_std / rr_mean) * 100 if rr_mean > 0 else 0
        
        # Check rhythm regularity
        # CV < 10% is considered regular
        is_regular = rr_cv < 10.0
        
        # Calculate heart rate
        heart_rate = int(60 / rr_mean) if rr_mean > 0 else 0
        
        return RPeakAnalysis(
            peak_indices=r_peak_indices,
            peak_amplitudes=peak_amplitudes,
            rr_intervals=rr_intervals,
            rr_mean=rr_mean,
            rr_std=rr_std,
            rr_cv=rr_cv,
            is_regular=is_regular,
            heart_rate=heart_rate
        )
    
    def detect_p_waves(self, filtered_signal: np.ndarray, 
                      r_peak_indices: np.ndarray) -> PWaveAnalysis:
        """
        Detect P-waves in ECG signal
        
        P-waves occur before R-peaks, typically 0.12-0.20 seconds before R
        
        Args:
            filtered_signal: Filtered ECG signal
            r_peak_indices: Indices of detected R-peaks
            
        Returns:
            PWaveAnalysis object
        """
        p_peak_indices = []
        p_peak_amplitudes = []
        
        # Search window: 0.08-0.20 seconds before each R-peak
        search_start = int(0.20 * self.fs)  # 200ms before R
        search_end = int(0.08 * self.fs)    # 80ms before R
        
        for r_idx in r_peak_indices:
            # Define search region
            start_idx = max(0, r_idx - search_start)
            end_idx = max(0, r_idx - search_end)
            
            if start_idx >= end_idx:
                continue
                
            # Search for local maximum in this region
            search_region = filtered_signal[start_idx:end_idx]
            
            # Find peaks in search region
            # P-wave is smaller than R-wave, use lower prominence
            signal_range = filtered_signal.max() - filtered_signal.min()
            prominence = signal_range * 0.1  # 10% of signal range
            
            local_peaks, _ = find_peaks(search_region, prominence=prominence)
            
            if len(local_peaks) > 0:
                # Take the highest peak as P-wave
                highest_peak_idx = local_peaks[np.argmax(search_region[local_peaks])]
                p_idx = start_idx + highest_peak_idx
                p_peak_indices.append(p_idx)
                p_peak_amplitudes.append(filtered_signal[p_idx])
        
        p_peak_indices = np.array(p_peak_indices)
        p_peak_amplitudes = np.array(p_peak_amplitudes)
        
        # Calculate PP intervals
        pp_intervals = np.diff(p_peak_indices) / self.fs if len(p_peak_indices) > 1 else np.array([])
        
        # Calculate PR intervals (P to R)
        pr_intervals = []
        for i, p_idx in enumerate(p_peak_indices):
            if i < len(r_peak_indices):
                pr_interval = (r_peak_indices[i] - p_idx) / self.fs
                pr_intervals.append(pr_interval)
        pr_intervals = np.array(pr_intervals)
        
        return PWaveAnalysis(
            peak_indices=p_peak_indices,
            peak_amplitudes=p_peak_amplitudes,
            pp_intervals=pp_intervals,
            pr_intervals=pr_intervals,
            p_count=len(p_peak_indices)
        )
    
    def generate_report(self, r_analysis: RPeakAnalysis, 
                       p_analysis: Optional[PWaveAnalysis] = None) -> str:
        """
        Generate text report of ECG analysis
        
        Args:
            r_analysis: R-peak analysis results
            p_analysis: P-wave analysis results (optional)
            
        Returns:
            Formatted text report
        """
        report = []
        report.append("="*60)
        report.append("ECG ANALYSIS REPORT")
        report.append("="*60)
        
        # R-Peak Analysis
        report.append("\n[R-PEAK ANALYSIS]")
        report.append(f"  Total R-Peaks: {len(r_analysis.peak_indices)}")
        report.append(f"  Heart Rate: {r_analysis.heart_rate} BPM")
        report.append(f"\n  RR Intervals:")
        report.append(f"    Mean: {r_analysis.rr_mean*1000:.1f} ms")
        report.append(f"    Std Dev: {r_analysis.rr_std*1000:.1f} ms")
        report.append(f"    CV: {r_analysis.rr_cv:.1f}%")
        report.append(f"    Rhythm: {'Regular [OK]' if r_analysis.is_regular else 'Irregular [!]'}")
        
        report.append(f"\n  R-Peak Amplitudes:")
        report.append(f"    Mean: {np.mean(r_analysis.peak_amplitudes):.1f} µV")
        report.append(f"    Min: {np.min(r_analysis.peak_amplitudes):.1f} µV")
        report.append(f"    Max: {np.max(r_analysis.peak_amplitudes):.1f} µV")
        
        # P-Wave Analysis
        if p_analysis and p_analysis.p_count > 0:
            report.append("\n[P-WAVE ANALYSIS]")
            report.append(f"  Total P-Waves: {p_analysis.p_count}")
            
            if len(p_analysis.pp_intervals) > 0:
                report.append(f"\n  PP Intervals:")
                report.append(f"    Mean: {np.mean(p_analysis.pp_intervals)*1000:.1f} ms")
            
            if len(p_analysis.pr_intervals) > 0:
                report.append(f"\n  PR Intervals:")
                report.append(f"    Mean: {np.mean(p_analysis.pr_intervals)*1000:.1f} ms")
                report.append(f"    Min: {np.min(p_analysis.pr_intervals)*1000:.1f} ms")
                report.append(f"    Max: {np.max(p_analysis.pr_intervals)*1000:.1f} ms")
            
            report.append(f"\n  P-Wave Amplitudes:")
            report.append(f"    Mean: {np.mean(p_analysis.peak_amplitudes):.1f} µV")
            report.append(f"    Min: {np.min(p_analysis.peak_amplitudes):.1f} µV")
            report.append(f"    Max: {np.max(p_analysis.peak_amplitudes):.1f} µV")
        
        report.append("\n" + "="*60)
        
        return "\n".join(report)
