import os
import sys
import json
import numpy as np
import adi
from scipy.signal import butter, filtfilt, find_peaks, iirnotch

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

print(f"{'Group':<20} | {'Dur(s)':<6} | {'Peaks (Global)':<14} | {'HR (Global)':<11} | {'Peaks (Robust)':<14} | {'HR (Robust)':<11} | {'Status'}")
print("-" * 95)

for grp, fp in REPRESENTATIVES:
    f = adi.read_file(fp)
    rec = f.n_records
    raw = f.channels[0].get_data(rec)
    fs = float(f.channels[0].fs[rec - 1] if isinstance(f.channels[0].fs, (list, np.ndarray)) else f.channels[0].fs)
    dur = len(raw) / fs
    filtered = filter_signal(raw, fs)

    # 1. Global prominence
    g_range = filtered.max() - filtered.min()
    p_global = g_range * 0.3
    pks_g, _ = find_peaks(filtered, distance=int(fs * 0.06), prominence=p_global)
    hr_g = int(60 / (np.mean(np.diff(pks_g)) / fs)) if len(pks_g) > 1 else 0

    # 2. Robust prominence (windowed / quantile-based)
    # Use 85th percentile of local envelope or absolute signal
    p85 = np.percentile(np.abs(filtered), 85)
    p_robust = max(p85 * 1.2, 20.0) # at least 20 uV
    pks_r, _ = find_peaks(filtered, distance=int(fs * 0.06), prominence=p_robust)
    hr_r = int(60 / (np.mean(np.diff(pks_r)) / fs)) if len(pks_r) > 1 else 0

    status = "RESCUED" if (hr_g < 100 and hr_r >= 250) else "CONSISTENT"
    print(f"{grp:<20} | {dur:<6.1f} | {len(pks_g):<14} | {hr_g:<11} | {len(pks_r):<14} | {hr_r:<11} | {status}")
