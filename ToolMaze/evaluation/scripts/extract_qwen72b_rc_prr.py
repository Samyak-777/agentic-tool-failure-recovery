#!/usr/bin/env python3
"""
Extract TSR, PRR, and RC (RC_calls, RC_tokens) for Qwen 2.5 (72B) full 4,000-task suite
across C1..C4 (CARE vs Baseline) and save master_qwen72b_4000_rc_prr_report.json.
"""
import json
from pathlib import Path

BASE = Path("/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation")
REC_DIR = BASE / "experiment_records"
RES_DIR = BASE / "results"

report = {}
for cat in ["c1", "c2", "c3", "c4"]:
    for agent in ["care", "baseline"]:
        run_id = f"qwen72b_{agent}_{cat}_full"
        tdir = REC_DIR / run_id / "task_records"
        idir = RES_DIR / f"qwen2.5_72b-{agent}" / agent / cat / "inferences"
        files = sorted(tdir.glob("*.json")) if tdir.exists() else []
        if not files:
            continue

        total = len(files)
        passed = 0
        pert_total = 0
        pert_passed = 0
        rc_calls = []
        rc_tokens = []
        modes = {}

        for f in files:
            d = json.loads(f.read_text(encoding="utf-8"))
            m = d.get("mode", "P0")
            p = bool(d.get("passed", False))
            tid = d.get("task_id")

            ms = modes.setdefault(m, {"total": 0, "passed": 0, "rc_calls": [], "rc_tokens": []})
            ms["total"] += 1
            if p:
                passed += 1
                ms["passed"] += 1
            if m != "P0":
                pert_total += 1
                if p:
                    pert_passed += 1

            vpaths = d.get("task_definition", {}).get("valid_paths", [])
            opt_len = min((len(vp.get("tools") or vp.get("execution_trace") or vp.get("node_sequence") or []) for vp in vpaths if (vp.get("tools") or vp.get("execution_trace") or vp.get("node_sequence"))), default=0)

            inf_file = idir / f"{tid}_{m}_inference.json"
            n_calls = None
            tot_tok = None
            if inf_file.exists():
                inf = json.loads(inf_file.read_text(encoding="utf-8"))
                msgs = inf.get("messages", [])
                n_calls = sum(1 for msg in msgs if msg.get("role") == "assistant" and msg.get("type") == "tool_call")
                tot_tok = inf.get("tokens", {}).get("total_tokens")
            elif d.get("tool_calls"):
                n_calls = len(d["tool_calls"])

            if p and m != "P0" and n_calls is not None and opt_len > 0:
                extra = max(0, n_calls - opt_len)
                rc_calls.append(extra)
                ms["rc_calls"].append(extra)
                if tot_tok is not None:
                    rc_tokens.append(tot_tok)
                    ms["rc_tokens"].append(tot_tok)

        entry = {
            "run_id": run_id,
            "model": "qwen2.5:72b",
            "category": cat,
            "agent_type": agent,
            "total_tasks": total,
            "passed_tasks": passed,
            "tsr_pct": round(passed / total * 100, 2) if total else 0.0,
            "perturbed_tasks": pert_total,
            "recovered_tasks": pert_passed,
            "prr_pct": round(pert_passed / pert_total * 100, 2) if pert_total else 0.0,
            "rc_calls_mean": round(sum(rc_calls) / len(rc_calls), 2) if rc_calls else None,
            "rc_tokens_mean": round(sum(rc_tokens) / len(rc_tokens), 1) if rc_tokens else None,
            "modes": {
                m: {
                    "total": ms["total"],
                    "passed": ms["passed"],
                    "tsr_pct": round(ms["passed"] / ms["total"] * 100, 2) if ms["total"] else 0.0,
                    "rc_calls_mean": round(sum(ms["rc_calls"]) / len(ms["rc_calls"]), 2) if ms["rc_calls"] else None,
                    "rc_tokens_mean": round(sum(ms["rc_tokens"]) / len(ms["rc_tokens"]), 1) if ms["rc_tokens"] else None,
                }
                for m, ms in sorted(modes.items())
            }
        }
        report[run_id] = entry
        print(f"{run_id}: {total} tasks | TSR={entry['tsr_pct']}% | PRR={entry['prr_pct']}% | RC_calls={entry['rc_calls_mean']} | RC_tokens={entry['rc_tokens_mean']}")

out_file = REC_DIR / "master_qwen72b_4000_rc_prr_report.json"
out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
print("Saved:", out_file)
