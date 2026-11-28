import adi
import numpy as np

f1 = adi.read_file("Sample copy/ECG/G1 HF- OIL MALE/L1.adicht")
f2 = adi.read_file("Sample copy/ECG/G1 HF- OIL MALE/L2.adicht")
f3 = adi.read_file("Sample copy/ECG/G2 HF-OIL FEMALE/L1.adicht")

# Check Record 1
d1_r1 = f1.channels[0].get_data(1)
d2_r1 = f2.channels[0].get_data(1)
d3_r1 = f3.channels[0].get_data(1)

print("Record 1 f1 vs f2 identical?", np.array_equal(d1_r1, d2_r1))
print("Record 1 f1 vs f3 identical?", np.array_equal(d1_r1, d3_r1))

# Check Record 2
d1_r2 = f1.channels[0].get_data(2)
d2_r2 = f2.channels[0].get_data(2)
print("Record 2 f1 vs f2 identical?", np.array_equal(d1_r2, d2_r2))

# Check Last Record
d1_last = f1.channels[0].get_data(f1.n_records)
d2_last = f2.channels[0].get_data(f2.n_records)
print("Last Record f1 vs f2 identical?", np.array_equal(d1_last, d2_last))
print("f1 last len:", len(d1_last), "f2 last len:", len(d2_last))
