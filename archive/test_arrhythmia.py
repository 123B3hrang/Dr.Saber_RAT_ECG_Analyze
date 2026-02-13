"""
Test Arrhythmia Detection Module
"""

import adi
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks
from ecg_analysis import ECGAnalyzer
from arrhythmia_detection import ArrhythmiaDetector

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
print("\nPerforming R-peak analysis...")
analyzer = ECGAnalyzer(fs)
r_analysis = analyzer.analyze_r_peaks(filtered, r_peaks)

print(f"Heart Rate: {r_analysis.heart_rate} BPM")
print(f"RR Mean: {r_analysis.rr_mean*1000:.1f} ms")
print(f"RR CV: {r_analysis.rr_cv:.1f}%")
print(f"Rhythm: {'Regular' if r_analysis.is_regular else 'Irregular'}")

# Detect Arrhythmias
print("\n" + "="*80)
print("ARRHYTHMIA DETECTION")
print("="*80)

arrhythmia_detector = ArrhythmiaDetector(fs)
arrhythmia_results = arrhythmia_detector.detect_all(r_analysis, filtered)

print(f"\nSeverity: {arrhythmia_results.severity}")
print(f"\nDetected Arrhythmias: {len(arrhythmia_results.detected_arrhythmias)}")

if len(arrhythmia_results.detected_arrhythmias) > 0:
    for arrhythmia in arrhythmia_results.detected_arrhythmias:
        print(f"\n  - {arrhythmia}")
        if arrhythmia in arrhythmia_results.arrhythmia_details:
            details = arrhythmia_results.arrhythmia_details[arrhythmia]
            for key, value in details.items():
                print(f"      {key}: {value}")
else:
    print("\n  No arrhythmias detected - Normal sinus rhythm")

print("\n" + "="*80)
print("RECOMMENDATIONS")
print("="*80)

for i, recommendation in enumerate(arrhythmia_results.recommendations, 1):
    print(f"{i}. {recommendation}")

print("\n" + "="*80)

# Save report
report_lines = []
report_lines.append("="*80)
report_lines.append("ARRHYTHMIA DETECTION REPORT")
report_lines.append("="*80)
report_lines.append(f"\nFile: Sample/Sample 2.adicht")
report_lines.append(f"Heart Rate: {r_analysis.heart_rate} BPM")
report_lines.append(f"Rhythm: {'Regular' if r_analysis.is_regular else 'Irregular'}")
report_lines.append(f"\nSeverity: {arrhythmia_results.severity}")
report_lines.append(f"\nDetected Arrhythmias ({len(arrhythmia_results.detected_arrhythmias)}):")

if len(arrhythmia_results.detected_arrhythmias) > 0:
    for arrhythmia in arrhythmia_results.detected_arrhythmias:
        report_lines.append(f"\n  - {arrhythmia}")
        if arrhythmia in arrhythmia_results.arrhythmia_details:
            details = arrhythmia_results.arrhythmia_details[arrhythmia]
            for key, value in details.items():
                report_lines.append(f"      {key}: {value}")
else:
    report_lines.append("\n  No arrhythmias detected")

report_lines.append("\n" + "="*80)
report_lines.append("RECOMMENDATIONS")
report_lines.append("="*80)

for i, recommendation in enumerate(arrhythmia_results.recommendations, 1):
    report_lines.append(f"{i}. {recommendation}")

report_lines.append("\n" + "="*80)

report = "\n".join(report_lines)

with open("arrhythmia_report.txt", "w", encoding="utf-8") as f:
    f.write(report)

print("\nReport saved to: arrhythmia_report.txt")
