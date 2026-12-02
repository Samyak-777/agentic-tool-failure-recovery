#!/usr/bin/env python3
"""
Lightweight VRAM Watcher & Automated 72B Experiment Trigger.

Monitors GPU VRAM on NVIDIA RTX PRO 6000 Blackwell Max-Q (96GB).
The moment free VRAM sustains >= 57 GB:
  1. Confirms stability over consecutive checks.
  2. Verifies Ollama daemon health.
  3. Pre-warms qwen2.5:72b with 8k context (locking 100% GPU VRAM residency).
  4. Spawns the Qwen 2.5 (72B) experiment and monitors it to completion.
"""

import os
import sys
import time
import json
import signal
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error

# Defaults
DEFAULT_THRESHOLD_GB = 57.0
DEFAULT_POLL_INTERVAL = 3  # Fast 3s polling to capture VRAM between queue jobs
DEFAULT_CONSECUTIVE_CHECKS = 1  # Immediate trigger the moment VRAM is freed
DEFAULT_VENV_PYTHON = "/home/samyak/toolmaze_project/envs/toolmaze/bin/python"
DEFAULT_EXPERIMENT_SCRIPT = "/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/scripts/run_qwen72b_4000_suite.py"
DEFAULT_LOG_FILE = "/home/samyak/toolmaze_project/vram_watcher.log"
DEFAULT_EXP_LOG = "/home/samyak/toolmaze_project/qwen72b_4000_live.log"

RUNNING = True


def handle_signal(sig, frame):
    global RUNNING
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{ts}] Caught signal {sig}. Gracefully stopping VRAM Watcher...", flush=True)
    RUNNING = False


signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)


