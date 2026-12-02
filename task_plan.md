# Task Plan — ToolMaze Enhancement Project: Full CARE Architecture



## Phase 1: Environment & Foundation (Completed)

- [x] SSH reachability to server (10.18.1.16) verified with GPU specs (TITAN RTX 24GB VRAM)

- [x] ToolMaze dataset cloned and mounted on `/mnt/data/toolmaze_project` (2,000 perturbed tasks, 400 DAG templates)

- [x] ToolMaze Python environment initialized with PyTorch + CUDA, vLLM, and requirements

- [x] GitHub repo synchronized: `Samyak-777/agentic-tool-failure-recovery`



## Phase 2: Foundational Layers (Completed)

- [x] **Layer 1: Deterministic Semantic Output Validation (SOV)** (`ToolMaze/semantic_validation/`) — 32/32 tests passed; verified live with Gemini

- [x] **Layer 2: Structured Failure Diagnosis** (`ToolMaze/diagnosis/`) — taxonomy, persistence classification, root cause analysis

- [x] **Layer 3: Failure-State Tracking & Tool Memory** (`ToolMaze/tool_memory/`) — ToolHealthRegistry, ToolMemory, BudgetTracker, RecoveryController

- [x] **Integration Test (Layers 1–3)** (`tools/test_all_three_layers.py`) — Clean, Transient, Persistent, and Budget exhaustion paths verified



## Phase 3: Remaining Layers Implementation (Completed)

- [x] **Layer 4: DAG-Aware Alternative Path Selection** (`ToolMaze/dag_rerouting/`)

  - Built `path_selector.py` to inspect task DAG, alternative tools via `alternatives_loader.py`, and prune blocked paths

- [x] **Layer 5: Dynamic Recovery Prompts with Evidence** (`ToolMaze/recovery_prompt/`)

  - Built `prompt_builder.py` providing structured failure diagnosis, blacklisted tools, and valid alternatives to agent

- [x] **Layer 6: Cost-Aware Control & Loop Detection** (`ToolMaze/tool_memory/loop_detector.py`)

  - Implemented cycle/ping-pong detection (preventing alternating tool call loops) and enforce budget caps

- [x] **Layer 7: Selective LLM Verification** (`ToolMaze/selective_verification/`)

  - Lightweight verification module for ambiguous/borderline outputs

- [x] **Unified CARE Agent** (`ToolMaze/evaluation/agents/care_agent.py`)

  - Implemented `CAREAgent` integrating Layers 1–7 into ToolMaze's `BaseAgent` and `ExecutionEngine`



## Phase 4: Verification on Test Cases (Completed)

- [x] Unit & integration tests for Layers 4–7 (`ToolMaze/tests/test_full_care_pipeline.py`) — 5/5 PASSED

- [x] Fixed temporal checker regex false positives on airport strings

- [x] Representative end-to-end task tests across C1 (P0, P1, P2, P3):

  - Verified P1 transient recovery: Baseline PRR = 0.00% vs CARE PRR = 100.00%

  - Verified P3 semantic recovery: Baseline PRR = 0.00% vs CARE PRR = 100.00%

- [x] Multi-key rotation and rate-limit handling with exponential backoff on 429 verified in `run_eval_care.py`



## Phase 5: Benchmark Evaluation on ToolMaze Dataset (In Progress)

- [x] Configured `run_eval_care.py` with multi-key pool, batching, and local fallback (Ollama `qwen3:8b` on TITAN RTX GPU)

- [x] Implemented evaluation caching/resumption logic in `run_eval_care.py` to prevent duplicate computations across runs

- [x] Launched full-scale benchmark execution suite (`run_full_benchmark_suite.sh`) in background on server:

  - [x] **Phase 1: Qwen 3 (8B) Full Benchmark (C1–C4, 4,000 Tasks)**: Completed 100%. Demonstrates 10.3×–17.4× gain in P1 transient resilience and 3.5×–18.4× gain in P3 semantic corruption defense.

  - [x] **Phase 3: Gemma 4 (31B-IT) Frontier API Benchmark**: Completed 100% across all C1–C4 topologies. CARE achieves 100.0% P1 recovery on C3/C4 (vs 0% baseline) and halves recovery costs.

  - [x] **Comprehensive FYP Professor Report Generated (`CARE_Final_Year_Project_Report.docx`)**: ~3,000 words, 9 tables, professional styling, covering from first principles through benchmark results, failure analysis, and fixes.

