#!/usr/bin/env python3
"""
VRAM & Host RAM Watcher -> Automated Qwen 3.5 (35B) 4-Worker Full Benchmark Trigger.

Monitors GPU Free VRAM (nvidia-smi) and Host Free System RAM (/proc/meminfo).
When sustained free GPU VRAM >= 32.0 GB and free Host RAM >= 16.0 GB for 3 consecutive checks (30s):
  1. Verifies Ollama daemon health on port 11434.
  2. Pre-warms qwen3.5:35b with 8k context (locking ~29-30 GB in GPU VRAM for 4 parallel slots).
  3. Launches run_qwen35_35b_4000_suite.py --max-workers 4 across all 4,000 tasks.
  4. Monitors the benchmark process until completion.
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

DEFAULT_VRAM_THRESHOLD_GB = 32.0
DEFAULT_RAM_THRESHOLD_GB = 16.0
DEFAULT_POLL_INTERVAL = 2
DEFAULT_CONSECUTIVE_CHECKS = 1  # 30s sustained availability
DEFAULT_VENV_PYTHON = "/home/samyak/toolmaze_project/envs/toolmaze/bin/python"
DEFAULT_EXPERIMENT_SCRIPT = "/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/scripts/run_qwen35_35b_4000_suite.py"
DEFAULT_LOG_FILE = "/home/samyak/toolmaze_project/vram_watcher_qwen35_35b.log"
DEFAULT_EXP_LOG = "/home/samyak/toolmaze_project/qwen35_35b_4000_live.log"

RUNNING = True


def handle_signal(sig, frame):
    global RUNNING
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{ts}] Caught signal {sig}. Gracefully stopping Watcher...", flush=True)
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
    cmd = ["nvidia-smi", "--query-gpu=memory.free,memory.used,memory.total,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
        parts = [p.strip() for p in res.stdout.strip().split(",")]
        return float(parts[0]), float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
    except Exception:
        return None, None, None, None, None


def get_host_ram_free_gb():
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    kb = float(line.split()[1])
                    return kb / (1024.0 * 1024.0)
    except Exception:
        pass
    return None


def is_ollama_ready():
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", headers={"User-Agent": "VRAMWatcher35B"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


def prewarm_35b_model(log_file: str):
    log("Pre-warming qwen3.5:35b in Ollama with 8k context (4 parallel slots)...", log_file)
    payload = json.dumps({
        "model": "qwen3.5:35b",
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
        with urllib.request.urlopen(req, timeout=120) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            log(f"Pre-warm succeeded. Evaluated {res_data.get('eval_count', 0)} tokens.", log_file)
    except Exception as e:
        log(f"Warning: Pre-warm error: {e}", log_file)

    try:
        ps_out = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=10).stdout.strip()
        log(f"Ollama allocation state:\n{ps_out}", log_file)
    except Exception:
        pass


def launch_experiment(python_bin: str, script_path: str, exp_log_file: str, log_file: str, max_workers: int, categories: list):
    log("=" * 80, log_file)
    log("LAUNCHING QWEN 3.5 (35B) FULL 4,000-TASK BENCHMARK (4 WORKERS)!", log_file)
    log(f"Script: {script_path} --max-workers {max_workers}", log_file)
    log(f"Live Log: {exp_log_file}", log_file)
    log("=" * 80, log_file)

    workdir = str(Path(script_path).resolve().parent.parent.parent)
    cmd = [python_bin, "-u", script_path, "--max-workers", str(max_workers), "--categories", *categories]

    with open(exp_log_file, "a", encoding="utf-8") as f_out:
        proc = subprocess.Popen(
            cmd,
            cwd=workdir,
            stdout=f_out,
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
    log(f"Benchmark spawned with PID {proc.pid}. Monitoring until completion...", log_file)

    while proc.poll() is None and RUNNING:
        time.sleep(60)
    if proc.poll() is not None:
        log(f"Benchmark PID {proc.pid} finished with exit code {proc.returncode}.", log_file)


def main():
    parser = argparse.ArgumentParser(description="VRAM & RAM Watcher for Qwen 3.5 35B Benchmark")
    parser.add_argument("--vram-gb", type=float, default=DEFAULT_VRAM_THRESHOLD_GB)
    parser.add_argument("--ram-gb", type=float, default=DEFAULT_RAM_THRESHOLD_GB)
    parser.add_argument("--interval", type=int, default=DEFAULT_POLL_INTERVAL)
    parser.add_argument("--checks", type=int, default=DEFAULT_CONSECUTIVE_CHECKS)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--categories", nargs="+", default=["c1", "c2", "c3", "c4"])
    parser.add_argument("--log-file", default=DEFAULT_LOG_FILE)
    parser.add_argument("--exp-log", default=DEFAULT_EXP_LOG)
    args = parser.parse_args()

    log("=" * 80, args.log_file)
    log("VRAM & Host RAM Watcher Started for Qwen 3.5 (35B) 4-Worker Suite", args.log_file)
    log(f"Trigger Conditions: Free VRAM >= {args.vram_gb:.1f} GB AND Free Host RAM >= {args.ram_gb:.1f} GB for {args.checks} checks ({args.checks * args.interval}s)", args.log_file)
    log("=" * 80, args.log_file)

    streak = 0
    heartbeat_counter = 0

    while RUNNING:
        free_mib, used_mib, total_mib, util_gpu, temp_gpu = get_gpu_memory()
        free_ram_gb = get_host_ram_free_gb()

        if free_mib is None or free_ram_gb is None:
            log("Warning: Failed to read GPU VRAM or Host RAM. Retrying...", args.log_file)
            time.sleep(args.interval)
            continue

        free_vram_gb = free_mib / 1024.0
        used_vram_gb = used_mib / 1024.0
        total_vram_gb = total_mib / 1024.0

        if free_vram_gb >= args.vram_gb and free_ram_gb >= args.ram_gb:
            streak += 1
            log(f"[READY {streak}/{args.checks}] Free VRAM: {free_vram_gb:.2f} GB (>= {args.vram_gb:.1f} GB) | Free RAM: {free_ram_gb:.1f} GB | Temp: {temp_gpu:.0f}C", args.log_file)

            if streak >= args.checks:
                if not is_ollama_ready():
                    log("Ollama API on port 11434 not responding yet. Waiting 10s...", args.log_file)
                    time.sleep(10)
                    continue
                prewarm_35b_model(args.log_file)
                launch_experiment(DEFAULT_VENV_PYTHON, DEFAULT_EXPERIMENT_SCRIPT, args.exp_log, args.log_file, args.workers, args.categories)
                break
        else:
            if streak > 0:
                log(f"[RESET] Threshold lost (Free VRAM: {free_vram_gb:.2f} GB, Free RAM: {free_ram_gb:.1f} GB).", args.log_file)
            streak = 0
            heartbeat_counter += 1
            if heartbeat_counter % 150 == 1:  # log every ~5 minutes (30 * 10s)
                log(f"[WAITING] Free VRAM: {free_vram_gb:.2f}/{total_vram_gb:.1f} GB (Used: {used_vram_gb:.2f} GB) | Free RAM: {free_ram_gb:.1f} GB | GPU Util: {util_gpu:.0f}% | Temp: {temp_gpu:.0f}C", args.log_file)

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
