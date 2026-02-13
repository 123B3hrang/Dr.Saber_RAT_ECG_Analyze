"""
Test ECG Analysis Module
"""

import adi
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks
from ecg_analysis import ECGAnalyzer

# Load file
print("Loading Sample 2.adicht...")
f = adi.read_file("Sample/Sample 2.adicht")
channel = f.channels[0]
data = channel.get_data(1)
fs = channel.fs[0] if isinstance(channel.fs, (list, np.ndarray)) else channel.fs

print(f"Loaded: {len(data)} samples at {fs} Hz")

# Filter signal
print("\nFiltering signal...")
nyquist = 0.5 * fs
low = 0.5 / nyquist
high = 40.0 / nyquist
b, a = butter(2, [low, high], btype='band')
filtered = filtfilt(b, a, data)

# Detect R-peaks
print("Detecting R-peaks...")
min_distance = int(fs * 0.1)
signal_range = filtered.max() - filtered.min()
prominence = signal_range * 0.3
r_peaks, _ = find_peaks(filtered, distance=min_distance, prominence=prominence)

print(f"Found {len(r_peaks)} R-peaks")

# Analyze with ECGAnalyzer
print("\nPerforming advanced analysis...")
analyzer = ECGAnalyzer(fs)

# R-peak analysis
r_analysis = analyzer.analyze_r_peaks(filtered, r_peaks)

# P-wave detection
print("Detecting P-waves...")
p_analysis = analyzer.detect_p_waves(filtered, r_peaks)

# Generate report
report = analyzer.generate_report(r_analysis, p_analysis)
print("\n" + report)

# Save report
with open("ecg_analysis_report.txt", "w", encoding="utf-8") as f:
    f.write(report)

print("\nReport saved to: ecg_analysis_report.txt")
