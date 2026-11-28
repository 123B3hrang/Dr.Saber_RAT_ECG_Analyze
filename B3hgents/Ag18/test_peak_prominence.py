import adi
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks

f = adi.read_file("Sample copy/ECG/G5  HF-0 MALE/L1.adicht")
raw = f.channels[0].get_data(f.n_records)
fs = 1000.0

# Bandpass filter
b, a = butter(2, [0.5 / 500.0, 40.0 / 500.0], btype='band')
filtered = filtfilt(b, a, raw)

# Compare Global Range Prominence vs Robust Quantile / Pan-Tompkins
global_range = filtered.max() - filtered.min()
prom_global = global_range * 0.25

# Robust Prominence based on 90th percentile of absolute derivative or local energy
p75 = np.percentile(np.abs(filtered), 75)
p95 = np.percentile(np.abs(filtered), 95)
prom_robust = p75 * 1.5

peaks_global, _ = find_peaks(filtered, distance=int(fs * 0.06), prominence=prom_global)
peaks_robust, _ = find_peaks(filtered, distance=int(fs * 0.06), prominence=prom_robust)

print("G5 L1 with global min/max prominence (0.25 * range):", len(peaks_global), "peaks")
print("G5 L1 with robust quantile prominence:", len(peaks_robust), "peaks")

# Heart rates
hr_global = int(60 / (np.mean(np.diff(peaks_global)) / fs)) if len(peaks_global) > 1 else 0
hr_robust = int(60 / (np.mean(np.diff(peaks_robust)) / fs)) if len(peaks_robust) > 1 else 0
print(f"HR Global: {hr_global} BPM, HR Robust: {hr_robust} BPM")
