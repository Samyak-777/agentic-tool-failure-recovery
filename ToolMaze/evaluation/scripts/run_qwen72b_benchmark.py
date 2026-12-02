#!/usr/bin/env python3
"""
Master Orchestration Script for Qwen 2.5 (72B) on ToolMaze Benchmark.
Executes CARE Agent evaluation across categories (C1, C2, C3, C4) sequentially.
Configured for Option 1: Hybrid VRAM + RAM execution with extended timeout.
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


def parse_args():
    parser = argparse.ArgumentParser(description="Run Qwen 2.5 72B evaluation across ToolMaze categories")
    parser.add_argument("--categories", nargs="+", default=["c1", "c2", "c3", "c4"], choices=["c1", "c2", "c3", "c4"],
                        help="Categories to evaluate")
    parser.add_argument("--limit", type=int, default=25, help="Number of tasks per category (default: 25)")
    parser.add_argument("--modes", nargs="+", default=["P0", "P1", "P2", "P3", "P4"], help="Perturbation modes")
    parser.add_argument("--model", type=str, default="qwen2.5:72b", help="Model name in Ollama")
    parser.add_argument("--agent-type", type=str, default="care", choices=["care", "baseline"])
    parser.add_argument("--timeout", type=float, default=300.0, help="Per-request timeout in seconds (default: 300.0)")
    parser.add_argument("--max-workers", type=int, default=1, help="Max workers (default: 1 for hybrid VRAM/RAM)")
    parser.add_argument("--output-dir", type=str, default="", help="Custom output directory")
    return parser.parse_args()


def run_stage(category: str, args: argparse.Namespace) -> dict:
    run_id = f"qwen72b_{args.agent_type}_{category}_{args.limit}"
    config_file = BASE_DIR / f"evaluation/configs/gemini_eval_config_{category}.yaml"
    log_file = BASE_DIR / f"eval_{run_id}.log"

    print("\n" + "=" * 80)
    print(f"STARTING STAGE: Category {category.upper()} ({args.limit} tasks)")
    print(f"Model: {args.model} | Agent: {args.agent_type} | Run ID: {run_id}")
    print(f"Timeout: {args.timeout}s | Workers: {args.max_workers} | Modes: {args.modes}")
    print(f"Log File: {log_file}")
    print(f"Start Time: {datetime.now().isoformat()}")
    print("=" * 80 + "\n", flush=True)

    cmd = [
        sys.executable,
        str(BASE_DIR / "evaluation/scripts/run_eval_care.py"),
        "--config", str(config_file),
        "--backend", "ollama",
        "--model", args.model,
        "--agent-type", args.agent_type,
        "--category", category,
        "--limit", str(args.limit),
        "--max-workers", str(args.max_workers),
        "--no-resume",
        "--run-id", run_id,
    ]
    if args.modes:
        cmd.extend(["--modes"] + args.modes)
    if args.output_dir:
        cmd.extend(["--output-dir", args.output_dir])

    t0 = time.time()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(BASE_DIR)
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = str(args.timeout)

    with open(log_file, "w", encoding="utf-8") as f_log:
        proc = subprocess.Popen(
            cmd,
            cwd=str(BASE_DIR),
            env=env,
            stdout=f_log,
            stderr=subprocess.STDOUT,
        )

        print(f"[{run_id}] Background PID: {proc.pid}. Streaming progress...", flush=True)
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
    retcode = proc.returncode
    print(f"\n[{run_id}] Finished with return code {retcode} in {dur:.1f}s ({dur/60:.1f}m).", flush=True)

    summary_file = BASE_DIR / f"evaluation/experiment_records/{run_id}/run_summary.json"
    if summary_file.exists():
        try:
            with open(summary_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error reading {summary_file}: {e}", flush=True)
    return {"run_id": run_id, "status": "no_summary_found", "return_code": retcode, "duration_s": dur}


def compile_comparison(all_results: dict):
    out_path = BASE_DIR / "evaluation/experiment_records/master_qwen72b_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    print("\n" + "#" * 80)
    print("MASTER QWEN 2.5 72B BENCHMARK COMPLETED")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"Consolidated results saved to: {out_path}")
    print("#" * 80 + "\n")


def main():
    args = parse_args()
    print("=" * 80)
    print(f"=== ToolMaze Qwen 2.5 72B Master Benchmark Runner ===")
    print(f"Model: {args.model} (Hybrid VRAM/RAM Mode)")
    print(f"Categories: {args.categories}")
    print(f"Tasks per category: {args.limit}")
    print(f"Modes: {args.modes}")
    print(f"Timeout: {args.timeout}s")
    print("=" * 80 + "\n")

    overall_start = time.time()
    all_results = {}

    for cat in args.categories:
        res = run_stage(cat, args)
        all_results[cat] = res

    compile_comparison(all_results)
    tot_dur = time.time() - overall_start
    print(f"Total Wall-Clock Time: {tot_dur:.1f}s ({tot_dur/60:.1f} minutes).", flush=True)


if __name__ == "__main__":
    main()
