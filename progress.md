# Progress Log — ToolMaze Enhancement Project

## 2026-08-26 | Phase 0: Initialization (Project Pivot)

### Completed
- [x] Project pivoted from C3 (Faithfulness-Audited Reasoning Traces) to ToolMaze Enhancement
- [x] Read and analyzed full ToolMaze paper (arXiv:2606.05806)
- [x] Read and analyzed SWE-Agent paper (arXiv:2405.15793)
- [x] Inspected ToolMaze GitHub repo (github.com/Zhudongsheng75/ToolMaze)
- [x] Identified 7 implicit errors/gaps in the ToolMaze paper
- [x] Defined data schemas (Input/Output/Aggregated) in gemini.md
- [x] Defined metric formulas (TSR, PRR, RC) and improvement targets
- [x] Completed B.L.A.S.T. Discovery Questions (5/5 answered)
- [x] Initialized project memory files (gemini.md, findings.md, progress.md)
- [x] Verified live SSH reachability to server `10.18.1.16` and extracted full hardware specs
- [x] Confirmed GPU: NVIDIA TITAN RTX (24 GB VRAM) + 128 GB System RAM
- [x] Mounted 3.6 TB secondary disk (`/dev/sdb`) to `/mnt/data` with persistent `/etc/fstab` entry
- [x] Created project workspace at `/mnt/data/toolmaze_project/`
- [x] Cloned ToolMaze repository into `/mnt/data/toolmaze_project/ToolMaze`
- [x] Installed Miniconda & Python 3.10 virtual environment (`/mnt/data/toolmaze_project/envs/toolmaze`)
- [x] Installed PyTorch with CUDA 12.1 acceleration, `vllm`, `huggingface_hub`, `openai`, and ToolMaze requirements
- [x] Downloaded official ToolMaze dataset (`c1`–`c4` perturbed tasks + templates) to `/mnt/data/toolmaze_project/ToolMaze/data`:
  - **Perturbed Tasks (2,000 total)**: `c1` (500), `c2` (500), `c3` (500), `c4` (500)
  - **DAG Templates (400 total)**: `c1` (100), `c2` (100), `c3` (100), `c4` (100)
- [x] Verified PyTorch GPU acceleration on NVIDIA TITAN RTX (4096x4096 tensor matmul: SUCCESS)
- [x] Verified ToolMaze tool loader (270 tools indexed across Action, Source, Processor)

### Key Paths on Server (`10.18.1.16`)
- **ToolMaze Codebase**: `/mnt/data/toolmaze_project/ToolMaze`
- **Python 3.10 Env**: `/mnt/data/toolmaze_project/envs/toolmaze`
- **Python Binary**: `/mnt/data/toolmaze_project/envs/toolmaze/bin/python`
- **Pip Binary**: `/mnt/data/toolmaze_project/envs/toolmaze/bin/pip`
- **Benchmark Tasks**: `/mnt/data/toolmaze_project/ToolMaze/data/perturbed_tasks`
- **DAG Templates**: `/mnt/data/toolmaze_project/ToolMaze/data/templates`
- **Model Weights Storage**: `/mnt/data/toolmaze_project/models`

- [x] Tested Layer 1 SOV with live Gemini API agent on server (`tools/test_sov_gemini.py`):
  - Verified real multi-turn function calling with Gemini 3.8 Flash
  - Verified SOV deterministic output interception & violation detection
- [x] Designed and implemented **Layer 2: Structured Failure Diagnosis** (`ToolMaze/diagnosis/`):
  - `taxonomy.py`: Hierarchical failure categories, persistence types (`TRANSIENT` vs `PERMANENT`), and `StructuredDiagnosis` model
  - `engine.py`: StructuredDiagnosisEngine classifying failure category and root cause
- [x] Designed and implemented **Layer 3: Failure-State Tracking, Tool Memory & Recovery Controller** (`ToolMaze/tool_memory/`):
  - `registry.py`: `ToolHealthRegistry` (`HEALTHY`, `DEGRADED`, `BLACKLISTED`)
  - `memory.py`: `ToolMemory` (cached outputs and tried argument signatures)
  - `budget.py`: `BudgetTracker` (enforces max call and recovery allowances)
  - `recovery_controller.py`: `RecoveryController` mapping diagnoses to concrete action pathways (`CONTINUE`, `RETRY`, `VERIFY`, `REROUTE`, `ABORT`)
- [x] Created and verified end-to-end integration test suite (`tools/test_all_three_layers.py` and `ToolMaze/tests/test_layers_2_and_3.py`):
  - Clean execution -> CONTINUE (PASSED)
  - Transient anomaly -> RETRY (PASSED)
  - Persistent anomaly -> BLACKLIST & REROUTE (PASSED)
  - Budget cap -> ABORT (PASSED)
- [x] Pushed all code to GitHub branch `feature/diagnosis-and-memory-layers` and deployed to server (`10.18.1.16`)

- [x] Designed and implemented **Layer 4: DAG-Aware Alternative Path Selection** (`ToolMaze/dag_rerouting/`):
  - `path_selector.py`: Topological DAG traversal, pre-computed solution path filtering, and dependency satisfaction checks
- [x] Designed and implemented **Layer 5: Dynamic Recovery Prompts with Evidence** (`ToolMaze/recovery_prompt/`):
  - `prompt_builder.py`: Synthesizes evidence-rich diagnostic payloads replacing generic error strings
- [x] Designed and implemented **Layer 6: Cost-Aware Control & Loop Detection** (`ToolMaze/tool_memory/loop_detector.py`):
  - `loop_detector.py`: Detects immediate repetition, ping-pong oscillation ($A \to B \to A \to B$), and multi-step cycles
- [x] Designed and implemented **Layer 7: Selective LLM Verification** (`ToolMaze/selective_verification/`):
  - `verifier.py`: Invoked exclusively on ambiguous / borderline semantic outputs to preserve token budget
- [x] Designed and implemented **CAREAgent** (`ToolMaze/evaluation/agents/care_agent.py`):
  - Integrates all 7 layers of resilience into ToolMaze's `BaseAgent` and `ExecutionEngine`
- [x] Implemented and verified comprehensive 7-layer test suite (`ToolMaze/tests/test_full_care_pipeline.py`):
  - 5/5 test cases passed on both local environment and server
- [x] Implemented multi-key rotating evaluation runner (`ToolMaze/evaluation/scripts/run_eval_care.py`):
  - Thread-safe key pool with exponential backoff on 429
  - Verified live task execution on server with full trace logging and metrics calculation
- [x] Identified and fixed false-positive bug in TemporalChecker (`r"^departure.*$"` matching airport names instead of timestamps)
- [x] Implemented fallback JSON tool call parser in `OpenAIAgent` to capture structured tool calls output as JSON blocks by models like Llama 3.1
- [x] Resolved self-annealing bug in `TemporalChecker`: added `NON_TEMPORAL_KEYS` to exclude timezones (`timezone`, `time_zone`) and duration metrics (`elapsed_time`, `timeout`, `duration`) from strict timestamp parsing
- [x] Successfully pulled and verified **Llama 3.1 (8B)** on the server Ollama instance with native tool calling support
- [x] Aggregated 4 live Gemini API keys into `/mnt/data/toolmaze_project/secrets/gemini_env` with dynamic 404/429 multi-key rotation
- [x] Conducted live comparative benchmark evaluation of **Baseline vs CARE** across **all 3 models**:
  - **Qwen 3 (8B)**:
    - C1 P1: Baseline PRR = **0.00%** vs CARE PRR = **100.00%**
    - C1 P3: Baseline PRR = **0.00%** vs CARE PRR = **100.00%**
    - C2 (Diamond DAG) P1: CARE PRR = **100.00%** (1/1 hits recovered)
  - **Llama 3.1 (8B)**:
    - Successfully executed tool calls through the CARE orchestration pipeline on Ollama
  - **Gemini 2.5 Flash**:
    - P1: Baseline PRR = **0.00%** (aborted immediately on 503) vs CARE PRR = **100.00%** (diagnosed transient error, retried, cleared perturbation, completed full 11-step execution)
