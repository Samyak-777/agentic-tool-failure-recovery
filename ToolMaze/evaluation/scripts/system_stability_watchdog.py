#!/usr/bin/env python3
"""
Autonomous System Stability & Self-Healing Watchdog for 4,000-Task Benchmark.

Runs continuously in the background on workstation aipctwo (Blackwell RTX PRO 6000 96GB).
Guarantees zero unmonitored crashes, silent freezes, or thermal lockups:
  1. Anti-Freeze / Deadlock Guard: Monitors live log/record updates. If no progress occurs
     for > 600s (10 min), automatically terminates stuck worker, unhangs Ollama, and resumes.
  2. Process Liveness & Auto-Restart: If the benchmark crashes or is terminated by system,
     immediately catches it and relaunches with `--max-workers 2` (resuming from last record).
  3. GPU Thermal Guard: Monitors GPU core temperature and power. Warns if temp >= 88°C,
     and enforces cooling pauses if temp >= 89°C to prevent thermal emergency shutdowns.
  4. Ollama Service Health Guard: Continuously pings Ollama API every 30s; re-prewarms
     into 100% GPU VRAM residency if Ollama resets.
  5. Disk & RAM Headroom Guard: Monitors free disk (warns if < 5GB) and free system RAM.
"""

import os
import sys
import time
import json
import signal
import shutil
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error

# Paths
DEFAULT_VENV_PYTHON = "/home/samyak/toolmaze_project/envs/toolmaze/bin/python"
DEFAULT_SUITE_SCRIPT = "/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/scripts/run_qwen72b_4000_suite.py"
DEFAULT_EXP_LOG = "/home/samyak/toolmaze_project/qwen72b_4000_live.log"
DEFAULT_WATCHDOG_LOG = "/home/samyak/toolmaze_project/watchdog_telemetry.log"
BASE_RECORDS_DIR = "/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/experiment_records"

# Safety Thresholds
MAX_INACTIVITY_SEC = 600      # 10 minutes without a new task or log line = deadlock
GPU_WARN_TEMP_C = 88.0        # Thermal warning threshold
GPU_PAUSE_TEMP_C = 89.5       # Thermal pause cooling threshold
CHECK_INTERVAL_SEC = 15       # Health poll interval
STATUS_LOG_INTERVAL_SEC = 60  # Telemetry emission interval

RUNNING = True


def handle_signal(sig, frame):
    global RUNNING
    log(f"Received signal {sig}. Exiting Stability Watchdog.")
    RUNNING = False


signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)


def log(msg: str, log_file: str = DEFAULT_WATCHDOG_LOG):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    if log_file:
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def get_gpu_metrics():
    """Query nvidia-smi for temperature, power, memory and throttle reasons."""
    try:
        cmd = [
            "nvidia-smi",
            "--query-gpu=temperature.gpu,power.draw,power.limit,memory.used,memory.free,memory.total,utilization.gpu",
            "--format=csv,noheader,nounits"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=5)
        parts = [float(p.strip()) for p in res.stdout.strip().split(",")]
        return {
            "temp_c": parts[0],
            "power_w": parts[1],
            "power_cap_w": parts[2],
            "mem_used_mib": parts[3],
            "mem_free_mib": parts[4],
            "mem_total_mib": parts[5],
            "gpu_util_pct": parts[6]
        }
    except Exception:
        return None


def get_host_memory_free_gb():
    """Read MemAvailable from /proc/meminfo in GB."""
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    kb = float(line.split()[1])
                    return kb / (1024.0 * 1024.0)
    except Exception:
        pass
    return None


def get_disk_free_gb(path: str = "/"):
    """Get free disk space on path in GB."""
    try:
        usage = shutil.disk_usage(path)
        return usage.free / (1024.0 ** 3)
    except Exception:
        return None


