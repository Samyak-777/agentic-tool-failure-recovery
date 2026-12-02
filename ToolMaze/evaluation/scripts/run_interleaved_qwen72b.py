#!/usr/bin/env python3
"""
Interleaved Master Orchestration Script: Qwen 2.5 (72B) CARE vs Baseline.
Option 1 Execution:
  1. Wait for current C2 CARE stage to finish.
  2. Terminate legacy sequential runner PID.
  3. Run C1 Baseline (25 tasks).
  4. Run C2 Baseline (25 tasks).
  5. Generate consolidated C1 & C2 comparison table.
  6. Run C3 CARE -> C3 Baseline.
  7. Run C4 CARE -> C4 Baseline.
  8. Output full publication comparison table across C1..C4.
"""

import os
import sys
import json
import time
import signal
import subprocess
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL = "qwen2.5:72b"
TIMEOUT = 300.0
LIMIT = 25
MODES = ["P0", "P1", "P2", "P3", "P4"]


def log(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def is_proc_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def wait_for_stage_c2_care():
    log("Checking active C2 CARE evaluation...")
    c2_log = BASE_DIR / "eval_qwen72b_care_c2_25.log"
    while True:
        if c2_log.exists():
            with open(c2_log, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
                if "EVALUATION COMPLETE: [CARE] on Category C2" in content or "Telemetry finalized" in content:
                    log("✓ Stage 2 (Category C2 CARE) has COMPLETED!")
                    break
        time.sleep(10)


def terminate_pid(pid: int):
    if pid and is_proc_running(pid):
        log(f"Terminating parent runner PID {pid} to take over orchestration...")
        try:
            os.kill(pid, signal.SIGTERM)
            time.sleep(2)
            if is_proc_running(pid):
                os.kill(pid, signal.SIGKILL)
            log(f"Successfully stopped PID {pid}.")
        except Exception as e:
            log(f"Error terminating PID {pid}: {e}")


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
    log("=== Starting Master Interleaved Qwen 2.5 (72B) Orchestrator ===")
    
    # Check parent PID 1304388
    parent_pid = 1304388

    # 1. Wait for active C2 CARE to complete
    wait_for_stage_c2_care()

    # 2. Terminate legacy parent runner before it starts C3 CARE
    terminate_pid(parent_pid)

    all_results = {}

    # Read already completed CARE summaries
    c1_care_file = BASE_DIR / f"evaluation/experiment_records/qwen72b_care_c1_{LIMIT}/run_summary.json"
    if c1_care_file.exists():
        with open(c1_care_file, "r", encoding="utf-8") as f:
            all_results[f"qwen72b_care_c1_{LIMIT}"] = json.load(f)

    c2_care_file = BASE_DIR / f"evaluation/experiment_records/qwen72b_care_c2_{LIMIT}/run_summary.json"
    if c2_care_file.exists():
        with open(c2_care_file, "r", encoding="utf-8") as f:
            all_results[f"qwen72b_care_c2_{LIMIT}"] = json.load(f)

    # 3. Run Stage 1 Baseline (Category C1)
    res_c1_base = run_single_eval_stage("c1", "baseline")
    all_results[f"qwen72b_baseline_c1_{LIMIT}"] = res_c1_base

    # 4. Run Stage 2 Baseline (Category C2)
    res_c2_base = run_single_eval_stage("c2", "baseline")
    all_results[f"qwen72b_baseline_c2_{LIMIT}"] = res_c2_base

    # 5. Compile C1 & C2 Comparison Table
    compile_and_save_summary(all_results, "master_qwen72b_c1_c2_comparison")
    log(">>> C1 & C2 SIDE-BY-SIDE EVALUATION COMPLETED <<<")

    # 6. Run Stage 3 CARE & Baseline
    res_c3_care = run_single_eval_stage("c3", "care")
    all_results[f"qwen72b_care_c3_{LIMIT}"] = res_c3_care

    res_c3_base = run_single_eval_stage("c3", "baseline")
    all_results[f"qwen72b_baseline_c3_{LIMIT}"] = res_c3_base

    # 7. Run Stage 4 CARE & Baseline
    res_c4_care = run_single_eval_stage("c4", "care")
    all_results[f"qwen72b_care_c4_{LIMIT}"] = res_c4_care

    res_c4_base = run_single_eval_stage("c4", "baseline")
    all_results[f"qwen72b_baseline_c4_{LIMIT}"] = res_c4_base

    # 8. Compile Master Comparison across all categories
    compile_and_save_summary(all_results, "master_qwen72b_full_comparison")
    log("=== ALL 4 CATEGORIES (CARE vs BASELINE) COMPLETED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