- [ ] Push full results, metrics reports, and documentation updates to GitHub

- [ ] Collate complete comparative LaTeX publication tables across all model families and topologies



## Phase 6: Reeti Branch Improvements Evaluation (Active)

- [x] Investigate Reeti's branch `experiment/recovery-tsr-improvements-reeti` on remote server (`10.18.1.16`)

- [x] Analyze 4 targeted failure modes: incomplete workflow execution, P3 corrupted outputs passing schema validation, recovery decisions not leading to alternative paths, premature aborts

- [x] Fix missing method `blacklist_tool` in `ToolMaze/tool_memory/registry.py` on server

- [x] Fix argument compatibility checking in `ToolMaze/evaluation/agents/care_agent.py` to prevent silent incompatible argument reuse

- [x] Verify all 22 regression and integration tests pass (14/14 in `test_full_care_pipeline.py`, 8/8 in `test_layers_2_and_3.py`)

- [x] Restore NVIDIA TITAN RTX driver module for kernel 7.0.0-38 and free 90GB root disk space

- [x] Add `--output-dir` CLI parameter to `run_eval_care.py` to isolate results in `evaluation/results_reeti`

- [x] Verify single-task baseline and CARE execution end-to-end

- [x] Launch 250 Baseline tasks on Category C2 (`run_reeti_eval_250.sh`)

- [x] Launch 250 CARE tasks on Category C2