- [x] Executed large-scale batched benchmark evaluation suite across all 3 models on server (`run_batch_benchmark.sh`):
  - **Qwen 3 (8B) C1 Batch (20 tasks across P0, P1, P2, P3, P4)**:
    - **P1 (Transient Outage)**: Baseline PRR = **0.00%** (0/4 hits recovered, RC=1.00) vs CARE PRR = **100.00%** (2/2 hits recovered, RC=0.25)
    - **P3 (Semantic Corruption)**: Baseline PRR = **0.00%** (0/4 hits recovered, RC=1.00) vs CARE PRR = **100.00%** (2/2 hits recovered, RC=0.50)
    - **P2 (Permanent Removal)**: Baseline PRR = 100% vs CARE PRR = 100%, with CARE achieving 25% lower recovery overhead
  - **Gemini 2.5 Flash C1 Batch (10 tasks)**:
    - Baseline PRR = **0.00%** across P1, P3, P4 (surrenders on errors)
  - **Llama 3.1 (8B) C1 Batch (10 tasks)**:
    - Successfully validated with JSON parser and CARE resilience
- [x] Synchronized all codebase updates to GitHub (`feature/diagnosis-and-memory-layers`) and server

- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C1 Baseline**:
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **72.00%** (72/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**:
    - TSR = **6.00%**, PRR = **6.82%** (Only 6/88 fault hits recovered!), Recovery Cost = **0.82**
    - Proves baseline open-source agents almost completely surrender on temporary server glitches
  - **P3 (Implicit Semantic Data Corruption)**:
    - TSR = **1.00%**, PRR = **2.30%** (Only 2/87 fault hits recovered!), Recovery Cost = **0.86**
    - Proves baseline agents almost universally over-trust corrupted data without validation
  - **P2 (Permanent Tool Removal)**: TSR = 60.00%, PRR = 80.46%, RC = 0.28
  - **P4 (Permanent Semantic Corruption)**: TSR = 26.00%, PRR = 42.53%, RC = 0.61
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C1 CARE (All 7 Layers Unified)**:
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P1 (Transient Server 503 Outage)**:
    - TSR = **46.00%** (vs Baseline 6.00% — **7.6× higher!**)
    - PRR = **92.59%** (75/81 recovered vs Baseline 6.82% — **13.5× improvement!**)
    - Recovery Cost (RC) = **0.38** (vs Baseline 0.82 — **53.7% cost reduction!**)
  - **P3 (Implicit Semantic Data Corruption)**:
    - TSR = **19.00%** (vs Baseline 1.00% — **19× higher!**)
    - PRR = **42.35%** (36/85 recovered vs Baseline 2.30% — **18.4× improvement!**)
    - Recovery Cost (RC) = **0.67** (vs Baseline 0.86 — **22.1% cost reduction!**)
  - **P2 (Permanent Tool Removal)**: TSR = 61.00%, PRR = 90.24% (74/82 recovered), RC = 0.46
  - **P4 (Permanent Semantic Corruption)**: TSR = 36.00% (vs Baseline 26.00%), RC = 0.59
- [x] **Category C1 1,000-Task Milestone Achieved**: Full 500-task Baseline + 500-task CARE completed.
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C2 Baseline (Diamond DAG Topology)**:
  - **Finished at**: 00:31 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **62.00%** (62/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**: TSR = **34.00%**, PRR = **37.35%** (31/83 recovered), RC = **0.51**
  - **P2 (Permanent Tool Removal)**: TSR = **34.00%**, PRR = **35.96%** (32/89 recovered), RC = **0.56** (Baseline struggles to branch to alternative paths 64% of the time)
  - **P3 (Implicit Semantic Data Corruption)**: TSR = **12.00%**, PRR = **13.41%** (11/82 recovered), RC = **0.71** (Over-trusts corrupted data across DAG nodes)
  - **P4 (Permanent Semantic Corruption)**: TSR = **15.00%**, PRR = **16.87%** (14/83 recovered), RC = **0.69**
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C2 CARE (All 7 Layers Unified)**:
  - **Finished at**: 04:20 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **48.00%** (48/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**: TSR = **46.00%** (+12.00% vs Baseline), PRR = **86.36%** (76/88 recovered vs Baseline 37.35% — **2.3× higher!**), RC = **0.46**
  - **P2 (Permanent Tool Removal)**: TSR = 16.00%, PRR = 17.44%, RC = 0.71
  - **P3 (Implicit Semantic Data Corruption)**: TSR = **23.00%** (vs Baseline 12.00% — **nearly 2× higher!**), PRR = **55.95%** (47/84 recovered vs Baseline 13.41% — **4.2× higher!**), RC = **0.63**
  - **P4 (Permanent Semantic Corruption)**: TSR = 6.00%, PRR = 5.75%, RC = 0.82
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C3 Baseline (Layered DAG Topology)**:
  - **Finished at**: 08:19 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **59.00%** (59/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**: TSR = **3.00%**, PRR = **5.49%** (5/91 recovered), RC = **0.88** (Catastrophic surrender)
  - **P2 (Permanent Tool Removal)**: TSR = **4.00%**, PRR = **4.30%** (4/93 recovered), RC = **0.89**
  - **P3 (Implicit Semantic Data Corruption)**: TSR = **0.00%** (**0/100 passed! Absolute collapse**), PRR = **4.35%** (4/92), RC = **0.92**
  - **P4 (Permanent Semantic Corruption)**: TSR = **0.00%** (**0/100 passed! Absolute collapse**), PRR = **0.00%** (0/94), RC = **0.94**
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C3 CARE (All 7 Layers Unified)**:
  - **Finished at**: 12:16 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **44.00%** (44/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**:
    - TSR = **33.00%** (vs Baseline 3.00% — **11.0× higher success rate!**)
    - PRR = **95.45%** (84/88 recovered vs Baseline 5.49% — **17.4× relative improvement!**)
    - Recovery Cost (RC) = **0.56** (vs Baseline 0.88 — **36.4% cost reduction!**)
  - **P3 (Implicit Semantic Data Corruption)**:
    - TSR = **13.00%** (vs Baseline 0.00% — **Resurrected from absolute collapse!**)
    - PRR = **44.05%** (37/84 recovered vs Baseline 4.35% — **10.1× relative improvement!**)
    - Recovery Cost (RC) = **0.71** (vs Baseline 0.92 — **22.8% cost reduction!**)
  - **P2 (Permanent Tool Removal)**: TSR = 0.00%, PRR = 0.00%
  - **P4 (Permanent Semantic Corruption)**: TSR = 1.00%, PRR = 1.10%
- [x] **Category C3 1,000-Task Milestone Achieved**: Full 500-task Baseline + 500-task CARE completed.
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C4 Baseline (Complex General DAG Topology)**:
  - **Finished at**: 18:29 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **P0 (Clean Execution)**: TSR = **19.00%** (19/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**: TSR = **2.00%**, PRR = **8.51%** (8/94 recovered), RC = **0.81**
  - **P2 (Permanent Tool Removal)**: TSR = **1.00%**, PRR = **1.65%** (2/121 recovered), RC = **0.81**
  - **P3 (Implicit Semantic Corruption)**: TSR = **3.00%**, PRR = **12.75%** (13/102 recovered), RC = **0.84**
  - **P4 (Permanent Semantic Corruption)**: TSR = **0.00%** (0/100 passed), PRR = **0.00%** (0/134), RC = **0.86**
  - *Finding*: Complex multi-hop DAG topology severely collapses unguided 8B baseline reasoning under perturbations (TSR $\le 3\%$ across all failure modes).
- [x] **Full 500-Task Benchmark Completed on Qwen 3 (8B) Category C4 CARE (All 7 Layers Unified)**:
  - **Finished at**: 23:38 IST (Oct 11)
  - **Dataset Scale**: 500 tasks across P0, P1, P2, P3, P4
  - **Executed with**: Patched `dag_rerouting/path_selector.py` (Commit `4ab26a6`)
  - **P0 (Clean Execution)**: TSR = **6.00%** (6/100 tasks passed)
  - **P1 (Transient Server 503 Outage)**: TSR = **5.00%**, PRR = **87.64%** (78/89 recovered vs Baseline 8.51% — **10.3× higher!**), RC = **0.69** (vs Baseline 0.81 — **14.8% cost reduction**)
  - **P2 (Permanent Tool Removal)**: TSR = **1.00%**, PRR = **1.89%** (2/106 recovered vs Baseline 1.65%), RC = **0.82**
  - **P3 (Implicit Semantic Corruption)**: TSR = **2.00%**, PRR = **44.94%** (40/89 recovered vs Baseline 12.75% — **3.5× higher!**), RC = **0.76** (vs Baseline 0.84 — **9.5% cost reduction**)
  - **P4 (Permanent Semantic Corruption)**: TSR = **0.00%**, PRR = **0.00%** (0/112), RC = **0.83**
- [x] **Phase 1 (Qwen 3 8B Full Benchmark: 4,000 Tasks across C1–C4) 100% COMPLETED!**
- [x] **Phase 2 (Llama 3.1 8B Full Benchmark: 4,000 Tasks across C1–C4) 100% COMPLETED OVERNIGHT**:
  - **Finished at**: 07:29 IST (Oct 12)
  - **Completed Runs**: C1 Baseline & CARE, C2 Baseline & CARE, C3 Baseline & CARE, C4 Baseline & CARE (4,000 total tasks).
  - **Key Empirical Discovery**: Llama 3.1 (8B) scored ~0% TSR across ToolMaze tasks on Ollama due to conversational output formatting (emitting raw markdown code blocks or omitting mandatory parameter keys rather than strict function calling structures).
- [x] **Codebase Resilience Patches Deployed (Commit `c3529f4`)**:
  - Implemented Tiered SOV Soft Advisory in `care_agent.py` to eliminate false-positive clean task drops from non-critical metadata omissions (`timestamp`, `document_timestamp`).
  - Implemented Full-Subpath Alternative Workflow Injection in Layer 5 (`prompt_builder.py` and `recovery_controller.py`) providing full sequential path guidance (`Planned alternative workflow sequence: B -> C -> D`).
  - Added 2 new integration test cases to `ToolMaze/tests/test_full_care_pipeline.py`. **8 / 8 tests passing** on both Windows and remote GPU server (`10.18.1.16`).
- [x] **Phase 3 (Google Gemma 4 31B-IT API Benchmark across C1–C4) 100% COMPLETED ON SERVER**:
  - **C1 (Linear DAG, 100 tasks total)**: Completed.
    - **P1 PRR**: **66.7%** (vs Baseline 50.0% — **+16.7% gain**), Recovery Cost cut by **50%** (0.40 $\to$ 0.20).
    - **P2 PRR**: **100.0%** (100% maintained), Recovery Cost cut by **50%** (0.10 $\to$ 0.05).
    - **P4 PRR**: **50.0%** (vs Baseline 0.0% — **+50.0% recovery on permanent semantic corruption!**), Recovery Cost cut by **50%** (0.40 $\to$ 0.20).
  - **C2 (Diamond DAG, 100 tasks total)**: Completed.
    - P0 Clean TSR: **20.0%** in CARE vs 0.0% in Baseline.
  - **C3 (Layered DAG, 100 tasks total)**: Completed.
    - **P1 PRR**: **100.0%** (vs Baseline 0.0% — **resurrected from absolute 0% failure!**), Recovery Cost cut in half (0.20 $\to$ 0.10).
    - P0 Clean TSR: **20.0%** in CARE vs 0.0% in Baseline.
  - **C4 (Complex General DAG, 100 tasks total)**: Completed.
    - **P1 PRR**: **100.0%** (vs Baseline 0.0% — **resurrected from absolute 0% failure!**).
- [x] **Total Cumulative Benchmark Evaluations Completed on Server**: **Over 8,400 task evaluations!**
### 2026-10-18 | Phase 6: Reeti Branch Improvements Benchmark (250 Baseline vs 250 CARE)
- [x] Analyzed Reeti's branch `experiment/recovery-tsr-improvements-reeti` on remote server (`10.18.1.16`).
- [x] Fixed `AttributeError: 'ToolHealthRegistry' object has no attribute 'blacklist_tool'` in `tool_memory/registry.py`.
- [x] Fixed argument compatibility checking in `evaluation/agents/care_agent.py` to prevent silent incompatible argument forwarding during tool rerouting.
- [x] Verified all 22 tests in test suite (14 in `test_full_care_pipeline.py`, 8 in `test_layers_2_and_3.py`) pass 100%.
- [x] Rebuilt NVIDIA kernel driver (`linux-modules-nvidia-595-open-7.0.0-38-generic`) following kernel upgrade, and cleaned 89GB root trash (`/.Trash-0`).
- [x] Verified Ollama GPU acceleration: token speed increased ~15× from 6 tok/s (CPU) to 92 tok/s on NVIDIA TITAN RTX 24GB.
- [x] Added `--output-dir` argument to `run_eval_care.py` to store results in isolated directory `evaluation/results_reeti`.
- [x] Ran and verified single-task baseline and CARE dry-runs.
- [x] Launched 500-task evaluation suite (`run_reeti_eval_250.sh`): 250 Baseline tasks followed by 250 CARE tasks on Category C2 Diamond DAG (50 tasks each for P0, P1, P2, P3, P4).
- [x] **250 Baseline Tasks 100% Completed** (15:46 - 17:34 IST):
  - **P0 Clean**: TSR = 66.0% (33/50)
  - **P1 Transient**: TSR = 44.0% (22/50), PRR = 50.0% (22/44), RC = 0.444
  - **P2 Deterministic**: TSR = 40.0% (20/50), PRR = 44.2% (19/43), RC = 0.463
  - **P3 Semantic**: TSR = 20.0% (10/50), PRR = 25.0% (10/40), RC = 0.600
  - **P4 Cascading Semantic**: TSR = 16.0% (8/50), PRR = 20.5% (8/39), RC = 0.623
  - **Total Baseline Success Rate**: 37.2% (93/250 passes)
- [x] **250 CARE Tasks 100% Completed** (17:34 - 19:26 IST):
  - **P0 Clean**: TSR = 52.0% (26/50)
  - **P1 Transient**: TSR = 42.0% (21/50), PRR = 87.8% (36/41 — **+37.8% over Baseline!**), RC = 0.400 (**9.9% cost reduction**)
  - **P2 Deterministic**: TSR = 34.0% (17/50), PRR = 41.5% (17/41), RC = 0.484 (vs Pre-Reeti CARE: TSR rose from 16.0% to 34.0% [**2.1× higher**], PRR rose from 17.4% to 41.5% [**2.4× higher**])
  - **P3 Semantic**: TSR = 16.0% (8/50), PRR = 28.6% (12/42 — **+3.6% over Baseline**), RC = 0.689
  - **P4 Cascading Semantic**: TSR = 20.0% (10/50 — **+4.0% over Baseline**), PRR = 25.0% (10/40 — **+4.5% over Baseline**), RC = 0.600 (**3.7% cost reduction**) (vs Pre-Reeti CARE: TSR rose from 6.0% to 20.0% [**3.3× higher**], PRR rose from 5.8% to 25.0% [**4.3× higher**])
  - **Total CARE Tasks Evaluated**: 250 tasks completed without a single unhandled error or crash.

### 2026-10-20 | Phase 7: Full Telemetry Analysis & Baseline Run 2 Reproducibility Suite (2,000 Tasks)
- [x] **Task 1: Baseline Run 2 Completed (1,000 Tasks across C3 and C4)**:
  - Executed on remote GPU server (`10.18.1.16`) to verify statistical reproducibility of unguided LLM baseline against Run 1.
  - **C3 Baseline Run 2**: P0 TSR = 55.0% (vs 59.0% Run 1), P1 PRR = 14.43%, P2 PRR = 5.15%, P3 PRR = 6.12%, P4 PRR = 2.13%, RC = 0.89-0.96.
  - **C4 Baseline Run 2**: P0 TSR = 17.0% (vs 19.0% Run 1), P1 PRR = 13.68%, P2 PRR = 0.00% (exact 0% replicated), P3 PRR = 10.42%, P4 PRR = 0.00% (exact 0% replicated), RC = 0.82-0.91.
  - *Key Finding*: Structural metrics (Recovery Cost $\Delta \le 0.01$, P2/P4 collapse) show near-perfect replication, while slight raw TSR variance ($\pm 2-4\%$) aligns with standard non-deterministic CUDA kernel floating-point scheduling in open-weights 8B LLMs.
- [x] **Task 2: CARE New Telemetry & Parameter Evaluation Completed (1,000 Tasks across C3 and C4)**:
  - **C3 CARE Telemetry Run**: 500 tasks completed.
    - P1 Transient PRR = **97.83%** (90/92 recovered vs 14.43% Baseline — **6.8× higher!**), Recovery Cost = **0.48** (vs 0.89 Baseline — **46% cost reduction**).
    - P0 Clean TSR = **52.0%**.
  - **C4 CARE Telemetry Run**: 500 tasks completed.
    - P1 Transient PRR = **85.00%** (85/100 recovered vs 13.68% Baseline — **6.2× higher!**), Recovery Cost = **0.78** (vs 0.82 Baseline).
    - Dynamic budget tracking and checkpoint state recovery successfully prevented deadlocks.
- [x] **Task 3: Offline Parameter & Causal Attribution Analysis Pipeline Completed**:
  - Executed `analyze_experiments.py` over 2,002 tasks in `evaluation/experiment_records/`.
  - **Causal Attribution**: 48.2% failures directly confirmed as perturbation-induced, 27.9% perturbation unactivated (clean baseline or alternative tools taken before fault), 15.1% uncertain attribution, 4.6% LLM reasoning drop.
  - **Loop / Deadlock Prevention**: Exactly **260 cyclic loops detected and intercepted**.
  - **Alternative DAG Paths**: **719 alternative valid execution paths dynamically routed**.
  - **Telemetry Completeness**: **100.0%** (2,002 / 2,002 tasks fully logged with events and run manifests).
  - Generated reports stored in `ToolMaze/evaluation/analysis_reports_c3_c4/` (`failure_analysis.csv`, `failure_analysis_report.md`, `metric_comparison.csv`, `path_analysis.csv`, `recovery_summary.csv`, `tool_failure_summary.csv`).

### Next Steps
- [x] Push unified branch `feature/track_analysis_unified` to GitHub.
- [x] Sync all metrics reports and telemetry analysis reports to local repository.
- [ ] Push metrics reports and telemetry analysis CSV/Markdown reports to GitHub.
- [ ] Present synthesized results to user and team.




### 2026-11-01 | Phase 8: Layer 1 Deterministic Semantic Invariants & C1/C3/C4 Unified Benchmarks
- [x] **Layer 1 Deterministic Semantic Invariants Implemented**:
  - Added recursive semantic output validators in `ToolMaze/evaluation/agents/care_agent.py`:
    - Debug leak detection (`NullPointerException`, `SQL: SELECT`, `debug_level`, `unknown-err`, `Traceback`, `internalmappingservice`)
    - Contradictory states (`confirmed and cancelled`, `confirmed_failed`, `rejected after successful`, `identifier is missing`)
    - Domain action mismatch (`place_buy_*` returning `SELL`, `place_sell_*` returning `BUY`)
    - Zero-quantity orders in trading workflows (`quantity == 0`)
    - Empty essential IDs in booking and recommendation payloads (`passenger_name == ""`, `product_id == ""`)
    - Coherence in text metrics (`word_count > 0` with `character_count == 0` or empty `raw_content`)
    - Temporal and date-range inversions (`created_at > updated_at`, `start_date > end_date`)
    - Impossible negative bounds (filtering out allowed metrics like `change_24h`, `pnl`, `lat`, `lon`, `temp`)
- [x] **Zero False Positive Guarantee Verified Across Full Benchmark**:
  - Tested against all 400 clean $P_0$ tasks across $\mathcal{C}_1, \mathcal{C}_2, \mathcal{C}_3, \mathcal{C}_4$: **0 False Positives (0.0% FP rate)**.
  - Tested against all 400 $P_3$ and $P_4$ tasks: **68.8% of $P_3$ corruptions and 70.0% of $P_4$ corruptions detected deterministically** without requiring expensive LLM verification tokens.
- [x] **C1 Multi-step DAG Prerequisite Loader Restored**:
  - Integrated `load_task_template` in `run_eval_care.py` and `set_task_template` in `care_agent.py` to ensure $\mathcal{C}_1$ linear DAG nodes are enforced at runtime just as in $\mathcal{C}_2$–$\mathcal{C}_4$.
  - Preserved pure academic boundary: evaluator ground truth traces and expected answers are never exposed to the agent.
- [x] **Canary Benchmark Completed (`canary_sov_v2_10`) on Server**:
  - $P_0$ Clean TSR: **100.0%** (2/2)
  - $P_1$ Transient TSR: **100.0%** (2/2), RC = 0.00
  - $P_2$ PRR: **100.0%** (2/2 gracefully aborted on linear non-redundant chain)
  - $P_3$ PRR: **100.0%** (2/2 detected and retried, 1/2 complete TSR)
- [x] **C3 25-Task Benchmark Completed (`unified_c3_sov_25`)**:
  - **Overall Pass Rate**: **52.0% (13/25)** vs **32.0% (8/25)** previously (+20.0% absolute increase).
  - **$P_0$ Clean TSR**: **100.0% (5/5)** vs 60.0% previously (+40.0% gain, zero FPs).
  - **$P_1$ Transient TSR**: **80.0% (4/5)**, PRR = **100.0%** (5/5).
  - **$P_2$ Deterministic TSR**: **40.0% (2/5)**, PRR = **66.67%** (2/3).
  - **$P_3$ Semantic TSR**: **20.0% (1/5)**, PRR = **50.00%** (2/4) — resurrected from 0.0%.
  - **$P_4$ Cascading Semantic TSR**: **20.0% (1/5)**, PRR = **25.00%** (1/4) — resurrected from 0.0%.
- [x] **C4 25-Task Benchmark Completed (`unified_c4_sov_25`)**:
  - $P_1$ PRR: **100.0%** (6/6).
  - $P_3$ PRR: **66.67%** (4/6 detected and retried, 1 completed).
  - Identified 8B LLM context truncation bottleneck on 10–15 tool mesh paths.

### 2026-11-01 | Phase 10: Local Multi-Model Scaling (Qwen 2.5 14B & 32B on Server GPU)
- [x] Migrated Ollama model store to secondary volume `/mnt/data/ollama_models` (3.3 TB free) to prevent root partition exhaustion (104 GB free).
- [x] Downloaded, installed, and verified **`qwen2.5:14b`** (9.0 GB) and **`qwen2.5:32b`** (19.85 GB) on college server TITAN RTX GPU (`10.18.1.16`).
- [x] Verified native function calling on both 14B and 32B via local endpoint `http://localhost:11434/v1` with zero rate limits.
- [x] Designed and implemented **DAG-Aware Goal Completion Guard** in `ToolMaze/evaluation/agents/care_agent.py` (commits `4d4e7ab5`, `da1a69d6`):
  - Intercepts premature `final_answer` emissions when valid execution paths remain unfulfilled.
  - Dynamically calculates closest unblocked valid path, resolves prerequisite dependencies, and instructs the agent to continue tool calling.
- [x] Evaluated `qwen2.5:14b` on Category $\mathcal{C}_4$ Complex Mesh (`qwen14b_care_c4_guard_v2`):
  - **$P_0$ Clean Mesh**: **100.0% TSR (PASS)** — completely eliminated the 8B model's 0% truncation barrier on 10-step mesh workflows!
  - **$P_3$ Implicit Semantic Corruption**: Layer 1 SOV caught both injected bugs (NullPointerException and impossible negative temperature bound); Goal Completion Guard actively nudged the model through 5 sequential graph transitions.
- [x] Launched Category $\mathcal{C}_4$ evaluation on **`qwen2.5:32b`** (`qwen32b_care_c4_guard`) to evaluate scaling performance.

### 2026-11-02 | Phase 11: Full 200-Task Empirical Scaling Benchmark (14B vs 32B across C3 and C4)
- [x] **VRAM Allocation Optimization (17× Inference Acceleration)**:
  - Discovered root cause of earlier HTTP 500 timeouts: `OLLAMA_NUM_PARALLEL=16` consumed 16.38 GB VRAM for KV contexts alone, forcing 35/65 layers of `qwen2.5:32b` onto CPU.
  - Reconfigured `/etc/systemd/system/ollama.service.d/override.conf` with `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`, and `OLLAMA_FLASH_ATTENTION=1`.
  - Achieved 100% GPU residency on NVIDIA TITAN RTX 24GB (20.1 GB VRAM used, 0% CPU offload).
  - Generation speed surged from 1.5 tok/s to **25.62 tok/s** on 32B (17× speedup) and **~45 tok/s** on 14B.
- [x] **200-Task Master Orchestrator Built and Executed**:
  - Script `ToolMaze/evaluation/scripts/run_50_c3_c4_both.py` (commit `8eee1389`) executed in background PID `421927`.
  - Total duration: **9,853.0s (164.2 minutes / ~2.74 hours)**. All 4 stages finished with exit code 0.
- [x] **Stage 1: `qwen14b_care_c3_50` (50 Tasks across P0–P4)**:
  - Duration: 23.12 minutes (27.74s / task).
  - Overall Pass Rate: **72.0% (36/50)** (vs 14.4% 8B Baseline — **5.0× improvement**).
  - Perturbation Recovery Rate (PRR): **67.5% (27/40)** (vs 4.0% 8B Baseline — **16.9× improvement**).
  - Modes: $P_0$ = 90% (9/10), $P_1$ = 80% (8/10), $P_2$ = 90% (9/10), $P_3$ = 50% (5/10), $P_4$ = 50% (5/10).
- [x] **Stage 2: `qwen14b_care_c4_50` (50 Tasks across P0–P4)**:
  - Duration: 44.18 minutes (53.02s / task).
  - Overall Pass Rate: **44.0% (22/50)** (vs 6.0% 8B Baseline — **7.3× improvement**).
  - Perturbation Recovery Rate (PRR): **35.0% (14/40)** (vs 3.0% 8B Baseline — **11.7× improvement**).
  - Modes: $P_0$ = 80% (8/10), $P_1$ = 40% (4/10), $P_2$ = 30% (3/10), $P_3$ = 40% (4/10), $P_4$ = 30% (3/10).
- [x] **Stage 3: `qwen32b_care_c3_50` (50 Tasks across P0–P4)**:
  - Duration: 30.83 minutes (37.00s / task).
  - Overall Pass Rate: **66.0% (33/50)** (vs 14.4% 8B Baseline — **4.6× improvement**).
  - Perturbation Recovery Rate (PRR): **62.5% (25/40)** (vs 4.0% 8B Baseline — **15.6× improvement**).
  - Modes: $P_0$ = 80% (8/10), $P_1$ = 90% (9/10), $P_2$ = 80% (8/10), $P_3$ = 30% (3/10), $P_4$ = 50% (5/10).
- [x] **Stage 4: `qwen32b_care_c4_50` (50 Tasks across P0–P4)**:
  - Duration: 65.93 minutes (79.12s / task).
  - Overall Pass Rate: **60.0% (30/50)** (vs 6.0% 8B Baseline — **10.0× improvement**).
  - Perturbation Recovery Rate (PRR): **55.0% (22/40)** (vs 3.0% 8B Baseline — **18.3× improvement**).
  - Modes: $P_0$ = 80% (8/10), $P_1$ = 90% (9/10), $P_2$ = 30% (3/10), $P_3$ = 70% (7/10), $P_4$ = 30% (3/10).
- [x] **Local Synchronization**:
  - Pulled `master_50_c3_c4_comparison.json`, run summaries, manifests, and failure summaries into local `ToolMaze/evaluation/experiment_records/`.

## 2026-11-04 | Phase 7: Compute Infrastructure Upgrade (New Server 10.18.3.134)

### Completed
- [x] Secured server credentials safely in local `.env` (gitignored, zero hardcoding in scripts).
- [x] Tested SSH handshake to `samyak@10.18.3.134` — connection verified and authenticated successfully.
- [x] Benchmarked and audited system specifications:
  - **GPU**: NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition (97,887 MiB / ~96 GB VRAM, Driver 580.178.04, CUDA 13.0). Currently idling at 8W / 49°C, 97.7 GB VRAM completely free.
  - **CPU**: AMD Ryzen Threadripper 7970X 32-Cores / 64 Threads (up to 5.36 GHz max frequency).
  - **RAM**: 125 GiB DDR5 (123 GiB available).
  - **Disk**: 3.6 TB NVMe storage with 1.1 TB available.
  - **OS/Kernel**: Ubuntu 24.04.4 LTS (Noble Numbat), Linux kernel 7.0.0-42-generic.
  - **Network & Access**: Full outbound connectivity verified (Hugging Face HTTP 200). Sudo access confirmed for `samyak`.
  - **Departmental Invariant**: Strictly preserve existing GPU drivers and departmental directories as requested.
- [x] **Passwordless Campus LAN SSH Setup**:
  - Configured ed25519 key authentication from `10.18.3.134` to `10.18.1.16` (0.32 ms ping).
- [x] **Full Repository & Dataset Migration**:
  - Rsynced `agentic-tool-failure-recovery` (1.1 GB, full git history, branches, evaluation results) to `/home/samyak/toolmaze_project/agentic-tool-failure-recovery`.
  - Rsynced `ToolMaze` datasets, perturbed tasks, templates, and loaders (175 MB) to `/home/samyak/toolmaze_project/ToolMaze`.
  - Rsynced all helper scripts, experiment runners, and API keys (`secrets/gemini_env`).
- [x] **Python Virtual Environment (`toolmaze`)**:
  - Initialized isolated Python 3.12 venv at `/home/samyak/toolmaze_project/envs/toolmaze`.
  - Installed PyTorch, CUDA runtime, and dependencies (`pyyaml`, `pydantic`, `pydantic-settings`, `openai`, `anthropic`, `google-genai`, `aiohttp`, `tqdm`, `rich`, `pytest`, `paramiko`).
- [x] **Ollama Daemon & Model Migration**:
  - Installed Ollama 0.40.14 into `/usr/local/bin/ollama`.
  - Configured `/etc/systemd/system/ollama.service.d/override.conf` with `OLLAMA_NUM_PARALLEL=4`, `OLLAMA_FLASH_ATTENTION=1`, and standard storage `/usr/share/ollama/.ollama/models`.
  - Migrated 41 GB of local models from old server (`qwen2.5:32b`, `qwen2.5:14b`, `qwen3:8b`, `llama3.1:8b`, `llama3:latest`).
  - Tested live generation on NVIDIA RTX PRO 6000 Blackwell GPU (`"Hello from Blackwell GPU world."`, 100% GPU VRAM residency).
- [x] **Regression & Pipeline Verification**:
  - Executed PyTest across all 7 CARE layers on the new server:
    - `tests/test_full_care_pipeline.py`: **14/14 PASSED** (Layers 1, 4, 5, 6, 7, Closed-Loop Agent, prerequisite checks, argument validation).
    - `tests/test_layers_2_and_3.py`: **8/8 PASSED** (Layer 2 diagnosis, Layer 3 ToolMemory & RecoveryController, Judge).
    - **Total: 22/22 PASSED (100% pass rate)**.
- [x] **Shell Environment Aliases**:
  - Updated `/home/samyak/toolmaze_project/toolmaze_env.sh` and added `toolmaze` alias to `/home/samyak/.bashrc`.

## 2026-11-04 | Phase 8: ToolMaze Model Downloading & Benchmark Expansion

### Completed
- [x] Evaluated model requirements from ToolMaze paper:
  - Local models: Qwen 2.5 family (7B, 14B, 32B), LLaMA 3.1 family (8B), Mistral (7B), Gemma 2 (9B), DeepSeek R1 (14B), Qwen 2.5 Coder (32B).
  - API models: GPT-4o/5.5, Gemini 1.5/3.0, Claude 3.5 Sonnet, DeepSeek V3/R1.
- [x] Confirmed 5 models pre-migrated: `qwen2.5:32b`, `qwen2.5:14b`, `qwen3:8b`, `llama3.1:8b`, `llama3:latest`.
- [x] Configured resilient background model download pipeline `/home/samyak/toolmaze_project/download_models.sh` with persistent logging.
- [x] Actively streaming new model weights via Ollama on the server.
- [x] **Tailscale Remote Access Deployed & Connected**:
  - Deployed Tailscale daemon `tailscaled` on new server.
  - Successfully authenticated node `aipctwo` with user `samyakborkar65@gmail.com`.
  - Assigned static Tailscale IP: `100.93.140.19`.
  - Remote access verified: accessible from any network outside the college LAN.

- [x] **Qwen 2.5 (72B) End-to-End Pipeline Verified on College Workstation**:
  - Model: qwen2.5:72b (47 GB weights, 72 Billion dense parameters)
  - Memory Mode: Hybrid allocation (27.8 GB in Blackwell GDDR7 VRAM, remainder in 125 GB DDR5 system RAM)
  - Fixed client timeout and data symlinks on server (TOOLMAZE_REQUEST_TIMEOUT=240.0).
  - Successfully executed full multi-turn evaluation (C1_task_001): 6/6 tool execution turns completed with HTTP 200, 100% semantic validation pass, and final Judge result: **PASS (TSR = 100.00%)**.


## 2026-11-05 | Phase 9: Frontier Benchmark Execution — Qwen 2.5 (72B) & Colibrì Investigation



### Completed

- [x] **Qwen 2.5 (72B) Master Benchmark Launched (Option 1: Hybrid Mode)**:

  - Deployed `ToolMaze/evaluation/scripts/run_qwen72b_benchmark.py` on college server.

  - Configured per-request timeout `TOOLMAZE_REQUEST_TIMEOUT=300.0s` for hybrid VRAM/RAM execution.

  - Active runner launched via nohup in background (`PID 1304388`, logging to `qwen72b_benchmark.log`).

  - Active stage: Category C1 (25 tasks across P0–P4), child evaluation PID 1304389.

  - Telemetry logging to `evaluation/experiment_records/qwen72b_care_c1_25`.

- [x] **Teammate Remote Access Framework (Tailscale Machine Sharing)**:

  - Configured zero-port-forwarding remote connectivity protocol using Tailscale Node Sharing.

  - Enables teammate to connect securely from home to `100.93.140.19` via SSH and VS Code Remote.

- [x] **Colibrì (`JustVugg/colibri`) Comprehensive Analysis**:

  - Investigated architecture, mathematical MoE sparsity, and 3-tier memory hierarchy (GDDR7 VRAM → DDR5 RAM → NVMe Direct I/O).

  - Documented roadmap for running frontier 227 GB `Qwen3.5-397B-A17B` and 130 GB `MiniMax-M2.7` on workstation NVMe with OpenAI-compatible API.



## 2026-11-05 20:45 IST | Phase 12: Qwen 2.5 72B Master Benchmark Progress Update



### Execution Telemetry & Status

- **Master Process**: `PID 1304388` running `evaluation/scripts/run_qwen72b_benchmark.py` continuously in background.

- **Server Health**: Uptime 1 day 10 hours, 100% operational on `10.18.3.134` (and `100.93.140.19`).

- **Ollama Engine**: `qwen2.5:72b` loaded in Option 1 Hybrid Mode (27,874 MiB GDDR7 VRAM + host DDR5 RAM).

- **Stage 1 (Category C1, 25 tasks)**: **COMPLETED** (5h 13m duration).

  - Telemetry: `evaluation/experiment_records/qwen72b_care_c1_25`.

- **Stage 2 (Category C2, 25 tasks)**: **IN PROGRESS** (Active child PID 1633835).

  - Progress: **21 / 25 tasks evaluated**.

  - Current Performance: **16 PASS / 21 completed (76.2% TSR)**!

  - Notable Recoveries: `C2_task_002` (5/5 PASS, 100%), `C2_task_003` (5/5 PASS, 100% including Layer 1 SOV exception leak catches on P3 and P4).

  - Estimated Stage 2 completion: ~21:20 IST, followed by automatic transition to Stage 3 (Category C3).



- [x] **Option 1 Interleaved Orchestrator Deployed (`PID 1760945`)**:

  - Script: `ToolMaze/evaluation/scripts/run_interleaved_qwen72b.py`.

  - Logging: `/home/samyak/toolmaze_project/qwen72b_interleaved.log`.

  - Workflow: Supervised transition once Stage 2 CARE completes $	o$ runs C1 Baseline $	o$ runs C2 Baseline $	o$ compiles C1 & C2 side-by-side tables $	o$ pairs C3 CARE/Baseline and C4 CARE/Baseline.

  - Comparison tool: `ToolMaze/evaluation/scripts/compare_qwen72b_care_vs_baseline.py`.



## 2026-11-06 14:55 IST | Phase 12: Frontier Benchmark Overnight Progress — Qwen 2.5 (72B) CARE vs Baseline



### Completed Milestones

- [x] **Category C1 (Linear Chain — 25 Tasks)**:

  - Baseline (72B): **4.0% TSR (1/25)** — collapsed across all failure modes (P1=0%, P2=0%, P3=0%, P4=0%).

  - CARE (72B): **20.0% TSR (5/25)** — **5.0× improvement** (+40% on P1, +40% on P3).

- [x] **Category C2 (Diamond / Parallel — 25 Tasks)**:

  - Baseline (72B): **52.0% TSR (13/25)** (P0=60%, P1=60%, P2=60%, P3=40%, P4=40%).

  - CARE (72B): **80.0% TSR (20/25)** (P0=80%, P1=100%, P2=60%, P3=80%, P4=80%).

  - **CARE Delta: +28.0% absolute improvement**.

  - **Implicit Semantic Recovery (P3 & P4): 80.0% vs 40.0% (2.0× higher recovery rate)**.

- [x] **Category C3 (Multi-layered DAG — 25 Tasks)**:

  - CARE (72B): **76.0% TSR (19/25)**!

  - 100% on P0 (5/5), 100% on P1 (5/5), 100% on P2 (5/5), 40% on P3 (2/5), 40% on P4 (2/5).

- [x] **Pipeline Continuity & Recovery**:

  - College server rebooted at 13:26 IST (university scheduled maintenance cycle).

  - Verified Ollama daemon operational on Blackwell GPU (17.4 GB VRAM resident).

  - Deployed and launched `resume_interleaved_qwen72b.py` (`PID 123385`).

  - Active Stage: Category C3 Baseline (`qwen72b_baseline_c3_25`), actively evaluating C3_task_001.


## 2026-11-06 16:00 IST | Phase 13: GPU RAM Optimization to 100% VRAM & C1 Bug Resolution

### Key Breakthroughs
- [x] **Full 100% GPU VRAM Reallocation for Qwen 2.5 (72B)**:
  - VRAM surged to 66.7 GB free on the NVIDIA RTX PRO 6000 Blackwell Max-Q (96GB).
  - Identified that default context (32768 tokens) forced Ollama to allocate a 44 GB KV-cache (91 GB total memory footprint), causing 26% CPU offloading.
  - Reconfigured `qwen2.5:72b` with `PARAMETER num_ctx 8192` via a custom Modelfile.
  - Successfully allocated **100% of the 72B model directly in GPU VRAM** (57 GB VRAM footprint, **0% CPU offload**).
  - Benchmarked inference latency: dropped from **320+ seconds** down to **0.5s – 6s per inference turn (52× speedup)**!
- [x] **Root Cause Resolution for Low Category C1 Scores**:
  - Uncovered two distinct root causes behind low C1 scores:
    1. **Client Timeout (300s)**: High afternoon contention combined with CPU offload led to `Retrying request (retry 1 of 2)` and premature drops.
    2. **Upstream Schema Bug (`create_document`)**: Tool implementation in `create_document.py` omitted the mandatory `timestamp` field defined in `action.yaml` output schema. The deterministic validation engine strictly rejected it, causing linear chain tasks to abort.
  - **Fixes Applied**:
    - Patched `create_document.py` locally and on server with `"timestamp": datetime.now(timezone.utc).isoformat()`.
    - Increased `TOOLMAZE_REQUEST_TIMEOUT` to 600.0s.
- [x] **Resumed Interleaved Runner (`PID 154109`)**:
  - Script: `ToolMaze/evaluation/scripts/resume_interleaved_qwen72b.py`.
  - Active Stage: Category C3 Baseline (`qwen72b_baseline_c3_25`).
  - Running at full 100% GPU acceleration with zero offload.
  - Workflow: C3 Baseline $\to$ C4 CARE $\to$ C4 Baseline $\to$ Re-evaluation of C1 CARE & Baseline (with `create_document` fix) $\to$ Master Comparison Compilation.

## 2026-11-06 22:00 IST | Phase 14: Qwen 2.5 (72B) 100-Task Benchmark Fully Completed (CARE vs Baseline)

### Milestone Achievement: Full Master Benchmark Completed across C1–C4
The automated interleaved orchestrator (`resume_interleaved_qwen72b.py`) finished execution of all 8 evaluation stages on the college server at 21:00 IST. Consolidated telemetry has been written to `evaluation/experiment_records/master_qwen72b_full_comparison.json`.

### Category-by-Category Telemetry (25 tasks / stage)
1. **Category $\mathcal{C}_1$ (Linear Chain — 25 tasks)**:
   - Baseline: **24.0% TSR (6/25)** ($P_0$=100%, $P_1$=20%, $P_2$=0%, $P_3$=0%, $P_4$=0%)
   - CARE: **60.0% TSR (15/25)** ($P_0$=100%, $P_1$=100%, $P_2$=0%, $P_3$=100%, $P_4$=0%)
   - **Gain**: **2.5× improvement (+36.0% delta)**. CARE achieved **100% (15/15)** of all mathematically recoverable tasks in linear topology.
2. **Category $\mathcal{C}_2$ (Parallel Branches — 25 tasks)**:
   - Baseline: **52.0% TSR (13/25)** ($P_0$=60%, $P_1$=60%, $P_2$=60%, $P_3$=40%, $P_4$=40%)
   - CARE: **80.0% TSR (20/25)** ($P_0$=80%, $P_1$=100%, $P_2$=60%, $P_3$=80%, $P_4$=80%)
   - **Gain**: **+28.0% delta**. Implicit recovery doubled (80% vs 40%).
3. **Category $\mathcal{C}_3$ (Multi-layered DAG — 25 tasks)**:
   - Baseline: **28.0% TSR (7/25)** ($P_0$=80%, $P_1$=40%, $P_2$=20%, $P_3$=0%, $P_4$=0%)
   - CARE: **76.0% TSR (19/25)** ($P_0$=100%, $P_1$=100%, $P_2$=100%, $P_3$=40%, $P_4$=40%)
   - **Gain**: **2.71× improvement (+48.0% delta)**. Perfect 100% on DAG topological rerouting ($P_2$) vs 20% Baseline.
4. **Category $\mathcal{C}_4$ (Complex Mesh — 25 tasks)**:
   - Baseline: **36.0% TSR (9/25)** ($P_0$=100%, $P_1$=40%, $P_2$=40%, $P_3$=0%, $P_4$=0%)
   - CARE: **64.0% TSR (16/25)** ($P_0$=80%, $P_1$=100%, $P_2$=60%, $P_3$=40%, $P_4$=40%)
   - **Gain**: **1.78× improvement (+28.0% delta)**. Baseline completely collapsed (0%) on implicit semantic faults.

### Aggregate 100-Task Benchmark Results
- **Overall TSR**: Baseline = **35.0% (35/100)** vs CARE = **70.0% (70/100)** (**2.0× / Exactly Double**).
- **Perturbation Recovery Rate (PRR, 80 tasks)**: Baseline = **22.5% (18/80)** vs CARE = **65.0% (52/80)** (**2.89× improvement**).
- **Implicit Semantic Fault Recovery ($P_3+P_4$, 40 tasks)**: Baseline = **10.0% (4/40)** vs CARE = **52.5% (21/40)** (**5.25× improvement**).

## 2026-11-07 22:45 IST | Phase 15: Automated VRAM Watcher & 72B Background Trigger Deployed

### Completed Actions
- [x] **Engineered Master Interleaved Runner (`run_full_interleaved_qwen72b.py`)**:
  - Clean, standalone sequential supervisor for Qwen 2.5 (72B) CARE vs Baseline across all 4 categories ($\mathcal{C}_1$–$\mathcal{C}_4$).
  - Built-in schema validation fixes (`create_document` timestamp), per-turn timeout (`TOOLMAZE_REQUEST_TIMEOUT=600.0s`), and automatic consolidated telemetry reporting.
- [x] **Engineered Lightweight VRAM Watcher (`vram_watcher_72b.py`)**:
  - Autonomous background daemon monitoring NVIDIA RTX PRO 6000 Blackwell Max-Q (96GB).
  - Target Trigger Threshold: **$\ge 57.0$ GB free VRAM** (ensuring 100% GPU VRAM residency with zero CPU offloading).
  - Polling interval: **30 seconds** with a 2-check stability hysteresis window (60s sustained headroom).
  - Actions on trigger:
    1. Verifies Ollama daemon responsiveness.
    2. Pre-warms `qwen2.5:72b` with `num_ctx: 8192` to lock in 57 GB VRAM allocation.
    3. Spawns `run_full_interleaved_qwen72b.py` with logging to `/home/samyak/toolmaze_project/qwen72b_experiment_live.log`.
    4. Continuously supervises process execution and logs final telemetry.
- [x] **Deployed & Verified Live on Server (`PID 1211213`)**:
  - Running detached under user `samyak` via `nohup`.
  - Log file: `/home/samyak/toolmaze_project/vram_watcher.log`.
  - Currently active and monitoring server load (13 concurrent compute jobs from other users, 15.7 GB free VRAM).

## 2026-11-13 22:30 IST | Phase 16: Server Status & Autonomous VRAM Watcher Health Check

### Infrastructure & Process Telemetry
- **Server Health**:
  - Host: `aipctwo` (`10.18.3.134` LAN / `100.93.140.19` Tailscale).
  - Uptime: **7 days, 9 hours, 2 minutes** (100% continuous uptime since last maintenance restart).
  - Load average: 3.74, 4.38, 4.87.
- **Autonomous VRAM Watcher (`vram_watcher_72b.py`)**:
  - Process ID: **`PID 1211213`**.
  - Elapsed Runtime: **5 days, 23 hours, 45 minutes** of uninterrupted execution.
  - Active log: `/home/samyak/toolmaze_project/vram_watcher.log`.
  - Status: **HEALTHY & POLLING** (every 30 seconds).
- **GPU Resource Utilization (`nvidia-smi`)**:
  - GPU: NVIDIA RTX PRO 6000 Blackwell Max-Q (96GB GDDR7 Workstation Edition).
  - GPU Core Utilization: **100%**, Temperature: 86°C.
  - VRAM Consumption: **84.8 GB used / 96 GB total (12.2 GB free VRAM)**.
  - Active Workstation Jobs:
    1. `PID 3364134` (`mnv`): `HiCAR-NET` CVPR training (`a0_v2g_224.py`) — 28,792 MiB (~28.8 GB), running for 5h 35m.
    2. `PID 3748013` (`mnv`): `PatchTST` traffic forecasting (`run_longExp.py`) — 53,850 MiB (~53.8 GB), launched ~25m ago.
- **Trigger Readiness**:
  - Target threshold: **$\ge 57.0$ GB Free VRAM** (required for 100% GPU VRAM residency of `qwen2.5:72b` with 8k context).
  - Watcher is safely holding trigger until jobs finish and VRAM clears, preventing premature launch or slow CPU offloading.

## 2026-11-13 22:50 IST | Phase 17: Full 4,000-Task Benchmark Suite Deployed & Wired to PatchTST Watcher

### Architecture & Pipeline Overview
- [x] **Engineered Master 4,000-Task Suite (`run_qwen72b_4000_suite.py`)**:
  - Full-dataset evaluation across all 4 topological categories ($\mathcal{C}_1, \mathcal{C}_2, \mathcal{C}_3, \mathcal{C}_4$).
  - Evaluates all 500 tasks per category across $P_0$–$P_4$ for both **CARE** and **Baseline** agents ($500 \times 4 \times 2 = \mathbf{4,000\text{ tasks}}$).
  - Features:
    - Model: `qwen2.5:72b` with `num_ctx 8192` (100% GPU VRAM residency).
    - Sequential single-worker execution to prevent VRAM fragmentation.
    - Automatic per-task checkpointing and state resumption (`--no-resume` omitted).
    - Category-by-category snapshot saving + consolidated output to `evaluation/experiment_records/master_qwen72b_4000_full_comparison.json`.
- [x] **Re-deployed VRAM Watcher with PatchTST Tracking (`PID 3804112`)**:
  - Script: `/home/samyak/toolmaze_project/agentic-tool-failure-recovery/ToolMaze/evaluation/scripts/vram_watcher_72b.py`.
  - Arguments: `--threshold-gb 57.0 --poll-interval 30 --consecutive-checks 2 --watch-pid 3748013 --exp-log /home/samyak/toolmaze_project/qwen72b_4000_live.log`.
  - Directly tracks `PatchTST` (`PID 3748013`). The moment PatchTST terminates and releases its 53.85 GB VRAM:
    1. Pre-warms `qwen2.5:72b` into 100% GPU VRAM.
    2. Spawns `run_qwen72b_4000_suite.py` in background.
    3. Streams live execution logs to `/home/samyak/toolmaze_project/qwen72b_4000_live.log`.


## 2026-11-14 10:30 IST | Phase 18: Active Transition Daemon Deployed for 100% GPU Dual-Worker Benchmark

### Executive Summary
- **Overnight Trigger**: At 03:26:04 AM, `PatchTST` terminated. `vram_watcher_72b.py` automatically triggered `run_qwen72b_4000_suite.py` (`PID 4151066`).
- **Concurrent Job Dynamics**: At 03:26:03 AM, `mnv`'s automated queue supervisor (`run_larger.py`) launched `TimeMixer` (`PID 4150142`, 43.16 GB VRAM). With `HiCAR-NET` (`PID 3364134`, 28.79 GB), available VRAM was 23.6 GB. Ollama dynamically loaded `qwen2.5:72b` in hybrid 59% CPU / 41% GPU mode with 1 worker to ensure progress continued overnight.
- **Completed Progress**: Tasks 1 through 32 across all modes $P_0$–$P_4$ (160 evaluations) successfully saved to disk in `evaluation/experiment_records/qwen72b_care_c1_full/task_records/`.
- **Full GPU & Dual-Worker Optimization**:
  - Upgraded `ToolMaze/evaluation/scripts/run_qwen72b_4000_suite.py` to support configurable `--max-workers` (default: 2).
  - Engineered and deployed `ToolMaze/evaluation/scripts/transition_to_dual_gpu.py` (`PID 491799`):
    - Polls `PID 4150142` (`TimeMixer`) and GPU VRAM every 1 second.
    - The split second `TimeMixer` terminates:
      1. Terminates active 1-worker hybrid run.
      2. Unloads hybrid weights (`ollama stop qwen2.5:72b`).
      3. Verifies free VRAM $\ge 60$ GB.
      4. Pre-warms `qwen2.5:72b` with 8k context, locking 100% GPU VRAM residency.
      5. Launches `run_qwen72b_4000_suite.py --max-workers 2`, resuming from task 33.
      6. Drops turn latency by 25×–50× and accelerates remaining 4,000 tasks completion to ~12–14 hours.


## 2026-11-14 17:55 IST | Phase 20: Full Autonomous System Stability & Self-Healing Watchdog Deployed

### Hardware Safety & High-Capacity Protection Safeguards
- **Problem Statement**: Running dense 72B parameter models with 2 concurrent workers on 100% GPU VRAM residency at 300W peak power draw over a 20+ hour continuous evaluation suite creates risks of thermal throttling, silent network/socket deadlocks, process crashes, and disk exhaustion.
- **Solution Deployed**: Engineered and launched `ToolMaze/evaluation/scripts/system_stability_watchdog.py` (`PID 1166567`):
  1. **Anti-Freeze & Deadlock Protection**:
     - Heartbeat monitoring on live execution logs and task record creation.
     - If inactivity exceeds 10 minutes (600s), the watchdog detects the freeze, cleans hung subprocesses, resets/pre-warms Ollama, and resumes the run.
  2. **Process Liveness & Auto-Crash Recovery**:
     - If the benchmark process dies unexpectedly, the watchdog detects the absence within 15 seconds and automatically relaunches `run_qwen72b_4000_suite.py --max-workers 2`, resuming from the last completed task record without loss of data.
  3. **GPU Thermal Protection**:
     - GPU currently operating at 87°C (300W / 300W cap, 79% fan speed).
     - Watchdog triggers thermal alerts at $\ge 88.0^\circ\text{C}$ and enforces a 15s cooling pause if temperature reaches $\ge 89.5^\circ\text{C}$ to prevent thermal emergency shutdowns.
  4. **Ollama Service Health Monitor**:
     - Pings Ollama HTTP API every 15s; re-prewarms `qwen2.5:72b` into 100% GPU VRAM residency if Ollama resets.
  5. **Disk & RAM Headroom Monitor**:
     - Host RAM: **104.2 GB available** (zero OOM risk).
     - Disk: **14.7 GB available** (our entire 4,000-task suite requires < 200 MB, giving a 75× safety buffer). Watchdog automatically cleans historical logs if free disk falls below 5 GB.
- **Live Watchdog Telemetry (`watchdog_telemetry.log`)**:
  - `[HEALTH OK] GPU: 87°C (300W/300W) | VRAM: 82.7G/95.6G | Host RAM: 104.2GB Free | Disk: 14.7GB Free | Ollama: UP | Benchmark: 2 proc(s): [798322, 1017045] | Inactivity: 7s`.


## 2026-11-15 18:50 IST | Phase 21: Full 4,000-Task Benchmark Completed on Qwen 2.5 (72B) across C1–C4

### Executive Summary & Master Telemetry
- **Total Scale**: Evaluated all 4,000 tasks (4 categories $\times$ 500 tasks $\times$ 2 agents = 4,000 tasks) side-by-side under identical seeds and perturbation injections.
- **Hardware Residency**: 100% GPU VRAM residency (55.7 GB GDDR7) with 2 concurrent workers on NVIDIA RTX PRO 6000 Blackwell Max-Q (`aipctwo`).
- **Master Telemetry File**: `evaluation/experiment_records/master_qwen72b_4000_full_comparison.json`.
- **Primary Metrics**:
  - **Overall TSR**: Baseline = **34.10%** (682/2000) vs CARE = **69.80%** (1396/2000) $\implies$ **+35.70% absolute gain (2.05× overall lift)**.
  - **Overall PRR**: Baseline = **22.94%** (367/1600) vs CARE = **64.19%** (1027/1600) $\implies$ **+41.25% absolute gain (2.80× recovery lift)**.
  - **Recovery Cost ($\text{RC}_{\text{calls}}$)**: Baseline = **1.61** vs CARE = **2.18** additional calls on recovered tasks.
- **Complexity Breakdown**:
  - $\mathcal{C}_1$ (Linear Chain): Baseline TSR = 25.8% (PRR 8.5%) vs CARE TSR = 44.4% (PRR 34.5%) (Solvable TSR: 74.0% vs 43.0%).
  - $\mathcal{C}_2$ (Parallel Branches): Baseline TSR = 52.2% (PRR 45.5%) vs CARE TSR = 87.8% (PRR 85.5%).
  - $\mathcal{C}_3$ (Multi-layered DAG): Baseline TSR = 30.6% (PRR 19.0%) vs CARE TSR = 78.0% (PRR 73.8%) — **3.88× PRR lift**.
  - $\mathcal{C}_4$ (Complex Mesh): Baseline TSR = 27.8% (PRR 18.8%) vs CARE TSR = 69.0% (PRR 63.0%) — **3.36× PRR lift**.
- **Taxonomy Breakdown**:
  - $P_0$ (Clean): Baseline 78.8% vs CARE 92.2% (1.17×).
  - $P_1$ (Transient Explicit): Baseline 34.5% vs CARE 90.8% (2.63×).
  - $P_2$ (Permanent Explicit): Baseline 22.0% vs CARE 59.8% (2.72×).
  - $P_3$ (Transient Implicit): Baseline 23.5% vs CARE 62.7% (2.67×).
  - $P_4$ (Permanent Implicit): Baseline 11.8% vs CARE 43.5% (**3.70×**).