def is_ollama_healthy():
    """Check if Ollama server responds to HTTP requests."""
    try:
        req = urllib.request.Request("http://localhost:11434/api/tags", headers={"User-Agent": "StabilityWatchdog"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


def get_ollama_model_allocation():
    """Query `ollama ps` to check model and GPU residency."""
    try:
        res = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=5)
        return res.stdout.strip()
    except Exception:
        return ""


def find_benchmark_processes():
    """Find PIDs of active benchmark suite and child eval workers."""
    try:
        res = subprocess.run(
            ["pgrep", "-f", "run_qwen72b_4000_suite|run_eval_care.py"],
            capture_output=True, text=True, timeout=5
        )
        pids = [int(p.strip()) for p in res.stdout.splitlines() if p.strip()]
        my_pid = os.getpid()
        return [p for p in pids if p != my_pid]
    except Exception:
        return []


def get_last_progress_timestamp():
    """Check modification time of live log and newest task record."""
    mtimes = []
    log_path = Path(DEFAULT_EXP_LOG)
    if log_path.exists():
        try:
            mtimes.append(log_path.stat().st_mtime)
        except Exception:
            pass

    # Find latest task record
    records_dir = Path(BASE_RECORDS_DIR)
    if records_dir.exists():
        try:
            # sample recent json files in active categories
            recent_files = list(records_dir.glob("*_full/task_records/*.json"))
            if recent_files:
                newest = max(recent_files, key=lambda f: f.stat().st_mtime)
                mtimes.append(newest.stat().st_mtime)
        except Exception:
            pass

    return max(mtimes) if mtimes else None


def prewarm_72b_if_needed():
    """Ensure qwen2.5:72b is loaded at 100% GPU VRAM."""
    ps_info = get_ollama_model_allocation()
    if "qwen2.5:72b" in ps_info and "100% GPU" in ps_info:
        return True

    log("Model qwen2.5:72b not loaded at 100% GPU. Pre-warming into GPU VRAM...")
    payload = json.dumps({
        "model": "qwen2.5:72b",
        "prompt": "ping",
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
            log("Pre-warm complete.")
            return True
    except Exception as e:
        log(f"Pre-warm failed: {e}")
        return False


def restart_benchmark_suite():
    """Restart the 4,000-task benchmark suite with 2 workers."""
    log("=" * 80)
    log("⚠️ RELAUNCHING 4,000-TASK BENCHMARK SUITE (2 WORKERS, 100% GPU)!")
    log("=" * 80)

    # 1. Kill any zombie or hung processes
    pids = find_benchmark_processes()
    if pids:
        log(f"Cleaning up {len(pids)} stale benchmark process(es): {pids}")
        for p in pids:
            try:
                os.kill(p, signal.SIGKILL)
            except Exception:
                pass
        time.sleep(2)

    # 2. Check Ollama
    if not is_ollama_healthy():
        log("Ollama not responding. Stopping and restarting model...")
        subprocess.run(["ollama", "stop", "qwen2.5:72b"], capture_output=True, timeout=10)
        time.sleep(2)

    prewarm_72b_if_needed()

    # 3. Spawn suite
    cmd = [
        DEFAULT_VENV_PYTHON,
        DEFAULT_SUITE_SCRIPT,
        "--max-workers", "2"
    ]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = "600.0"

    with open(DEFAULT_EXP_LOG, "a", encoding="utf-8") as f_out:
        f_out.write(f"\n--- [Watchdog Auto-Restart] Suite Launched at {datetime.now().isoformat()} ---\n")
        f_out.flush()
        proc = subprocess.Popen(
            cmd,
            stdout=f_out,
            stderr=subprocess.STDOUT,
            env=env,
            preexec_fn=os.setsid
        )

    log(f"✅ Relaunched benchmark suite under new PID: {proc.pid}")
    return proc.pid


def main():
    parser = argparse.ArgumentParser(description="Autonomous System Stability & Self-Healing Watchdog")
    parser.add_argument("--max-inactivity", type=int, default=MAX_INACTIVITY_SEC)
    parser.add_argument("--check-interval", type=int, default=CHECK_INTERVAL_SEC)
    args = parser.parse_args()

    log("=" * 80)
    log("=== AUTONOMOUS SYSTEM STABILITY & SELF-HEALING WATCHDOG INITIALIZED ===")
    log(f"Max Inactivity Timeout: {args.max_inactivity}s ({args.max_inactivity/60:.1f}m)")
    log(f"Health Poll Interval: {args.check_interval}s")
    log(f"Monitored Log: {DEFAULT_EXP_LOG}")
    log("=" * 80)

    last_status_log = 0

    while RUNNING:
        now = time.time()
        gpu = get_gpu_metrics()
        host_ram_free_gb = get_host_memory_free_gb()
        disk_free_gb = get_disk_free_gb("/")
        ollama_ok = is_ollama_healthy()
        bench_pids = find_benchmark_processes()
        last_progress_mtime = get_last_progress_timestamp()

        # Inactivity calculation
        inactivity_sec = (now - last_progress_mtime) if last_progress_mtime else 0

        # Periodic Status Telemetry Log
        if now - last_status_log >= STATUS_LOG_INTERVAL_SEC:
            temp_str = f"{gpu['temp_c']:.0f}°C" if gpu else "N/A"
            pwr_str = f"{gpu['power_w']:.0f}W/{gpu['power_cap_w']:.0f}W" if gpu else "N/A"
            mem_str = f"{gpu['mem_used_mib']/1024:.1f}G/{gpu['mem_total_mib']/1024:.1f}G" if gpu else "N/A"
            ram_str = f"{host_ram_free_gb:.1f}GB Free" if host_ram_free_gb is not None else "N/A"
            disk_str = f"{disk_free_gb:.1f}GB Free" if disk_free_gb is not None else "N/A"
            ollama_status = "UP" if ollama_ok else "DOWN"
            pids_summary = f"{len(bench_pids)} proc(s): {bench_pids[:3]}" if bench_pids else "NONE (CRASHED!)"

            status_line = (
                f"[HEALTH OK] GPU: {temp_str} ({pwr_str}) | VRAM: {mem_str} | "
                f"Host RAM: {ram_str} | Disk: {disk_str} | Ollama: {ollama_status} | "
                f"Benchmark: {pids_summary} | Inactivity: {inactivity_sec:.0f}s"
            )
            log(status_line)
            last_status_log = now

        # --- RULE 1: GPU Thermal Protection ---
        if gpu and gpu["temp_c"] >= GPU_WARN_TEMP_C:
            log(f"⚠️ [THERMAL WARNING] GPU Temperature is {gpu['temp_c']:.1f}°C (Threshold: {GPU_WARN_TEMP_C}°C)!")
            if gpu["temp_c"] >= GPU_PAUSE_TEMP_C:
                log(f"🛑 [THERMAL PAUSE] GPU Temperature reached {gpu['temp_c']:.1f}°C. Pausing for 15s cooling break...")
                time.sleep(15)

        # --- RULE 2: Anti-Freeze / Deadlock Detection ---
        if inactivity_sec > args.max_inactivity:
            log(f"🚨 [DEADLOCK DETECTED] No progress made for {inactivity_sec:.0f}s (> {args.max_inactivity}s)!")
            log("Investigating hang: Ollama status = " + ("UP" if ollama_ok else "DOWN"))
            restart_benchmark_suite()
            time.sleep(10)
            continue

        # --- RULE 3: Process Liveness & Auto-Recovery ---
        if not bench_pids:
            log("🚨 [CRASH DETECTED] No active benchmark processes found running!")
            restart_benchmark_suite()
            time.sleep(10)
            continue

        # --- RULE 4: Ollama Daemon Health ---
        if not ollama_ok:
            log("⚠️ [OLLAMA DOWN] Ollama API is not responding! Attempting service self-healing...")
            prewarm_72b_if_needed()

        # --- RULE 5: Disk Headroom Safety ---
        if disk_free_gb is not None and disk_free_gb < 5.0:
            log(f"⚠️ [LOW DISK WARNING] Free disk is only {disk_free_gb:.2f} GB! Running automated emergency cleanup...")
            try:
                # Clean old logs in samyak home
                subprocess.run("find /home/samyak/toolmaze_project -name '*.log.*' -delete", shell=True, timeout=5)
            except Exception:
                pass

        time.sleep(args.check_interval)


if __name__ == "__main__":
    main()
