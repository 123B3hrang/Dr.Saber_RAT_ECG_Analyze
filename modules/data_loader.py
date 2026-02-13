import os
import numpy as np

# --- CONFIGURATION ---
DEFAULT_FILE = "Sample/Sample 2.adicht"

class DataLoader:
    def __init__(self):
        self.use_mock = False
        self.adi_module = None
        self.current_file = None
        self.file_object = None
        self._try_import_sdk()

    def _try_import_sdk(self):
        try:
            import adi
            self.adi_module = adi
            print("[OK] ADI Library loaded successfully")
        except ImportError:
            print("[!] SDK not found. Switching to Mock Mode.")
            self.use_mock = True
        except Exception as e:
            print(f"[!] Error loading SDK: {e}")
            self.use_mock = True

    def load_file(self, file_path=DEFAULT_FILE):
        self.current_file = file_path
        if self.use_mock or not os.path.exists(file_path):
            print(f"Using mock data (file: {file_path})")
            return None, True
        try:
            print(f"Reading file: {file_path}")
            f = self.adi_module.read_file(file_path)
            self.file_object = f
            if len(f.channels) == 0:
                return None, True
            print(f"[OK] Loaded: {len(f.channels)} channel(s)")
            return f, False
        except Exception as e:
            print(f"[!] Failed to read file ({e}). Reverting to Mock.")
            return None, True

    def get_channel_data(self, file_obj, channel_index=0, record_index=1):
        if file_obj is None:
            return self._generate_mock_data()
        try:
            channel = file_obj.channels[channel_index]
            # Ensure we get data correctly (handle ADI SDK variations)
            data = channel.get_data(record_index)
            fs = 1000
            if hasattr(channel, 'fs'):
                fs = channel.fs
                if isinstance(fs, (list, np.ndarray)):
                    fs = fs[0]
            elif hasattr(channel, 'dt'):
                dt = channel.dt
                if isinstance(dt, (list, np.ndarray)):
                    dt = dt[0]
                fs = 1.0 / dt
            duration = len(data) / fs
            t = np.linspace(0, duration, len(data))
            channel_name = channel.name if hasattr(channel, 'name') else f"Channel {channel_index}"
            channel_units = channel.units[0] if hasattr(channel, 'units') and len(channel.units) > 0 else "uV"
            return t, data, fs, channel_name, channel_units
        except Exception as e:
            print(f"[!] Failed to read channel data ({e})")
            return self._generate_mock_data()

    def _generate_mock_data(self, duration=5, fs=500):
        print("Generating mock rat ECG data...")
        t = np.linspace(0, duration, int(duration * fs))
        # Rat ECG ~ 300-500 BPM => 5-8 Hz. Amplitude ~1-2 mV.
        # Sine wave base for rhythm
        signal = 0.2 * np.sin(2 * np.pi * 6.0 * t) 
        noise = np.random.normal(0, 0.05, t.shape)
        
        # Add artificial R-peaks (Sharp, ~1.5 mV)
        step = int(fs / 6.0) # ~6 beats/sec = 360 BPM
        for i in range(0, len(signal), step):
            if i + 10 < len(signal):
                # P-wave
                signal[i:i+5] += 0.15 
                # QRS complex (sharp spike)
                signal[i+5:i+8] -= 0.2 # Q
                signal[i+8:i+12] += 1.5 # R
                signal[i+12:i+15] -= 0.3 # S
                # T-wave
                signal[i+20:i+30] += 0.25

        return t, signal + noise, fs, "Mock Rat ECG", "mV"
