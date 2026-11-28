"""
Empirical Dataset Audit & Ingestion Benchmark
Agent: Ag18 (Prof. Dr. Heinrich)
Scope: 33 LabChart (.adicht) files across 8 experimental groups (G1-G8)
"""

import os
import sys
import glob
import json
import numpy as np
import adi
from scipy.signal import butter, filtfilt, find_peaks, iirnotch

# Add project root to sys.path
sys.path.insert(0, os.path.abspath("."))
from modules.arrhythmia_detection import RatArrhythmiaDetector
from modules.ecg_analysis import ECGAnalyzer
from modules.advanced_research import SignalQualityAssessor, WaveDelineator, HRVAnalyzer

DATASET_DIR = "Sample copy/ECG"

def audit_file(file_path):
    rel_path = os.path.relpath(file_path, DATASET_DIR)
    group_name = os.path.dirname(rel_path)
    file_name = os.path.basename(rel_path)
    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)

    try:
        f = adi.read_file(file_path)
        n_channels = len(f.channels)
        n_records = f.n_records

        channel_details = []
        for i, ch in enumerate(f.channels):
            ch_name = getattr(ch, 'name', f'Channel {i}')
            units = ch.units[0] if (hasattr(ch, 'units') and len(ch.units) > 0) else 'uV'
            fs = ch.fs[0] if isinstance(ch.fs, (list, np.ndarray)) else ch.fs
            max_t = ch.max_time[0] if isinstance(ch.max_time, (list, np.ndarray)) else ch.max_time
            channel_details.append({
                "index": i,
                "name": str(ch_name),
                "units": str(units),
                "fs": float(fs),
                "max_time_rec1": float(max_t)
            })

        # Inspect Record durations
        record_durations = []
        for r_idx in range(1, n_records + 1):
            try:
                rec_len = f.channels[0].get_data(r_idx)
                rec_fs = f.channels[0].fs[r_idx - 1] if isinstance(f.channels[0].fs, (list, np.ndarray)) else f.channels[0].fs
                dur = len(rec_len) / rec_fs if rec_fs > 0 else 0
                record_durations.append({
                    "record": r_idx,
                    "samples": len(rec_len),
                    "duration_sec": round(dur, 2)
                })
            except Exception as e:
                record_durations.append({"record": r_idx, "error": str(e)})

        return {
            "group": group_name,
            "file": file_name,
            "size_mb": round(file_size_mb, 2),
            "status": "SUCCESS",
            "n_channels": n_channels,
            "n_records": n_records,
            "channels": channel_details,
            "records": record_durations
        }
    except Exception as e:
        return {
            "group": group_name,
            "file": file_name,
            "size_mb": round(file_size_mb, 2),
            "status": "ERROR",
            "error": str(e)
        }

def run_audit():
    files = glob.glob(os.path.join(DATASET_DIR, "**", "*.adicht"), recursive=True)
    print(f"Found {len(files)} .adicht files.")
    
    results = []
    for fp in sorted(files):
        print(f"Auditing: {fp} ...")
        res = audit_file(fp)
        results.append(res)
    
    summary_path = "B3hgents/Ag18/audit_dataset_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nAudit complete. Saved to {summary_path}")

if __name__ == "__main__":
    run_audit()
