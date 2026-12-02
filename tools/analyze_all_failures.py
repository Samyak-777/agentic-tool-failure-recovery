import json, os
from collections import defaultdict

runs = [
    'qwen14b_care_c3_50',
    'qwen14b_care_c4_50',
    'qwen32b_care_c3_50',
    'qwen32b_care_c4_50'
]

base_dir = 'ToolMaze/evaluation/experiment_records'

for r in runs:
    p = os.path.join(base_dir, r, 'failure_summary.json')
    if not os.path.exists(p):
        print(f"Skipping {r}, not found")
        continue
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    print(f"\n==================================================")
    print(f"=== {r} (Total failures: {d['failure_count']}) ===")
    print(f"==================================================")
    cat_counts = defaultdict(int)
    for item in d['failures']:
        mode = item.get('mode')
        reason = item.get('failure_reason', '')
        if 'missing_tools' in reason:
            cat = 'Missing Tools (premature stop / incomplete valid path)'
        elif 'Sanity Ignorance' in reason:
            cat = 'Sanity Ignorance (used corrupted data without retry)'
        elif 'failed permanently but agent did not complete another valid path' in reason:
            cat = 'Permanent Reroute Incomplete (failed to complete alternate branch)'
        elif 'neither led to a completed retried path' in reason:
            cat = 'Transient Retry Incomplete (retried but path not completed)'
        elif 'no perturbed' in reason:
            cat = 'Perturbation Not Reached (deviated or stalled before victim tool)'
        elif 'no complete valid path executed successfully' in reason:
            cat = 'Incomplete Valid Path (partial execution of mesh/DAG)'
        else:
            cat = 'Other: ' + reason[:50]
        cat_counts[f"[{mode}] {cat}"] += 1
    for k, v in sorted(cat_counts.items()):
        print(f"  {k}: {v}")

