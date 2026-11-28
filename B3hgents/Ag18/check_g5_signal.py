import adi
import numpy as np

f = adi.read_file("Sample copy/ECG/G5  HF-0 MALE/L1.adicht")
ch = f.channels[0]
raw = ch.get_data(f.n_records)
fs = 1000.0

print("G5 L1 raw min:", np.min(raw), "max:", np.max(raw), "mean:", np.mean(raw), "std:", np.std(raw))
# Check segment 0-10s
seg = raw[:10000]
print("0-10s min:", np.min(seg), "max:", np.max(seg), "std:", np.std(seg))

# Let's inspect G1 L1 for comparison
f1 = adi.read_file("Sample copy/ECG/G1 HF- OIL MALE/L1.adicht")
raw1 = f1.channels[0].get_data(f1.n_records)
print("G1 L1 raw min:", np.min(raw1), "max:", np.max(raw1), "mean:", np.mean(raw1), "std:", np.std(raw1))
