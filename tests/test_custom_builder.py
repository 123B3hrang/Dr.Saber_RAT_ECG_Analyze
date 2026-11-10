import sys, os
sys.path.insert(0, os.path.abspath("."))
from modules.custom_arrhythmia_builder import CustomArrhythmiaManager, CustomArrhythmiaRule
from modules.data_loader import DataLoader
from modules.ecg_analysis import ECGAnalyzer

def main():
    mgr = CustomArrhythmiaManager()
    print(f"Loaded {len(mgr.rules)} custom rules successfully!")
    for r in mgr.rules:
        print(f"  • [{r.category}] {r.name}")

    loader = DataLoader()
    file_obj, _ = loader.load_file('Sample copy/ECG/G1 HF- OIL MALE/L1.adicht')
    t, raw, fs, ch_name, units = loader.get_channel_data(file_obj, 0, 4)

    analyzer = ECGAnalyzer(fs)
    peaks = analyzer.detect_r_peaks(raw)
    r_ana = analyzer.analyze_r_peaks(raw, peaks)

    print(f"\nEvaluating on G1 HF-OIL Male (Record 4, {len(peaks)} beats):")
    for r in mgr.rules:
        res = mgr.evaluate_rule(r, r_ana, raw, fs)
        print(f"  Rule '{r.name}': {res.status} | Events: {res.event_count} | Burden: {res.burden_pct}%")
        print(f"    Passed: {len(res.passed_conditions)}, Failed: {len(res.failed_conditions)}")
        print(f"    Verdict: {res.summary_verdict}")

if __name__ == "__main__":
    main()
