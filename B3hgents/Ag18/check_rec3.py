import adi
import numpy as np

f1 = adi.read_file("Sample copy/ECG/G1 HF- OIL MALE/L1.adicht")
f2 = adi.read_file("Sample copy/ECG/G1 HF- OIL MALE/L2.adicht")

d1_r3 = f1.channels[0].get_data(3)
d2_r3 = f2.channels[0].get_data(3)
print("Record 3 (22.9s) identical?", np.array_equal(d1_r3, d2_r3))