def log(msg: str, log_file: str = None):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    if log_file:
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def get_gpu_memory():
    """Query nvidia-smi for free, used, and total VRAM in MiB."""
    cmd = ["nvidia-smi", "--query-gpu=memory.free,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
        parts = [p.strip() for p in res.stdout.strip().split(",")]
        free_mib = float(parts[0])
        used_mib = float(parts[1])
        total_mib = float(parts[2])
        util_gpu = float(parts[3])
        return free_mib, used_mib, total_mib, util_gpu
    except Exception as e:
        return None, None, None, None


def get_top_gpu_processes():
    """Get active compute processes taking GPU VRAM."""
    cmd = ["nvidia-smi", "--query-compute-apps=pid,process_name,used_gpu_memory", "--format=csv,noheader"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
        lines = [line.strip() for line in res.stdout.strip().splitlines() if line.strip()]
        return lines
    except Exception:
        return []


def is_ollama_ready():
    """Check if Ollama server is responding to HTTP queries."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", headers={"User-Agent": "VRAMWatcher"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


def prewarm_72b_model(log_file: str):
    """Pre-warm qwen2.5:72b in Ollama to lock 100% GPU VRAM."""
    log("Pre-warming qwen2.5:72b in Ollama with 8k context...", log_file)
    payload = json.dumps({
        "model": "qwen2.5:72b",
        "prompt": "Hello",
        "stream": False,
        "options": {"num_ctx": 8192}
    }).encode("utf-8")

    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            log(f"Model pre-warm succeeded. Evaluated {res_data.get('eval_count', 0)} tokens.", log_file)
    except Exception as e:
        log(f"Warning: Pre-warm request error: {e}", log_file)

    # Check ollama ps
    try:
        ps_out = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=10).stdout.strip()
        log(f"Ollama allocation state:\n{ps_out}", log_file)
    except Exception:
        pass


def launch_experiment(cmd_str: str, exp_log_file: str, log_file: str):
    """Launch the 72B experiment process and monitor it."""
    log("=" * 80, log_file)
    log(f"🚀 LAUNCHING 72B EXPERIMENT!", log_file)
    log(f"Command: {cmd_str}", log_file)
    log(f"Live Log File: {exp_log_file}", log_file)
    log("=" * 80, log_file)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = "600.0"

    t0 = time.time()
    with open(exp_log_file, "a", encoding="utf-8") as f_out:
        f_out.write(f"\n--- [VRAM Watcher] Experiment Launched at {datetime.now().isoformat()} ---\n")
        f_out.flush()
        proc = subprocess.Popen(
            cmd_str,
            shell=True,
            env=env,
            stdout=f_out,
            stderr=subprocess.STDOUT,
            preexec_fn=os.setsid
        )

    log(f"Experiment process spawned with PID: {proc.pid}. Monitoring execution...", log_file)

    while proc.poll() is None and RUNNING:
        time.sleep(10)

    dur = time.time() - t0
    ret = proc.returncode
    log(f"Experiment process {proc.pid} finished with exit code {ret} after {dur:.1f}s ({dur/60:.1f}m).", log_file)
    return ret


def main():
    parser = argparse.ArgumentParser(description="Lightweight VRAM Watcher & 72B Trigger")
    parser.add_argument("--threshold-gb", type=float, default=DEFAULT_THRESHOLD_GB,
                        help=f"Free VRAM threshold in GB to trigger experiment (default: {DEFAULT_THRESHOLD_GB})")
    parser.add_argument("--poll-interval", type=int, default=DEFAULT_POLL_INTERVAL,
                        help=f"Polling interval in seconds (default: {DEFAULT_POLL_INTERVAL})")
    parser.add_argument("--consecutive-checks", type=int, default=DEFAULT_CONSECUTIVE_CHECKS,
                        help=f"Required consecutive checks above threshold (default: {DEFAULT_CONSECUTIVE_CHECKS})")
    parser.add_argument("--cmd", type=str, default="",
                        help="Command to run when triggered (default: runs run_full_interleaved_qwen72b.py)")
    parser.add_argument("--log-file", type=str, default=DEFAULT_LOG_FILE,
                        help=f"Watcher log file path (default: {DEFAULT_LOG_FILE})")
    parser.add_argument("--exp-log", type=str, default=DEFAULT_EXP_LOG,
                        help=f"Experiment output log file path (default: {DEFAULT_EXP_LOG})")
    parser.add_argument("--watch-pid", type=int, default=3748013,
                        help="PID of blocking process (PatchTST) to monitor for termination")
    parser.add_argument("--dry-run", action="store_true",
                        help="Simulate trigger without actually spawning the experiment")
    args = parser.parse_args()

    threshold_mib = args.threshold_gb * 1024.0

    if not args.cmd:
        py_exec = DEFAULT_VENV_PYTHON if os.path.exists(DEFAULT_VENV_PYTHON) else sys.executable
        exp_script = DEFAULT_EXPERIMENT_SCRIPT
        args.cmd = f"{py_exec} {exp_script}"

    log("=" * 80, args.log_file)
    log("=== VRAM Watcher Initialized ===", args.log_file)
    log(f"Target VRAM Threshold: {args.threshold_gb:.1f} GB ({threshold_mib:.0f} MiB)", args.log_file)
    log(f"Polling Interval: {args.poll_interval}s | Required Stable Checks: {args.consecutive_checks}", args.log_file)
    log(f"Target Experiment Command: {args.cmd}", args.log_file)
    log(f"Log File: {args.log_file}", args.log_file)
    log(f"Experiment Log File: {args.exp_log}", args.log_file)
    if args.watch_pid:
        log(f"Tracking Process PID: {args.watch_pid} (PatchTST)", args.log_file)
    if args.dry_run:
        log("[DRY-RUN MODE ENABLED] Will log trigger without executing command.", args.log_file)
    log("=" * 80, args.log_file)

    consecutive_hits = 0
    watch_pid_active = True if args.watch_pid else False

    while RUNNING:
        if watch_pid_active:
            if not os.path.exists(f"/proc/{args.watch_pid}"):
                log(f"🔔 NOTIFICATION: Watched process (PID {args.watch_pid} - PatchTST) has terminated! Checking freed VRAM...", args.log_file)
                watch_pid_active = False

        free_mib, used_mib, total_mib, util_gpu = get_gpu_memory()

        if free_mib is None:
            log("Warning: Failed to query GPU metrics via nvidia-smi. Retrying in 10s...", args.log_file)
            time.sleep(10)
            continue

        free_gb = free_mib / 1024.0
        used_gb = used_mib / 1024.0
        total_gb = total_mib / 1024.0

        if free_mib >= threshold_mib:
            consecutive_hits += 1
            log(f"🎯 VRAM Condition MET: {free_gb:.2f} GB free ({free_mib:.0f}/{total_mib:.0f} MiB) | Stability: [{consecutive_hits}/{args.consecutive_checks}]", args.log_file)

            if consecutive_hits >= args.consecutive_checks:
                log(f"🎉 SUSTAINED VRAM TRIGGER: {free_gb:.2f} GB free >= {args.threshold_gb:.1f} GB for {consecutive_hits * args.poll_interval}s!", args.log_file)

                if args.dry_run:
                    log("[DRY-RUN] Threshold reached. Exiting without launching.", args.log_file)
                    break

                # 1. Check Ollama
                if not is_ollama_ready():
                    log("Warning: Ollama service does not appear to be responding on port 11434. Waiting 10s...", args.log_file)
                    time.sleep(10)

                # 2. Pre-warm 72B model into 100% GPU VRAM
                prewarm_72b_model(args.log_file)

                # 3. Launch experiment
                launch_experiment(args.cmd, args.exp_log, args.log_file)
                log("Watcher task completed. Exiting.", args.log_file)
                break
        else:
            if consecutive_hits > 0:
                log(f"VRAM dipped back below threshold ({free_gb:.2f} GB < {args.threshold_gb:.1f} GB). Resetting stability counter.", args.log_file)
            consecutive_hits = 0

            # Periodic status log
            active_procs = get_top_gpu_processes()
            proc_summary = f"{len(active_procs)} compute jobs active"
            if active_procs:
                top_pids = [p.split(",")[0].strip() for p in active_procs[:3]]
                proc_summary += f" (PIDs: {', '.join(top_pids)}...)"

            log(f"Monitoring: Free VRAM = {free_gb:.2f} GB ({free_mib:.0f} MiB) | Used = {used_gb:.2f} GB | GPU Util = {util_gpu:.0f}% | {proc_summary}", args.log_file)

        time.sleep(args.poll_interval)


if __name__ == "__main__":
    main()

