"""
Benchmark Analysis across Representative Files of G1 to G8 (Using True Animal Record: Last Record)
Agent: Ag18 (Prof. Dr. Heinrich)
"""

import os
import sys
import json
import numpy as np
import adi
from scipy.signal import butter, filtfilt, find_peaks, iirnotch

sys.path.insert(0, os.path.abspath("."))
from modules.ecg_analysis import ECGAnalyzer
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.advanced_research import SignalQualityAssessor, WaveDelineator, HRVAnalyzer

# Select 1 representative file per group
REPRESENTATIVES = [
    ("G1 HF-OIL MALE", "Sample copy/ECG/G1 HF- OIL MALE/L1.adicht"),
    ("G2 HF-OIL FEMALE", "Sample copy/ECG/G2 HF-OIL FEMALE/L1.adicht"),
    ("G3 HF-TES FEMALE", "Sample copy/ECG/G3-HF-TES- FEMALE/L1.adicht"),
    ("G4 HF-0 FEMALE", "Sample copy/ECG/G4-HF-0 FEMALE/L1.adicht"),
    ("G5 HF-0 MALE", "Sample copy/ECG/G5  HF-0 MALE/L1.adicht"),
    ("G6 HF-TES MALE", "Sample copy/ECG/G6-HF_TES MALE/L1.adicht"),
    ("G7 CONTROL FEMALE", "Sample copy/ECG/G7 CONTROL FEMALE/L1.adicht"),
    ("G8 CONTROL MALE", "Sample copy/ECG/G8 CONTROL MALE/1L.adicht"),
]

def filter_signal(data, fs=1000.0, lowcut=0.5, highcut=40.0, notch_freq=50.0):
    nyquist = 0.5 * fs
    low = max(0.001, lowcut / nyquist)
    high = min(0.99, highcut / nyquist)
    b, a = butter(2, [low, high], btype='band')
    filtered = filtfilt(b, a, data)
    try:
        b_n, a_n = iirnotch(notch_freq, Q=30.0, fs=fs)
        filtered = filtfilt(b_n, a_n, filtered)
    except Exception:
        pass
    return filtered

def benchmark_groups():
    results = {}
    
    for grp_label, file_path in REPRESENTATIVES:
        print(f"Analyzing {grp_label}: {file_path} ...")
        f = adi.read_file(file_path)
        ch = f.channels[0]
        rec_idx = f.n_records  # True animal recording is the LAST record!
        
        raw_data = ch.get_data(rec_idx)
        fs = float(ch.fs[rec_idx - 1] if isinstance(ch.fs, (list, np.ndarray)) else ch.fs)
        duration_sec = len(raw_data) / fs
        
        # Analyze first 60 seconds for benchmark speed, and full recording statistics
        filtered = filter_signal(raw_data, fs)
        
        # Peak detection
        min_dist = max(int(fs * 0.06), 1)  # 60ms min distance (<1000 BPM)
        sig_range = float(filtered.max() - filtered.min())
        prominence = sig_range * 0.25
        peaks, _ = find_peaks(filtered, distance=min_dist, prominence=prominence)
        
        # R-peak analysis
        analyzer = ECGAnalyzer(fs)
        r_analysis = analyzer.analyze_r_peaks(filtered, peaks)
        
        # Arrhythmias
        detector = RatArrhythmiaDetector(fs)
        arr_results = detector.detect_all(r_analysis, filtered)
        
        # SQI
        sqi_assessor = SignalQualityAssessor(fs)
        sqi_res = sqi_assessor.assess_quality(raw_data, filtered, peaks)
        
        # Calculate RR statistics
        rr = r_analysis.rr_intervals
        total_beats = len(peaks)
        hr_bpm = r_analysis.heart_rate
        rr_cv = r_analysis.rr_cv
        
        # Count ectopic candidates
        rr_mean = r_analysis.rr_mean
        pvc_beats = 0
        pac_beats = 0
        pause_beats = 0
        if len(rr) > 1:
            for i in range(len(rr) - 1):
                if rr[i] < rr_mean * 0.75 and rr[i+1] > rr_mean * 1.15:
                    pvc_beats += 1
                elif rr[i] < rr_mean * 0.85 and rr[i+1] > rr_mean * 1.10:
                    pac_beats += 1
                if rr[i] > 1.8 * rr_mean:
                    pause_beats += 1
        
        results[grp_label] = {
            "file": os.path.basename(file_path),
            "record_used": rec_idx,
            "duration_sec": round(duration_sec, 1),
            "total_beats": int(total_beats),
            "heart_rate_bpm": int(hr_bpm),
            "rr_mean_ms": round(float(rr_mean * 1000), 1),
            "rr_cv_pct": round(float(rr_cv), 2),
            "sqi_score": round(float(sqi_res.overall_score), 1),
            "sqi_grade": sqi_res.quality_grade,
            "detected_arrhythmias": arr_results.detected_arrhythmias,
            "candidate_counts": {
                "pvc_count": pvc_beats,
                "pac_count": pac_beats,
                "pause_count": pause_beats
            },
            "burden_pct": {
                "pvc_burden": round((pvc_beats / max(1, total_beats)) * 100, 3),
                "pac_burden": round((pac_beats / max(1, total_beats)) * 100, 3),
                "pause_burden": round((pause_beats / max(1, total_beats)) * 100, 3)
            }
        }
        
    out_path = "B3hgents/Ag18/representative_benchmark_results.json"
    with open(out_path, "w", encoding="utf-8") as out_f:
        json.dump(results, out_f, indent=2)
    print(f"Benchmark finished. Results saved to {out_path}")

if __name__ == "__main__":
    benchmark_groups()
