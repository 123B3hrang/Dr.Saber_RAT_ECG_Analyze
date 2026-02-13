"""
ECG Arrhythmia Dataset Downloader
Downloads specific arrhythmia samples from PhysioNet databases
"""

import wfdb
import os
from pathlib import Path

# Create data directory
DATA_DIR = Path("ecg_arrhythmia_data")
DATA_DIR.mkdir(exist_ok=True)

# Define records for each arrhythmia type
ARRHYTHMIA_RECORDS = {
    "Atrial_Fibrillation": {
        "database": "mitdb",
        "records": ["201", "203", "210", "217", "221"]
    },
    "Ventricular_Tachycardia": {
        "database": "mitdb",
        "records": ["207", "214", "221", "233"]
    },
    "PVC": {
        "database": "mitdb",
        "records": ["100", "106", "119", "200", "203", "208"]
    },
    "Atrial_Flutter": {
        "database": "mitdb",
        "records": ["202"]
    },
    "AV_Block": {
        "database": "mitdb",
        "records": ["222", "231", "232"]
    },
    "Sinus_Bradycardia": {
        "database": "mitdb",
        "records": ["103", "104"]
    },
    "Sinus_Tachycardia": {
        "database": "mitdb",
        "records": ["109", "111"]
    }
}

def download_record(record_name, database, arrhythmia_type):
    """Download a single ECG record with annotations"""
    try:
        # Create subdirectory for this arrhythmia
        arrhythmia_dir = DATA_DIR / arrhythmia_type
        arrhythmia_dir.mkdir(exist_ok=True)
        
        # Download record
        print(f"Downloading {record_name} from {database}...")
        record = wfdb.rdrecord(record_name, pn_dir=database)
        annotation = wfdb.rdann(record_name, 'atr', pn_dir=database)
        
        # Save to local directory
        wfdb.wrsamp(
            record_name=str(arrhythmia_dir / record_name),
            fs=record.fs,
            units=record.units,
            sig_name=record.sig_name,
            p_signal=record.p_signal
        )
        
        # Save annotation
        wfdb.wrann(
            record_name=str(arrhythmia_dir / record_name),
            extension='atr',
            sample=annotation.sample,
            symbol=annotation.symbol
        )
        
        print(f"✅ Saved: {arrhythmia_type}/{record_name}")
        return True
        
    except Exception as e:
        print(f"❌ Error downloading {record_name}: {e}")
        return False

def download_all_arrhythmias():
    """Download all defined arrhythmia records"""
    total = 0
    success = 0
    
    for arrhythmia_type, info in ARRHYTHMIA_RECORDS.items():
        print(f"\n{'='*60}")
        print(f"Downloading {arrhythmia_type} samples...")
        print(f"{'='*60}")
        
        for record in info["records"]:
            total += 1
            if download_record(record, info["database"], arrhythmia_type):
                success += 1
    
    print(f"\n{'='*60}")
    print(f"Download Complete: {success}/{total} successful")
    print(f"Data saved to: {DATA_DIR.absolute()}")
    print(f"{'='*60}")

if __name__ == "__main__":
    print("ECG Arrhythmia Dataset Downloader")
    print("="*60)
    download_all_arrhythmias()
