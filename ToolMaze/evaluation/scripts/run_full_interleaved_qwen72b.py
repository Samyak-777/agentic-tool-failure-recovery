#!/usr/bin/env python3
"""
Master Interleaved Orchestration Script: Qwen 2.5 (72B) CARE vs Baseline across C1..C4.
Option 1 Execution:
  For each topology category (C1, C2, C3, C4):
    1. Execute CARE evaluation (25 tasks across P0..P4).
    2. Execute Baseline evaluation (25 tasks across P0..P4) on the exact same tasks.
    3. Save paired intermediate telemetry.
  Finally:
    Compile master comparison across all 4 categories and output comparison report.
"""

import os
import sys
import json
import time
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL = "qwen2.5:72b"
TIMEOUT = 600.0
LIMIT = 25
MODES = ["P0", "P1", "P2", "P3", "P4"]
CATEGORIES = ["c1", "c2", "c3", "c4"]


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def run_single_eval_stage(category: str, agent_type: str, limit: int = LIMIT, timeout: float = TIMEOUT) -> dict:
    run_id = f"qwen72b_{agent_type}_{category}_{limit}"
    config_file = BASE_DIR / f"evaluation/configs/gemini_eval_config_{category}.yaml"
    log_file = BASE_DIR / f"eval_{run_id}.log"

    log("=" * 80)
    log(f"LAUNCHING STAGE: Category {category.upper()} | Agent: {agent_type.upper()}")
    log(f"Model: {MODEL} | Tasks: {limit} | Run ID: {run_id}")
    log(f"Log File: {log_file}")
    log("=" * 80)

    cmd = [
        sys.executable,
        str(BASE_DIR / "evaluation/scripts/run_eval_care.py"),
        "--config", str(config_file),
        "--backend", "ollama",
        "--model", MODEL,
        "--agent-type", agent_type,
        "--category", category,
        "--limit", str(limit),
        "--max-workers", "1",
        "--no-resume",
        "--run-id", run_id,
        "--modes", *MODES
    ]

    env = os.environ.copy()
    env["PYTHONPATH"] = str(BASE_DIR)
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = str(timeout)

    t0 = time.time()
    with open(log_file, "w", encoding="utf-8") as f_out:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            env=env,
            stdout=f_out,
            stderr=subprocess.STDOUT
        )
        log(f"[{run_id}] Subprocess PID: {proc.pid}. Monitoring progress...")

        last_pos = 0
        while proc.poll() is None:
            time.sleep(5)
            if log_file.exists():
                with open(log_file, "r", encoding="utf-8", errors="replace") as f_read:
                    f_read.seek(last_pos)
                    chunk = f_read.read()
                    if chunk:
                        last_pos += len(chunk.encode("utf-8", errors="replace"))
                        for line in chunk.splitlines():
                            if any(k in line for k in ["Starting", "Result:", "Telemetry", "Passed", "Failed", "PRR", "TSR", "ERROR", "WARNING", "Key Insights"]):
                                print(f"  [{run_id}] {line}", flush=True)

    dur = time.time() - t0
    ret = proc.returncode
    log(f"[{run_id}] Finished with code {ret} in {dur:.1f}s ({dur/60:.1f}m).")

    summary_file = BASE_DIR / f"evaluation/experiment_records/{run_id}/run_summary.json"
    if summary_file.exists():
        try:
            with open(summary_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log(f"Failed to load summary {summary_file}: {e}")
    return {"run_id": run_id, "category": category, "agent_type": agent_type, "return_code": ret, "duration_s": dur}


def compile_and_save_summary(data: dict, out_name: str):
    out_path = BASE_DIR / f"evaluation/experiment_records/{out_name}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    log(f"Saved consolidated comparison to: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Master Interleaved Qwen 2.5 (72B) Runner across C1..C4")
    parser.add_argument("--limit", type=int, default=LIMIT, help="Number of tasks per category (default: 25)")
    parser.add_argument("--timeout", type=float, default=TIMEOUT, help="Per-request timeout (default: 600.0)")
    parser.add_argument("--categories", nargs="+", default=CATEGORIES, help="Categories to run (default: c1 c2 c3 c4)")
    args = parser.parse_args()

    log("=== Starting Master Interleaved Qwen 2.5 (72B) Orchestrator ===")
    log(f"Categories: {args.categories} | Limit per stage: {args.limit} | Timeout: {args.timeout}s")

    all_results = {}

    for cat in args.categories:
        log(f"\n>>> PROCESSING CATEGORY {cat.upper()} (CARE then BASELINE) <<<")
        # 1. Run CARE
        res_care = run_single_eval_stage(cat, "care", limit=args.limit, timeout=args.timeout)
        all_results[f"qwen72b_care_{cat}_{args.limit}"] = res_care

        # 2. Run Baseline
        res_base = run_single_eval_stage(cat, "baseline", limit=args.limit, timeout=args.timeout)
        all_results[f"qwen72b_baseline_{cat}_{args.limit}"] = res_base

        # Save intermediate snapshot
        compile_and_save_summary(all_results, f"master_qwen72b_{cat}_snapshot")

    # Final Master Compilation
    compile_and_save_summary(all_results, "master_qwen72b_full_comparison")
    log("=== ALL CATEGORIES (CARE vs BASELINE) COMPLETED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
