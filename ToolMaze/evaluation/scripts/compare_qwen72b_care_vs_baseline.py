#!/usr/bin/env python3
"""
Comparison Script: Qwen 2.5 (72B) CARE vs Baseline across Categories C1..C4.
Reads telemetry summaries and prints Markdown comparative tables.
"""

import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RECORDS_DIR = BASE_DIR / "evaluation/experiment_records"


def load_summary(run_id: str) -> dict:
    fpath = RECORDS_DIR / run_id / "run_summary.json"
    if fpath.exists():
        with open(fpath, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def format_table(categories=["c1", "c2", "c3", "c4"], limit=25):
    print("=" * 80)
    print(f"=== Qwen 2.5 (72B) Benchmark Comparison: CARE vs Baseline ===")
    print("=" * 80)

    for cat in categories:
        care_id = f"qwen72b_care_{cat}_{limit}"
        base_id = f"qwen72b_baseline_{cat}_{limit}"

        care_data = load_summary(care_id)
        base_data = load_summary(base_id)

        print(f"\n### Category {cat.upper()} (25 Tasks)")
        if not care_data and not base_data:
            print("  [No data available yet]")
            continue

        care_tsr = f"{care_data.get('pass_rate', 0.0) * 100:.1f}% ({care_data.get('passed_tasks', 0)}/{care_data.get('total_tasks', 0)})" if care_data else "Pending"
        base_tsr = f"{base_data.get('pass_rate', 0.0) * 100:.1f}% ({base_data.get('passed_tasks', 0)}/{base_data.get('total_tasks', 0)})" if base_data else "Pending"

        print(f"| Metric / Mode | Baseline (72B) | CARE (72B) | Delta / Improvement |")
        print(f"|---|---|---|---|")
        print(f"| **Overall TSR** | **{base_tsr}** | **{care_tsr}** | — |")

        modes = ["P0", "P1", "P2", "P3", "P4"]
        for m in modes:
            b_m = base_data.get("modes", {}).get(m, {}) if base_data else {}
            c_m = care_data.get("modes", {}).get(m, {}) if care_data else {}

            b_str = f"{b_m.get('tsr', 0.0)*100:.1f}% ({b_m.get('passed', 0)}/{b_m.get('total', 0)})" if b_m else "Pending"
            c_str = f"{c_m.get('tsr', 0.0)*100:.1f}% ({c_m.get('passed', 0)}/{c_m.get('total', 0)})" if c_m else "Pending"

            delta = ""
            if b_m and c_m and b_m.get('total', 0) > 0:
                diff = (c_m.get('tsr', 0.0) - b_m.get('tsr', 0.0)) * 100
                delta = f"{'+' if diff >= 0 else ''}{diff:.1f}%"

            print(f"| Mode {m} | {b_str} | {c_str} | {delta} |")


if __name__ == "__main__":
    format_table()
