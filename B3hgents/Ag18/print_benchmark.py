import json

with open('B3hgents/Ag18/representative_benchmark_results.json', 'r', encoding='utf-8') as f:
    res = json.load(f)

for grp, d in res.items():
    print(f"=== {grp} ({d['file']}, Rec {d['record_used']}) ===")
    print(f"  Duration: {d['duration_sec']} s, Total Beats: {d['total_beats']}, HR: {d['heart_rate_bpm']} BPM, CV: {d['rr_cv_pct']}%, SQI: {d['sqi_score']}% ({d['sqi_grade']})")
    print(f"  Detected: {d['detected_arrhythmias']}")
    print(f"  Counts: PVC={d['candidate_counts']['pvc_count']}, PAC={d['candidate_counts']['pac_count']}, Pauses={d['candidate_counts']['pause_count']}")
    print(f"  Burden: PVC={d['burden_pct']['pvc_burden']}%, PAC={d['burden_pct']['pac_burden']}%, Pause={d['burden_pct']['pause_burden']}%\n")
