"""Test NeuroKit2 with Rat ECG"""
import adi, numpy as np, neurokit2 as nk
from scipy.signal import butter, filtfilt

f = adi.read_file("Sample/Sample 2.adicht")
ch = f.channels[0]
data = ch.get_data(1)
fs = ch.fs if not isinstance(ch.fs, (list, np.ndarray)) else ch.fs[0]

print(f"Loaded: {len(data)} samples at {fs} Hz")

# Filter
nyq = 0.5 * fs
b, a = butter(2, [0.5/nyq, 40.0/nyq], btype="band")
filtered = filtfilt(b, a, data)

# NeuroKit2 processing
print("\nProcessing with NeuroKit2...")
try:
    signals, info = nk.ecg_process(filtered, sampling_rate=int(fs))
    r_peaks = info["ECG_R_Peaks"]
    print(f"NeuroKit2 R-peaks found: {len(r_peaks)}")
    
    hr = signals["ECG_Rate"]
    print(f"HR mean: {hr.mean():.1f} BPM")
    print(f"HR std:  {hr.std():.1f} BPM")
    print(f"HR min:  {hr.min():.1f} BPM")
    print(f"HR max:  {hr.max():.1f} BPM")
    
    # HRV time-domain
    try:
        hrv = nk.hrv_time(r_peaks, sampling_rate=int(fs))
        print("\nHRV Time-Domain Results:")
        for col in hrv.columns:
            val = hrv[col].values[0]
            if isinstance(val, (int, float)):
                print(f"  {col}: {val:.4f}")
            else:
                print(f"  {col}: {val}")
    except Exception as e2:
        print(f"HRV error: {e2}")
    
    # Check delineation (P, Q, S, T waves)
    try:
        print("\nAttempting wave delineation...")
        waves = nk.ecg_delineate(filtered, r_peaks, sampling_rate=int(fs), method="dwt")
        print("Delineation columns:", list(waves[0].columns) if isinstance(waves, tuple) else "N/A")
    except Exception as e3:
        print(f"Delineation error: {e3}")

except Exception as e:
    print(f"NeuroKit2 error: {e}")
    import traceback
    traceback.print_exc()
