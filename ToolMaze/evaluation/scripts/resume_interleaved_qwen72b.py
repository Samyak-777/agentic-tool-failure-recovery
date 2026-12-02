#!/usr/bin/env python3
"""
Resume Interleaved Master Orchestration Script: Qwen 2.5 (72B) CARE vs Baseline.
Picks up from Stage: C3 Baseline, following server maintenance restart.
Remaining Stages:
  1. C3 Baseline (25 tasks)
  2. C4 CARE (25 tasks)
  3. C4 Baseline (25 tasks)
  4. Compile Master Comparative Report (C1..C4 CARE vs Baseline)
"""

import os
import sys
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL = "qwen2.5:72b"
TIMEOUT = 600.0
LIMIT = 25
MODES = ["P0", "P1", "P2", "P3", "P4"]


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def run_single_eval_stage(category: str, agent_type: str, limit: int = LIMIT) -> dict:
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
    env["TOOLMAZE_REQUEST_TIMEOUT"] = str(TIMEOUT)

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
    log("=== Resuming Master Interleaved Qwen 2.5 (72B) Orchestrator ===")

    all_results = {}
    completed = [
        "qwen72b_care_c1_25",
        "qwen72b_baseline_c1_25",
        "qwen72b_care_c2_25",
        "qwen72b_baseline_c2_25",
        "qwen72b_care_c3_25"
    ]
    for cid in completed:
        s_file = BASE_DIR / f"evaluation/experiment_records/{cid}/run_summary.json"
        if s_file.exists():
            with open(s_file, "r", encoding="utf-8") as f:
                all_results[cid] = json.load(f)
            log(f"Loaded existing record: {cid}")

    # 1. Run C3 Baseline
    res_c3_base = run_single_eval_stage("c3", "baseline")
    all_results[f"qwen72b_baseline_c3_{LIMIT}"] = res_c3_base
    compile_and_save_summary(all_results, "master_qwen72b_c1_c2_c3_comparison")
    log(">>> C1, C2, & C3 COMPARISON SAVED <<<")

    # 2. Run C4 CARE
    res_c4_care = run_single_eval_stage("c4", "care")
    all_results[f"qwen72b_care_c4_{LIMIT}"] = res_c4_care

    # 3. Run C4 Baseline
    res_c4_base = run_single_eval_stage("c4", "baseline")
    all_results[f"qwen72b_baseline_c4_{LIMIT}"] = res_c4_base

    # 4. Re-run C1 CARE & Baseline with create_document schema fix
    log(">>> Re-evaluating Category C1 (with create_document schema fix) <<<")
    res_c1_care_fix = run_single_eval_stage("c1", "care")
    all_results[f"qwen72b_care_c1_{LIMIT}"] = res_c1_care_fix
    res_c1_base_fix = run_single_eval_stage("c1", "baseline")
    all_results[f"qwen72b_baseline_c1_{LIMIT}"] = res_c1_base_fix

    # 5. Final Master Comparison
    compile_and_save_summary(all_results, "master_qwen72b_full_comparison")
    log("=== ALL 4 CATEGORIES (CARE vs BASELINE) COMPLETED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()

