#!/usr/bin/env python3
"""
Automated Transition Daemon: Hybrid (1 Worker) -> 100% GPU VRAM Residency (2 Workers)

Monitors the blocking training job (TimeMixer PID 4150142) on NVIDIA RTX PRO 6000 (96GB).
The instant TimeMixer exits (or free VRAM spikes >= 60 GB):
  1. Gracefully terminates the running 1-worker hybrid suite (preserving all completed task records).
  2. Unloads qwen2.5:72b from Ollama hybrid mode (`ollama stop qwen2.5:72b`).
  3. Pre-warms qwen2.5:72b with 8k context, locking 100% GPU VRAM residency (~65 GB).
  4. Confirms '100% GPU' via `ollama ps`.
  5. Launches the 4,000-task benchmark suite with `--max-workers 2`, resuming seamlessly.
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

DEFAULT_WATCH_PID = 4150142  # TimeMixer
DEFAULT_THRESHOLD_GB = 60.0
DEFAULT_POLL_INTERVAL = 1
DEFAULT_LOG_FILE = "/home/samyak/toolmaze_project/auto_transition.log"
DEFAULT_EXP_LOG = "/home/samyak/toolmaze_project/qwen72b_4000_live.log"
DEFAULT_VENV_PYTHON = "/home/samyak/toolmaze_project/envs/toolmaze/bin/python"
DEFAULT_SUITE_SCRIPT = "/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/scripts/run_qwen72b_4000_suite.py"

RUNNING = True


def handle_signal(sig, frame):
    global RUNNING
    log(f"Received signal {sig}. Exiting transition daemon.")
    RUNNING = False


signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)


def log(msg: str, log_file: str = DEFAULT_LOG_FILE):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    if log_file:
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def get_gpu_free_gb():
    """Query nvidia-smi for free VRAM in GB."""
    try:
        cmd = ["nvidia-smi", "--query-gpu=memory.free,memory.used,memory.total", "--format=csv,noheader,nounits"]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=5)
        parts = [float(p.strip()) for p in res.stdout.strip().split(",")]
        return parts[0] / 1024.0, parts[1] / 1024.0, parts[2] / 1024.0
    except Exception:
        return None, None, None


def kill_existing_evaluation(log_file: str):
    """Gracefully terminate active 1-worker evaluation processes and old watcher."""
    log("Terminating active 1-worker evaluation suite...", log_file)
    try:
        # Find all matching PIDs
        res = subprocess.run(
            ["pgrep", "-f", "run_qwen72b_4000_suite|run_eval_care.py|vram_watcher_72b.py"],
            capture_output=True, text=True, timeout=5
        )
        pids = [int(p.strip()) for p in res.stdout.splitlines() if p.strip()]
        my_pid = os.getpid()
        target_pids = [p for p in pids if p != my_pid]

        if target_pids:
            log(f"Found active evaluation PIDs to terminate: {target_pids}", log_file)
            for p in target_pids:
                try:
                    os.kill(p, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                except Exception as e:
                    log(f"SIGTERM error for PID {p}: {e}", log_file)

            # Wait up to 5 seconds for termination
            t_end = time.time() + 5
            while time.time() < t_end:
                alive = [p for p in target_pids if os.path.exists(f"/proc/{p}")]
                if not alive:
                    break
                time.sleep(0.5)

            # Force SIGKILL on any stubborn process
            for p in target_pids:
                if os.path.exists(f"/proc/{p}"):
                    try:
                        os.kill(p, signal.SIGKILL)
                        log(f"Sent SIGKILL to PID {p}", log_file)
                    except Exception:
                        pass
            log("Active 1-worker processes stopped.", log_file)
        else:
            log("No active 1-worker processes found running.", log_file)
    except Exception as e:
        log(f"Error during process cleanup: {e}", log_file)


def stop_ollama_model(log_file: str):
    """Unload qwen2.5:72b from Ollama."""
    log("Unloading qwen2.5:72b from Ollama hybrid mode...", log_file)
    try:
        res = subprocess.run(["ollama", "stop", "qwen2.5:72b"], capture_output=True, text=True, timeout=15)
        log(f"Ollama stop result: {res.stdout.strip()} {res.stderr.strip()}", log_file)
    except Exception as e:
        log(f"Error stopping Ollama model: {e}", log_file)
    time.sleep(2)


def prewarm_72b_full_gpu(log_file: str) -> bool:
    """Pre-warm qwen2.5:72b in Ollama with 8k context and verify 100% GPU."""
    log("Pre-warming qwen2.5:72b with 8k context (target: 100% GPU VRAM)...", log_file)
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
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            log(f"Pre-warm response received: eval_count={data.get('eval_count', 0)}", log_file)
    except Exception as e:
        log(f"Pre-warm warning/error: {e}", log_file)

    # Check ollama ps
    try:
        ps_out = subprocess.run(["ollama", "ps"], capture_output=True, text=True, timeout=10).stdout.strip()
        log(f"Current Ollama status:\n{ps_out}", log_file)
        if "100% GPU" in ps_out:
            log("🎉 CONFIRMED: qwen2.5:72b is running at 100% GPU VRAM residency!", log_file)
            return True
        else:
            log(f"Notice: Allocation processor is: {ps_out}", log_file)
            return "GPU" in ps_out
    except Exception as e:
        log(f"Error checking ollama ps: {e}", log_file)
        return False


def launch_2worker_suite(exp_log_file: str, log_file: str):
    """Launch the 4,000 tasks benchmark suite with 2 concurrent workers."""
    cmd = [
        DEFAULT_VENV_PYTHON,
        DEFAULT_SUITE_SCRIPT,
        "--max-workers", "2"
    ]
    log("=" * 80, log_file)
    log(f"🚀 LAUNCHING 4,000-TASK SUITE WITH 2 WORKERS (100% GPU RESIDENCY)!", log_file)
    log(f"Command: {' '.join(cmd)}", log_file)
    log(f"Live Log: {exp_log_file}", log_file)
    log("=" * 80, log_file)

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["TOOLMAZE_REQUEST_TIMEOUT"] = "600.0"

    with open(exp_log_file, "a", encoding="utf-8") as f_out:
        f_out.write(f"\n--- [Auto-Transition] 2-Worker Suite Launched at {datetime.now().isoformat()} (100% GPU) ---\n")
        f_out.flush()
        proc = subprocess.Popen(
            cmd,
            stdout=f_out,
            stderr=subprocess.STDOUT,
            env=env,
            preexec_fn=os.setsid
        )

    log(f"✅ Successfully spawned 2-worker suite PID: {proc.pid}", log_file)
    return proc.pid


def main():
    parser = argparse.ArgumentParser(description="Transition daemon to 100% GPU 2-worker benchmark")
    parser.add_argument("--watch-pid", type=int, default=DEFAULT_WATCH_PID,
                        help=f"PID of TimeMixer to monitor (default: {DEFAULT_WATCH_PID})")
    parser.add_argument("--vram-threshold-gb", type=float, default=DEFAULT_THRESHOLD_GB,
                        help=f"Free VRAM in GB to trigger transition (default: {DEFAULT_THRESHOLD_GB})")
    parser.add_argument("--poll-interval", type=int, default=DEFAULT_POLL_INTERVAL,
                        help=f"Poll interval in seconds (default: {DEFAULT_POLL_INTERVAL})")
    parser.add_argument("--log-file", type=str, default=DEFAULT_LOG_FILE)
    parser.add_argument("--exp-log", type=str, default=DEFAULT_EXP_LOG)
    args = parser.parse_args()

    log("=" * 80, args.log_file)
    log("=== TRANSITION DAEMON TO 100% GPU (2 WORKERS) STARTED ===", args.log_file)
    log(f"Monitoring TimeMixer PID: {args.watch_pid}", args.log_file)
    log(f"VRAM Trigger Threshold: {args.vram_threshold_gb:.1f} GB Free", args.log_file)
    log(f"Poll Interval: {args.poll_interval}s", args.log_file)
    log("=" * 80, args.log_file)

    last_log_time = 0

    while RUNNING:
        pid_alive = os.path.exists(f"/proc/{args.watch_pid}")
        free_gb, used_gb, total_gb = get_gpu_free_gb()

        # Log status periodically every 60 seconds
        now = time.time()
        if now - last_log_time >= 60:
            free_str = f"{free_gb:.2f} GB" if free_gb is not None else "N/A"
            used_str = f"{used_gb:.2f} GB" if used_gb is not None else "N/A"
            pid_status = "RUNNING" if pid_alive else "TERMINATED"
            log(f"Status check: TimeMixer PID {args.watch_pid} is {pid_status} | Free VRAM: {free_str} | Used VRAM: {used_str}", args.log_file)
            last_log_time = now

        # Trigger Condition: TimeMixer PID terminated OR free VRAM >= threshold
        if (not pid_alive) or (free_gb is not None and free_gb >= args.vram_threshold_gb):
            trigger_reason = f"TimeMixer PID {args.watch_pid} terminated" if not pid_alive else f"Free VRAM spiked to {free_gb:.2f} GB"
            log(f"\n🎉 [TRIGGER ACTIVATED] {trigger_reason}! Beginning transition to 100% GPU 2-worker mode...", args.log_file)

            # 1. Kill active 1-worker hybrid processes
            kill_existing_evaluation(args.log_file)

            # 2. Stop Ollama hybrid model
            stop_ollama_model(args.log_file)

            # 3. Wait briefly for memory cleanup and verify VRAM
            time.sleep(2)
            free_gb, used_gb, total_gb = get_gpu_free_gb()
            log(f"Post-cleanup VRAM: {free_gb:.2f} GB free / {total_gb:.2f} GB total", args.log_file)

            # 4. Prewarm 72B into 100% GPU
            prewarm_72b_full_gpu(args.log_file)

            # 5. Launch 2-worker suite
            new_pid = launch_2worker_suite(args.exp_log, args.log_file)
            log(f"🚀 Transition complete! New 2-worker benchmark running under PID {new_pid}.", args.log_file)
            log("Transition daemon exiting. Benchmark is now running at full speed.", args.log_file)
            break

        time.sleep(args.poll_interval)


if __name__ == "__main__":
    main()
