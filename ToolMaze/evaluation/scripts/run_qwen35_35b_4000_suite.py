#!/usr/bin/env python3
"""
Full 4,000 Tasks Benchmark Suite: Qwen 3.5 (35B MoE) CARE vs Baseline across C1..C4 (4 Workers).
Interleaved Category-by-Category Execution:
  For each topology category (C1, C2, C3, C4):
    1. Run CARE Agent on ALL 500 tasks (100 tasks x 5 modes P0..P4).
    2. Run Baseline Agent on ALL 500 tasks (100 tasks x 5 modes P0..P4).
    3. Compile category snapshot.
  Total: 4 categories x 500 tasks x 2 agents = 4,000 task evaluations.
  Consolidated summary saved to: evaluation/experiment_records/master_qwen35_35b_4000_full_comparison.json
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
MODEL = "qwen3.5:35b"
TIMEOUT = 600.0
MODES = ["P0", "P1", "P2", "P3", "P4"]
CATEGORIES = ["c1", "c2", "c3", "c4"]


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def run_single_eval_stage(category: str, agent_type: str, max_workers: int = 4, timeout: float = TIMEOUT) -> dict:
    run_id = f"qwen35_35b_{agent_type}_{category}_full"
    config_file = BASE_DIR / f"evaluation/configs/gemini_eval_config_{category}.yaml"
    log_file = BASE_DIR / f"eval_{run_id}.log"

    log("=" * 80)
    log(f"LAUNCHING STAGE: Category {category.upper()} | Agent: {agent_type.upper()}")
    log(f"Model: {MODEL} | Workers: {max_workers} | Full Dataset (500 tasks across P0..P4) | Run ID: {run_id}")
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
        "--max-workers", str(max_workers),
        "--run-id", run_id,
        "--modes", *MODES
    ]

    env = os.environ.copy()
    env["PYTHONPATH"] = str(BASE_DIR)
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = str(timeout)
    env["TOOLMAZE_REASONING_EFFORT"] = "none"

    t0 = time.time()
    with open(log_file, "a", encoding="utf-8") as f_out:
        f_out.write(f"\n--- [Stage Launch] {run_id} at {datetime.now().isoformat()} ---\n")
        f_out.flush()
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
            time.sleep(10)
            if log_file.exists():
                try:
                    with open(log_file, "r", encoding="utf-8", errors="replace") as f_read:
                        f_read.seek(last_pos)
                        chunk = f_read.read()
                        if chunk:
                            last_pos += len(chunk.encode("utf-8", errors="replace"))
                            for line in chunk.splitlines():
                                if any(k in line for k in ["Starting", "Result:", "Telemetry", "Passed", "Failed", "PRR", "TSR", "ERROR", "WARNING", "Key Insights"]):
                                    print(f"  [{run_id}] {line}", flush=True)
                except Exception:
                    pass

    dur = time.time() - t0
    ret = proc.returncode
    log(f"[{run_id}] Finished with exit code {ret} in {dur:.1f}s ({dur/60:.1f}m / {dur/3600:.2f}h).")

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
    parser = argparse.ArgumentParser(description="Full 4,000 Tasks Benchmark Suite: Qwen 3.5 (35B) across C1..C4")
    parser.add_argument("--categories", nargs="+", default=CATEGORIES, help="Categories to run (default: c1 c2 c3 c4)")
    parser.add_argument("--max-workers", type=int, default=4, help="Number of concurrent evaluation workers (default: 4)")
    parser.add_argument("--timeout", type=float, default=TIMEOUT, help="Per-request timeout (default: 600.0)")
    args = parser.parse_args()

    log("=" * 80)
    log("=== STARTING FULL 4,000 TASKS BENCHMARK SUITE: QWEN 3.5 (35B MoE) ===")
    log(f"Categories: {args.categories} | Model: {MODEL} | Workers: {args.max_workers} | Timeout: {args.timeout}s")
    log("=" * 80)

    all_results = {}
    c1_snap = BASE_DIR / 'evaluation/experiment_records/master_qwen35_35b_4000_c1_snapshot.json'
    if c1_snap.exists():
        try:
            with open(c1_snap, 'r', encoding='utf-8') as f:
                all_results.update(json.load(f))
            log(f'Loaded existing C1 snapshot ({len(all_results)} stages).')
        except Exception as e:
            log(f'Warning: could not load C1 snapshot: {e}')

    for cat in args.categories:
        log("\n" + "=" * 80)
        log(f">>> PROCESSING FULL CATEGORY {cat.upper()} (CARE then BASELINE, 1,000 Tasks) <<<")
        log("=" * 80)

        res_care = run_single_eval_stage(cat, "care", max_workers=args.max_workers, timeout=args.timeout)
        all_results[f"qwen35_35b_care_{cat}_full"] = res_care

        res_base = run_single_eval_stage(cat, "baseline", max_workers=args.max_workers, timeout=args.timeout)
        all_results[f"qwen35_35b_baseline_{cat}_full"] = res_base

        compile_and_save_summary(all_results, f"master_qwen35_35b_4000_{cat}_snapshot")

    compile_and_save_summary(all_results, "master_qwen35_35b_4000_full_comparison")
    log("=" * 80)
    log("=== ALL 4,000 TASKS BENCHMARK FOR QWEN 3.5 (35B) COMPLETED SUCCESSFULLY ===")
    log("=" * 80)


if __name__ == "__main__":
    main()
