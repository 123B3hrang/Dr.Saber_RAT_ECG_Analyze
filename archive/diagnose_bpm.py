import adi
import numpy as np
from scipy.signal import butter, filtfilt, find_peaks
import matplotlib.pyplot as plt

# Load file
file_path = "Sample/Sample 2.adicht"
f = adi.read_file(file_path)
channel = f.channels[0]
data = channel.get_data(1)

# Get sampling rate
fs = channel.fs
if isinstance(fs, (list, np.ndarray)):
    fs = fs[0]

print(f"Sampling Rate: {fs} Hz")
print(f"Data Length: {len(data)} samples")
print(f"Duration: {len(data)/fs:.2f} seconds")
print(f"Data Range: [{data.min():.2f}, {data.max():.2f}]")

# Apply bandpass filter
nyquist = 0.5 * fs
low = 0.5 / nyquist
high = 40.0 / nyquist
b, a = butter(2, [low, high], btype='band')
filtered = filtfilt(b, a, data)

print(f"\nFiltered Range: [{filtered.min():.2f}, {filtered.max():.2f}]")

# Test different peak detection parameters
test_configs = [
    {"distance": fs*0.5, "prominence": 0.5, "name": "Current (0.5s distance)"},
    {"distance": fs*0.3, "prominence": 0.5, "name": "0.3s distance"},
    {"distance": fs*0.15, "prominence": 0.5, "name": "0.15s distance (400 BPM)"},
    {"distance": fs*0.1, "prominence": 0.3, "name": "0.1s distance, lower prominence"},
]

print("\n" + "="*80)
print("PEAK DETECTION ANALYSIS")
print("="*80)

for config in test_configs:
    peaks, properties = find_peaks(filtered, 
                                   distance=config["distance"], 
                                   prominence=config["prominence"])
    
    if len(peaks) > 1:
        intervals = np.diff(peaks) / fs
        avg_rr = np.mean(intervals)
        bpm = int(60 / avg_rr) if avg_rr > 0 else 0
        
        print(f"\n{config['name']}:")
        print(f"  Peaks found: {len(peaks)}")
        print(f"  Average RR interval: {avg_rr:.3f} s")
        print(f"  Calculated BPM: {bpm}")
        print(f"  Min interval: {intervals.min():.3f} s ({60/intervals.min():.0f} BPM)")
        print(f"  Max interval: {intervals.max():.3f} s ({60/intervals.max():.0f} BPM)")
    else:
        print(f"\n{config['name']}: Only {len(peaks)} peak(s) found - INSUFFICIENT")

# Visual inspection of first 5 seconds
print("\n" + "="*80)
print("VISUAL INSPECTION (First 5 seconds)")
print("="*80)

duration_inspect = 5  # seconds
samples_inspect = int(duration_inspect * fs)
t_inspect = np.linspace(0, duration_inspect, samples_inspect)

peaks_visual, _ = find_peaks(filtered[:samples_inspect], 
                             distance=fs*0.15, 
                             prominence=0.5)

print(f"Peaks in first {duration_inspect}s: {len(peaks_visual)}")
print(f"Expected for 400 BPM: ~{400 * duration_inspect / 60:.0f} peaks")

# Save diagnostic plot
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))

# Full signal
ax1.plot(np.arange(len(data))/fs, data, 'gray', alpha=0.5, label='Raw')
ax1.plot(np.arange(len(filtered))/fs, filtered, 'cyan', label='Filtered')
ax1.set_xlabel('Time (s)')
ax1.set_ylabel('Amplitude')
ax1.set_title('Full Signal')
ax1.legend()
ax1.grid(True, alpha=0.3)

# First 5 seconds with peaks
ax2.plot(t_inspect, filtered[:samples_inspect], 'cyan', label='Filtered')
ax2.scatter(t_inspect[peaks_visual], filtered[peaks_visual], 
           color='red', s=50, zorder=5, label=f'Peaks ({len(peaks_visual)})')
ax2.set_xlabel('Time (s)')
ax2.set_ylabel('Amplitude')
ax2.set_title(f'First {duration_inspect}s - Peak Detection')
ax2.legend()
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('bpm_diagnostic.png', dpi=150, facecolor='white')
print(f"\nDiagnostic plot saved: bpm_diagnostic.png")
