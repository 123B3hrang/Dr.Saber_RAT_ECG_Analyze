"""
Data Loader Module for Saber Rat ECG
Supports ADInstruments LabChart (.adicht) multi-channel and multi-record files.
"""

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
            print(f"[OK] Loaded: {len(f.channels)} channel(s), {f.n_records} record(s)")
            return f, False
        except Exception as e:
            print(f"[!] Failed to read file ({e}). Reverting to Mock.")
            return None, True

    def get_channels_info(self, file_obj):
        """Return list of information dictionaries for all channels in the file."""
        if file_obj is None:
            return [{"index": 0, "name": "Mock Rat ECG", "units": "mV", "fs": 500.0, "n_records": 1, "duration": 5.0}]
        
        channels_info = []
        for i, ch in enumerate(file_obj.channels):
            name = ch.name if hasattr(ch, 'name') else f"Channel {i}"
            units = "uV"
            if hasattr(ch, 'units') and len(ch.units) > 0:
                raw_u = ch.units[0]
                units = "uV" if "" in raw_u else raw_u
            
            fs = 1000.0
            if hasattr(ch, 'fs'):
                fs = ch.fs[0] if isinstance(ch.fs, (list, np.ndarray)) else ch.fs
            elif hasattr(ch, 'dt'):
                dt = ch.dt[0] if isinstance(ch.dt, (list, np.ndarray)) else ch.dt
                fs = 1.0 / dt if dt > 0 else 1000.0

            n_rec = getattr(ch, 'n_records', file_obj.n_records)
            max_t = 0.0
            if hasattr(ch, 'max_time'):
                max_t = ch.max_time[0] if isinstance(ch.max_time, (list, np.ndarray)) else ch.max_time
            
            channels_info.append({
                "index": i,
                "name": name,
                "units": units,
                "fs": float(fs),
                "n_records": int(n_rec),
                "duration": float(max_t)
            })
        return channels_info

    def get_records_info(self, file_obj, channel_index=0):
        """Return list of record indices (1-indexed for ADI) available for a channel."""
        if file_obj is None:
            return [1]
        try:
            ch = file_obj.channels[channel_index]
            n_rec = getattr(ch, 'n_records', file_obj.n_records)
            return list(range(1, n_rec + 1))
        except Exception:
            return list(range(1, getattr(file_obj, 'n_records', 1) + 1))

    def get_metadata(self, file_obj, file_path=None):
        """Return comprehensive metadata for the file and all channels."""
        path = file_path or self.current_file or "Unknown"
        size_mb = os.path.getsize(path) / (1024 * 1024) if os.path.exists(path) else 0.0

        if file_obj is None:
            return {
                "file_path": path,
                "file_name": os.path.basename(path),
                "file_size_mb": round(size_mb, 2),
                "is_mock": True,
                "n_channels": 1,
                "channel_names": ["Mock Rat ECG"],
                "n_records": 1,
                "duration_seconds": 5.0,
                "sampling_rate": 500.0,
                "comments": []
            }

        channels_info = self.get_channels_info(file_obj)
        comments = []
        try:
            if hasattr(file_obj, 'get_comments'):
                raw_c = file_obj.get_comments()
                if raw_c:
                    comments = [str(c) for c in raw_c]
        except Exception:
            pass

        return {
            "file_path": path,
            "file_name": os.path.basename(path),
            "file_size_mb": round(size_mb, 2),
            "is_mock": False,
            "n_channels": file_obj.n_channels if hasattr(file_obj, 'n_channels') else len(file_obj.channels),
            "channel_names": file_obj.channel_names if hasattr(file_obj, 'channel_names') else [c['name'] for c in channels_info],
            "n_records": file_obj.n_records,
            "duration_seconds": round(channels_info[0]['duration'], 2) if channels_info else 0.0,
            "sampling_rate": channels_info[0]['fs'] if channels_info else 1000.0,
            "channels_info": channels_info,
            "comments": comments
        }

    def get_channel_data(self, file_obj, channel_index=0, record_index=1):
        """Retrieve time vector, raw signal data, fs, channel name, and units."""
        if file_obj is None:
            return self._generate_mock_data()
        try:
            channel = file_obj.channels[channel_index]
            data = channel.get_data(record_index)
            fs = 1000.0
            if hasattr(channel, 'fs'):
                fs = channel.fs[0] if isinstance(channel.fs, (list, np.ndarray)) else channel.fs
            elif hasattr(channel, 'dt'):
                dt = channel.dt[0] if isinstance(channel.dt, (list, np.ndarray)) else channel.dt
                fs = 1.0 / dt if dt > 0 else 1000.0
            
            fs = float(fs)
            duration = len(data) / fs
            t = np.linspace(0, duration, len(data))
            channel_name = channel.name if hasattr(channel, 'name') else f"Channel {channel_index}"
            
            channel_units = "uV"
            if hasattr(channel, 'units') and len(channel.units) > 0:
                raw_u = channel.units[0]
                channel_units = "uV" if "" in raw_u else raw_u
            
            return t, data, fs, channel_name, channel_units
        except Exception as e:
            print(f"[!] Failed to read channel data ({e})")
            return self._generate_mock_data()

    def _generate_mock_data(self, duration=5, fs=500):
        t = np.linspace(0, duration, int(duration * fs))
        signal = 0.2 * np.sin(2 * np.pi * 6.0 * t) 
        noise = np.random.normal(0, 0.05, t.shape)
        
        step = int(fs / 6.0) # ~6 beats/sec = 360 BPM
        for i in range(0, len(signal), step):
            if i + 15 < len(signal):
                signal[i:i+5] += 0.15 
                signal[i+5:i+8] -= 0.2 
                signal[i+8:i+12] += 1.5 
                signal[i+12:i+15] -= 0.3 
                if i + 30 < len(signal):
                    signal[i+20:i+30] += 0.25

        return t, signal + noise, float(fs), "Mock Rat ECG", "mV"
