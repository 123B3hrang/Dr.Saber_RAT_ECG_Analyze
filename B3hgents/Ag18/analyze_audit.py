import json

with open('B3hgents/Ag18/audit_dataset_summary.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"{'Group':<22} | {'File':<24} | {'Recs':<4} | {'Durations (sec)':<40}")
print("-" * 95)
for d in data:
    durs = [str(r.get('duration_sec', 'err')) for r in d['records']]
    dur_str = ", ".join(durs)
    print(f"{d['group']:<22} | {d['file']:<24} | {d['n_records']:<4} | {dur_str:<40}")