- [x] Extract and present comparative TSR, PRR, RC metrics table (Original Qwen 3 (8B) vs Reeti's Improved CARE)











## Phase 7: Deterministic Semantic Output Validation (SOV) Expansion (Completed)

- [x] Analyzed ground truth injected corruptions across $\mathcal{C}_1$–$\mathcal{C}_4$ for $P_3$ and $P_4$.

- [x] Designed deterministic invariant checks: debug exception leaks, contradictory states, domain action conflicts, zero-quantity orders, empty essential IDs, text metric coherence, temporal inversions, and impossible negative bounds.

- [x] Verified zero false positives against all 400 clean $P_0$ task instances (0.0% FP rate).

- [x] Confirmed deterministic detection of 68.8% of $P_3$ and 70.0% of $P_4$ corruptions without consuming LLM inference tokens.



## Phase 8: Unified C1, C3, and C4 Empirical Benchmarks (Completed)

- [x] Restored task template DAG prerequisite enforcement for $\mathcal{C}_1$ in `run_eval_care.py` and `care_agent.py`.

- [x] Ran 10-task Canary benchmark (`canary_sov_v2_10`): $P_0$ = 100%, $P_1$ = 100%, $P_3$ PRR = 100%.

- [x] Ran 25-task Category $\mathcal{C}_3$ benchmark (`unified_c3_sov_25`):

  - Overall pass rate increased from 32.0% $\to$ **52.0%** (+20.0% absolute increase).

  - $P_0$ TSR: **100.0%** (5/5).

  - $P_1$ TSR: **80.0%** (4/5), PRR = **100.0%**.

  - $P_2$ TSR: **40.0%** (2/5), PRR = **66.67%**.

  - $P_3$ TSR: **20.0%** (1/5), PRR = **50.00%** (up from 0.0%).

  - $P_4$ TSR: **20.0%** (1/5), PRR = **25.00%** (up from 0.0%).

- [x] Ran 25-task Category $\mathcal{C}_4$ benchmark (`unified_c4_sov_25`):

  - Confirmed $P_1$ PRR = 100.0% and $P_3$ PRR = 66.67%.

  - Analyzed 8B LLM context truncation bottleneck on 10–15 tool mesh tasks.

- [x] Synchronized code and experiment records across local repo and college GPU server (`10.18.1.16`).



## Phase 9: Multi-Model Scaling (Qwen 2.5 14B & 32B on 200 Tasks across C3 and C4) (Completed)

- [x] Reconfigured college server Ollama service (`OLLAMA_NUM_PARALLEL=1`, `OLLAMA_FLASH_ATTENTION=1`) to achieve 100% GPU VRAM residency (0% CPU offload) on NVIDIA TITAN RTX 24GB:

  - `qwen2.5:32b` inference surged from 1.5 tok/s to **25.62 tok/s** (17× speedup).

  - `qwen2.5:14b` inference measured at **~45 tok/s**.

- [x] Built and deployed master 4-stage sequential orchestrator `ToolMaze/evaluation/scripts/run_50_c3_c4_both.py` (commit `8eee1389`).

- [x] Completed full execution of **200 benchmark tasks** (164.2 minutes wall-clock time) on college server GPU:

  - Stage 1: `qwen14b_care_c3_50` (50 tasks: P0–P4) — **72.0% TSR** (36/50), **67.5% PRR** (27/40)

  - Stage 2: `qwen14b_care_c4_50` (50 tasks: P0–P4) — **44.0% TSR** (22/50), **35.0% PRR** (14/40)

  - Stage 3: `qwen32b_care_c3_50` (50 tasks: P0–P4) — **66.0% TSR** (33/50), **62.5% PRR** (25/40)

  - Stage 4: `qwen32b_care_c4_50` (50 tasks: P0–P4) — **60.0% TSR** (30/50), **55.0% PRR** (22/40)

- [x] Extracted consolidated metrics (`master_50_c3_c4_comparison.json`) and synchronized all run records locally.

- [x] Collate final comparative publication tables (8B vs 14B vs 32B across $\mathcal{C}_3$ and $\mathcal{C}_4$).



## Phase 10: Compute Scaling & Migration to High-Performance Blackwell Server (10.18.3.134) (Completed)

- [x] SSH connectivity & authentication verified (`samyak@10.18.3.134`).

- [x] Hardware specifications audited: NVIDIA RTX PRO 6000 Blackwell Max-Q (96GB VRAM), AMD Threadripper 7970X (32 cores / 64 threads), 125GB RAM, 1.0TB NVMe free.

- [x] Inter-server LAN connectivity verified (0.32 ms ping, Port 22 open between 10.18.3.134 and 10.18.1.16).

- [x] Step 1: Establish SSH key authentication from `10.18.3.134` to `10.18.1.16` for automated rsync.

- [x] Step 2: Rsync full ToolMaze codebase, benchmark datasets (`perturbed_tasks`, `templates`), evaluation results, and secret keys.

- [x] Step 3: Set up Python virtual environment (`toolmaze`) with PyTorch + CUDA acceleration and all dependencies.

- [x] Step 4: Install and configure Ollama on `10.18.3.134`, configure systemd override for Blackwell, and migrate/pull models.

- [x] Step 5: Run end-to-end regression and verification test suite to confirm complete operational readiness (22/22 tests passed).

- [x] Step 6: Configured `toolmaze_env.sh` and `toolmaze` command shortcut in `~/.bashrc`.



## Phase 11: ToolMaze Benchmark Model Suite Expansion (Active)

- [x] Audited required models across ToolMaze paper (open-weights and API tiers).

- [x] Verified existing local models: `qwen2.5:32b` (19 GB), `qwen2.5:14b` (9.0 GB), `qwen3:8b` (5.2 GB), `llama3.1:8b` (4.9 GB).

- [x] Built and deployed autonomous background download manager `/home/samyak/toolmaze_project/download_models.sh` logging to `download_models.log`.

- [x] Download queue completely installed and verified in Ollama (10 models total):

  - `mixtral:8x22b` (79 GB, MoE 141B total / 39B active)

  - `qwen3.5:122b-a10b` (81 GB, MoE 122B total / 10B active)

  - `qwen2.5:72b` (47 GB, dense 72B)

  - `gemma4:31b` (20 GB, Google 31B dense)

  - `gemma4:26b-a4b` (18 GB, Google 26B MoE)

  - `qwen3.6:27b` (17 GB, dense coding)

  - `deepseek-r1:32b` (19 GB, reasoning)

  - `qwen2.5-coder:32b` (19 GB, coding/agent)

  - `qwen3.5:35b` (22 GB, MoE 35B total / 3B active)

  - `deepseek-r1:14b` (9.0 GB, reasoning)

- [x] Verified inference across installed models on Blackwell workstation.



## Phase 12: Frontier Dense Benchmark Scaling — Qwen 2.5 (72B) across C1–C4 (Active)

- [x] Patched ToolMaze dataset path symlink (`data` -> `/home/samyak/toolmaze_project/ToolMaze/data`).

- [x] Configured dynamic request timeout in `ToolMaze/evaluation/agents/openai_agent.py` (`TOOLMAZE_REQUEST_TIMEOUT=300.0s`).

- [x] Executed and verified single-task verification test (`C1_task_001`, P0): 6/6 tool execution turns completed with HTTP 200, 100% semantic validation pass, Judge result: **PASS (TSR = 100.00%)**.

- [x] Engineered and deployed master benchmark orchestrator `ToolMaze/evaluation/scripts/run_qwen72b_benchmark.py`.

- [x] Launched autonomous background evaluation runner across categories C1–C4 (`PID 1304388`, logging to `qwen72b_benchmark.log`).

- [x] Deployed Interleaved Orchestrator (`resume_interleaved_qwen72b.py`, `PID 154109`) for Option 1 execution:
  - Stage 1 CARE (`qwen72b_care_c1_25`) — **Completed (20.0% TSR)**.
  - Stage 1 Baseline (`qwen72b_baseline_c1_25`) — **Completed (4.0% TSR)** (CARE achieves **5.0x improvement**).
  - Stage 2 CARE (`qwen72b_care_c2_25`) — **Completed (80.0% TSR)**.
  - Stage 2 Baseline (`qwen72b_baseline_c2_25`) — **Completed (52.0% TSR)** (CARE achieves **+28.0% delta, 2.0x gain on P3/P4**).
  - Stage 3 CARE (`qwen72b_care_c3_25`) — **Completed (76.0% TSR: 100% on P0, P1, P2)**.
  - Stage 3 Baseline (`qwen72b_baseline_c3_25`) — **Active (PID 154110)** running with 100% GPU VRAM residency.
  - Stage 4 CARE & Baseline (`qwen72b_care_c4_25` & `qwen72b_baseline_c4_25`) — Queued.
  - Stage 5 Re-evaluation of Category C1 (CARE & Baseline with `create_document` schema patch) — Queued.
- [x] **GPU VRAM & Inference Speed Breakthrough**:
  - Re-profiled memory with `PARAMETER num_ctx 8192` via custom Ollama Modelfile.
  - Transferred `qwen2.5:72b` from hybrid CPU/GPU (19% GPU) to **100% GPU GDDR7 VRAM** (57 GB footprint, 0% CPU offload).
  - Inference turn latency dropped from **320+ seconds** down to **0.5s – 6s (52x+ speedup)**.
- [x] **Root Cause Resolution for Category C1**:
  - Patched upstream `create_document.py` to return required `timestamp` field matching `action.yaml` schema.
  - Increased per-request timeout to `600.0s`.
- [x] Compile full consolidated comparative telemetry in `master_qwen72b_full_comparison.json`:
  - 100 tasks evaluated side-by-side (25 per category across C1–C4).
  - Baseline TSR: **35.0% (35/100)** vs CARE TSR: **70.0% (70/100)** (2.0x gain / +35.0% absolute delta).
  - PRR across 80 fault tasks: Baseline = **22.5%** vs CARE = **65.0%** (2.89x gain).
  - Implicit Semantic Fault Recovery (P3+P4): Baseline = **10.0%** vs CARE = **52.5%** (5.25x gain).

## Phase 15: Autonomous VRAM Watcher & Continuous Scaling (Active)
- [x] Implemented standalone `run_full_interleaved_qwen72b.py` for reproducible multi-category benchmarking.
- [x] Built and deployed `vram_watcher_72b.py` (`PID 1211213`) on college server.
- [x] Configured automatic trigger at $\ge 57.0$ GB free VRAM with 30s polling and 2-check stability hysteresis.
- [x] Automated pre-warming of `qwen2.5:72b` (8k context, 100% GPU VRAM residency) on trigger.

## Phase 16: Full 4,000 Tasks Benchmark Scaling on Qwen 2.5 (72B) (Active)
- [x] Engineered `run_qwen72b_4000_suite.py` to evaluate the entire ToolMaze dataset:
  - 4 topological categories ($\mathcal{C}_1$–$\mathcal{C}_4$).
  - 500 tasks per category across $P_0$–$P_4$ for both CARE and Baseline ($500 \times 4 \times 2 = 4,000$ tasks).
  - Robust per-task checkpointing, automatic intermediate category snapshots, and consolidated final telemetry.
- [x] Re-configured and launched `vram_watcher_72b.py` (`PID 3804112`) with active process tracking for `PatchTST` (`PID 3748013`).
- [x] Watcher auto-triggered the full 4,000 tasks benchmark at 03:26 AM when PatchTST terminated.
- [x] Accommodated concurrent queue job (`TimeMixer` PID 4150142, 43.1 GB VRAM): 1-worker hybrid run made steady progress completing 32 unique tasks (160 evaluations).
- [x] Upgraded `run_qwen72b_4000_suite.py` with configurable `--max-workers` parameter (default: 2).
- [x] Engineered and deployed dedicated transition daemon `transition_to_dual_gpu.py` (`PID 491799`) on `aipctwo`:
  - Actively polls `PID 4150142` (`TimeMixer`) every 1s.
  - Automatically terminates hybrid 1-worker run, unloads hybrid Ollama weights, pre-warms `qwen2.5:72b` into 100% GPU VRAM residency (~65 GB), and resumes 4,000-task benchmark with `--max-workers 2` the instant TimeMixer completes.
- [x] Transition daemon automatically triggered at 13:54:46 IST upon TimeMixer completion:
  - Gracefully terminated 1-worker hybrid run without data loss.
  - Successfully unloaded hybrid Ollama instance and achieved **100% GPU VRAM residency** (55.7 GB in GDDR7, 0% CPU offload).
  - Launched `run_qwen72b_4000_suite.py --max-workers 2` (`PID 798322`).
- [x] **Category $\mathcal{C}_1$ CARE (Full 500 Tasks) COMPLETED**:
  - 500 / 500 evaluations finished in ~2.5 hours.
  - Passed: 234 / 300 solvable tasks (**78.0% solvable TSR**). P0 = 96%, P1 = 81%, P3 = 57%.
- [x] **Category $\mathcal{C}_1$ Baseline (Full 500 Tasks) COMPLETED**:
  - Baseline TSR: 25.8% (129/500) | PRR: 8.5% (34/400) | RC_calls: 2.35
  - CARE TSR: 44.4% (222/500) | PRR: 34.5% (138/400) | RC_calls: 2.37 (Solvable TSR: 74.0% vs 43.0%, +31.0% delta)
- [x] **Category $\mathcal{C}_2$ (Parallel Branches — 1,000 Tasks) COMPLETED**:
  - Baseline TSR: 52.2% (261/500) | PRR: 45.5% (182/400) | RC_calls: 1.24
  - CARE TSR: 87.8% (439/500) | PRR: 85.5% (342/400) | RC_calls: 1.76 (+35.6% TSR, +40.0% PRR)
- [x] **Category $\mathcal{C}_3$ (Multi-layer DAG — 1,000 Tasks) COMPLETED**:
  - Baseline TSR: 30.6% (153/500) | PRR: 19.0% (76/400) | RC_calls: 1.45
  - CARE TSR: 78.0% (390/500) | PRR: 73.8% (295/400) | RC_calls: 1.71 (2.55x TSR, 3.88x PRR)
- [x] **Category $\mathcal{C}_4$ (Complex Mesh — 1,000 Tasks) COMPLETED**:
  - Baseline TSR: 27.8% (139/500) | PRR: 18.8% (75/400) | RC_calls: 2.35
  - CARE TSR: 69.0% (345/500) | PRR: 63.0% (252/400) | RC_calls: 3.19 (2.48x TSR, 3.36x PRR)
- [x] **Consolidated Master Benchmark Telemetry Compiled (`master_qwen72b_4000_full_comparison.json`)**:
  - Evaluated ALL 4,000 tasks (2,000 CARE vs 2,000 Baseline) across $\mathcal{C}_1$–$\mathcal{C}_4$ and $P_0$–$P_4$.
  - Baseline Overall TSR: **34.10% (682/2000)** vs CARE Overall TSR: **69.80% (1396/2000)** (**+35.70% absolute delta / 2.05x gain**).
  - Baseline Overall PRR: **22.94% (367/1600)** vs CARE Overall PRR: **64.19% (1027/1600)** (**+41.25% absolute delta / 2.80x recovery gain**).
  - Implicit Semantic Failure ($P_4$): Baseline **11.8%** vs CARE **43.5%** (**3.70x gain**).
  - Recovery Overhead: CARE average additional recovery calls = **2.18** tool calls.

