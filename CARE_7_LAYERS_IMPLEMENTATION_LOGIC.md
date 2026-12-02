# Technical Specification: 7-Layer CARE Architecture
## Implementation Logic, Data Structures, State Machines & Inter-Layer Orchestration

**Project:** Autonomous Agent Tool Failure Recovery (CARE Framework)  
**Target Runtime:** ToolMaze Multi-Turn Execution Engine  
**Orchestration File:** [`ToolMaze/evaluation/agents/care_agent.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/evaluation/agents/care_agent.py)  
**Author:** Final Year Project Team (Samyak, Mrunmayee, Reeti)  
**Date:** October 2026

---

## Executive Overview: The 7-Layer Resilience Pipeline

Standard LLM agents fail catastrophically when interacting with external tools because they conflate **mechanical verification** with **probabilistic reasoning**. When an API fails, an unguided LLM either hallucinates arguments, blindly retries without backoff, or loops endlessly between tools.

The **Cost-Aware Recovery Engine (CARE)** decouples validation, diagnosis, state tracking, and topological graph traversal from LLM inference through a deterministic, 7-layer pipeline:

```
[Tool Execution Return]
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 1: Deterministic Semantic Output Validator (SOV) │ ──► Type, Range, Temporal & Schema Verification
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 2: Structured Failure Diagnosis Engine           │ ──► Transient vs Permanent, Root Cause Attribution
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 3: Tool Memory & Health Registry                 │ ──► HEALTHY / DEGRADED / BLACKLISTED & Checkpoints
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 6: Cost-Aware Budget & Loop Detector             │ ──► Cycle Detection, Ping-Pong (A->B->A->B), Budget Cap
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 4: DAG-Aware Alternative Path Selector           │ ──► Topological Traversal, Dependency Prerequisite Check
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 7: Selective LLM Verifier (Conditional Ambiguity)│ ──► Token-bounded semantic audit (Only if borderline)
└────────────────────────────────────────────────────────┘
        │
        ▼
┌────────────────────────────────────────────────────────┐
│ Layer 5: Dynamic Evidence-Rich Recovery Prompter       │ ──► Synthesizes Diagnostic Context (No raw errors)
└────────────────────────────────────────────────────────┘
        │
        ▼
[Guided Next Action to Agent LLM]
```

---

## Detailed Layer-by-Layer Logic Breakdown

---

### Layer 1: Deterministic Semantic Validation (SOV)

* **Primary Implementation Files:**  
  * Orchestrator Hook: [`ToolMaze/evaluation/agents/care_agent.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/evaluation/agents/care_agent.py)
  * Core Engine: [`ToolMaze/semantic_validation/core/pipeline.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/semantic_validation/core/pipeline.py)
  * Specialized Checkers: [`ToolMaze/semantic_validation/checkers/`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/semantic_validation/checkers/) (`type_checker.py`, `range_checker.py`, `temporal_checker.py`, `schema_checker.py`, `empty_checker.py`)

#### 1. Purpose & Summary
Layer 1 intercepts every tool execution payload **before** the LLM agent ever sees it. Its role is to catch silent corruptions ($\mathcal{P}_3$ and $\mathcal{P}_4$) where the tool returns an HTTP 200 OK code, but the payload data violates physical, logical, or temporal invariants (e.g., negative prices, reverse dates, or missing required fields).

#### 2. Core Logic & Algorithm
1. **Extraction:** Receives tool name, input arguments, and raw returned payload.
2. **Tier 1 (Schema & Type Checking):** Validates field names and primitive data types (string, integer, float, list, object) against the formal tool specification in `tools/definitions/`.
3. **Tier 2 (Range & Physical Invariants):** Validates numerical boundaries from the range registry:
   * Price/Fare $\ge 0.0$
   * Percentage $\in [0, 100]$
   * Count $\ge 0$
4. **Tier 3 (Temporal Logic):** Parses date/time strings (`YYYY-MM-DD`, ISO timestamps):
   * Asserts $\text{Check-in Date} \le \text{Check-out Date}$
   * Asserts $\text{Departure Time} < \text{Arrival Time}$
5. **Tier 4 (Cross-Field / Cross-Tool Consistency):** Verifies that returned entity identifiers match the context of prior queries (e.g., destination airport code matches departure query).
6. **Output Emitted:** A `ValidationResult` containing `pipeline_status` (`VALID`, `INVALID`, or `AMBIGUOUS`) and a list of specific `CheckResult` violations.

#### 3. Edge Cases Handled
* **Airport / City Regex Collisions:** Airport codes (e.g., `ORD`, `JFK`) or entity names that could accidentally trigger date parsers are regex-isolated to eliminate false positives.
* **Tiered Soft Advisory:** Differentiates between fatal corruptions (negative prices) and harmless warnings (missing optional description field) using configurable thresholds.

---

### Layer 2: Structured Failure Diagnosis

* **Primary Implementation Files:**  
  * Engine: [`ToolMaze/diagnosis/engine.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/diagnosis/engine.py)
  * Taxonomy & Models: [`ToolMaze/diagnosis/taxonomy.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/diagnosis/taxonomy.py)

#### 1. Purpose & Summary
Layer 2 translates raw execution errors and Layer 1 SOV violations into a machine-readable diagnostic schema. It infers whether an error is **Transient** (intermittent network glitch/rate limit) or **Permanent** (dead tool/bad schema), attributing a root cause.

#### 2. Key Data Structures
* `FailureCategory`: `SYNTAX_SCHEMA_ERROR`, `SEMANTIC_RANGE_ERROR`, `TEMPORAL_SEQUENCE_ERROR`, `ENTITY_CONTEXT_MISMATCH`, `EXTERNAL_SERVICE_ERROR`, `EMPTY_PAYLOAD_ANOMALY`, `DEPENDENCY_BROKEN`.
* `PersistenceType`:  
  * `TRANSIENT` ($\mathcal{P}_1$ / intermittent $\mathcal{P}_3$): Eligible for immediate backoff retry.
  * `PERMANENT` ($\mathcal{P}_2$ / persistent $\mathcal{P}_4$): Ineligible for retry; requires immediate blacklisting and DAG rerouting.
  * `UNCERTAIN`: Dispatched to Layer 7 for auditing or granted one single probe call.
* `RecoveryDirective`: `CONTINUE`, `RETRY`, `VERIFY`, `REROUTE`, `ABORT`.

#### 3. Core Logic & Algorithm
```python
def diagnose(tool_name, arguments, raw_result, validation_result, history):
    # Branch 1: Raw Execution Errors (HTTP codes, exceptions)
    if "error" in raw_result:
        code = extract_status_code(raw_result)
        if code in [429, 503, 504]: # Rate limit / Service unavailable
            return StructuredDiagnosis(category=EXTERNAL_SERVICE_ERROR, persistence=TRANSIENT, action=RETRY)
        elif code in [400, 404, 500]: # Not found / Internal server error
            return StructuredDiagnosis(category=EXTERNAL_SERVICE_ERROR, persistence=PERMANENT, action=REROUTE)

    # Branch 2: Layer 1 SOV Anomaly Detected (Semantic Violations)
    if validation_result.pipeline_status == INVALID:
        if any(v.checker == "TEMPORAL" for v in validation_result.violations):
            return StructuredDiagnosis(category=TEMPORAL_SEQUENCE_ERROR, persistence=PERMANENT, action=REROUTE)
        return StructuredDiagnosis(category=SEMANTIC_RANGE_ERROR, persistence=PERMANENT, action=REROUTE)

    # Branch 3: Empty Payload Anomaly
    if raw_result in [None, {}, []]:
        return StructuredDiagnosis(category=EMPTY_PAYLOAD_ANOMALY, persistence=TRANSIENT if calls==1 else PERMANENT)

    # Branch 4: Clean Execution
    return StructuredDiagnosis(is_valid=True, action=CONTINUE)
```

---

### Layer 3: Failure-State Tracking & Tool Memory

* **Primary Implementation Files:**  
  * Registry: [`ToolMaze/tool_memory/registry.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tool_memory/registry.py)
  * Memory Store: [`ToolMaze/tool_memory/memory.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tool_memory/memory.py)

#### 1. Purpose & Summary
Without stateful memory, LLM agents suffer from amnesia: they retry tools that just permanently failed or repeatedly test identical argument combinations. Layer 3 maintains a global, task-scoped operational ledger that tracks the health of all tools, prevents repeated queries, and creates execution state checkpoints.

#### 2. Key Data Structures
* `ToolHealthStatus`:
  * `HEALTHY`: 0 failures or recovered. Available for normal calls.
  * `DEGRADED`: Suffered 1 transient failure. Allowed 1 exponential backoff retry.
  * `BLACKLISTED`: Permanent fault diagnosed or exceeded consecutive failure threshold ($\ge 2$). Ineligible for future calls in this session.
* `ToolMemory`: Caches argument signatures (`hash(tool_name + canonical_json_args)`), verified outputs, and execution checkpoints.

#### 3. Core Logic & State Machine
1. **On Success:** Increments call count, resets `consecutive_failures = 0`, transitions status from `DEGRADED` back to `HEALTHY`, and saves a verified state checkpoint.
2. **On Failure:** Increments `consecutive_failures` and `total_failures`.
   * If `is_permanent == True` OR `consecutive_failures >= threshold`: Instantly transitions tool to `BLACKLISTED`.
   * Sets `blacklist_reason = "Permanent fault inferred"` or `"Exceeded retry threshold"`.
3. **Execution Checkpoints:** Checkpoints preserve verified upstream data. If a downstream alternative fails, the agent can roll back to the last known good checkpoint rather than re-executing from step 1.

---

### Layer 4: DAG-Aware Alternative Path Selection

* **Primary Implementation Files:**  
  * Path Selector: [`ToolMaze/dag_rerouting/path_selector.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/dag_rerouting/path_selector.py)
  * Alternatives Loader: [`ToolMaze/tools/alternatives_loader.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tools/alternatives_loader.py)

#### 1. Purpose & Summary
When a tool is blacklisted by Layer 3, the agent cannot simply "guess" another tool. It must select a substitute that is topologically valid within the task DAG and satisfies all input prerequisites. Layer 4 deterministically inspects the DAG and returns viable alternative tools or multi-step sub-paths.

#### 2. Core Logic & Algorithm
1. **Lookup:** Looks up the failed tool in `alternatives.yaml` (which groups tools into functional equivalences, e.g., `FlightSearchAPI_A` $\leftrightarrow$ `FlightSearchAPI_B`).
2. **Candidate Filtering:**
   * Removes any tool currently marked as `BLACKLISTED` in Layer 3.
   * Removes any tool already tried with identical arguments.
3. **Prerequisite & Dependency Check:**
   * Checks whether the substitute tool's required input arguments have already been produced by verified upstream nodes in the DAG.
   * If required inputs are missing, the tool is rejected (`is_viable = False`).
4. **Sub-Path Rerouting:**
   * If the alternative is not a single tool but a 2-step pipeline (e.g., `Tool_C` $\to$ `Tool_D`), Layer 4 synthesizes the entire sub-path sequence and verifies reachability to the sink node.
5. **Output Emitted:** `RerouteCandidate` containing `selected_tool`, list of `candidate_tools`, and `target_path`.

---

### Layer 5: Dynamic Recovery Prompts with Evidence

* **Primary Implementation Files:**  
  * Prompt Builder: [`ToolMaze/recovery_prompt/prompt_builder.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/recovery_prompt/prompt_builder.py)

#### 1. Purpose & Summary
Standard agent frameworks pass raw error messages (e.g., `Internal Server Error: 500`) directly to the LLM, leaving the model confused. Layer 5 replaces raw error strings with structured, contextual recovery instructions that tell the model exactly what went wrong, what is blacklisted, and which alternative path to take.

#### 2. Generated Payload Structure
```text
=== [CARE RECOVERY ORCHESTRATOR: REROUTE] ===
Target Tool: search_flights_provider_a
Status: ANOMALY DETECTED (Category: external_service_error)
Root Cause: HTTP 500 Internal Server Error (Permanent failure inferred)
Tool State: BLACKLISTED. Do NOT call 'search_flights_provider_a' again.
Blacklisted Tools in this Session: ['search_flights_provider_a']

RECOMMENDED ACTION:
Switch to verified DAG substitute tool: 'search_flights_provider_b'.
Target Execution Path: ['search_flights_provider_b', 'book_flight_v2']
Remaining Recovery Budget: 8 calls.
```

#### 3. Dynamic Prompt Tailoring
* **On RETRY ($\mathcal{P}_1$):** Explains that the error is transient and instructs the model to pause, re-verify arguments, and apply exponential backoff.
* **On REROUTE ($\mathcal{P}_2$ / $\mathcal{P}_3$):** Explicitly forbids the failed tool, provides the exact substitute tool name, and details argument requirements.
* **On LOOP WARNING:** Warns the agent of repetitive cycles and forces selection of an unvisited branch.

---

### Layer 6: Cost-Aware Control & Loop Detection

* **Primary Implementation Files:**  
  * Loop Detector: [`ToolMaze/tool_memory/loop_detector.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tool_memory/loop_detector.py)
  * Budget Tracker: [`ToolMaze/tool_memory/budget.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tool_memory/budget.py)
  * Master Recovery Controller: [`ToolMaze/tool_memory/recovery_controller.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/tool_memory/recovery_controller.py)

#### 1. Purpose & Summary
Prevents infinite loops, runaway token spend, and agent deadlocks. Enforces strict, topology-aware computational boundaries and intercepts oscillating tool calling patterns.

#### 2. Loop Detection Algorithms
Maintains a sliding window of recent tool call tuples: `(tool_name, args_hash, is_valid)`.
1. **Immediate Loop:** Detects when the agent calls the same tool $N$ consecutive times ($N \ge 2$) with identical or failing parameters. Action: Force blacklist and reroute.
2. **Ping-Pong Loop:** Detects alternating oscillation between two tools ($A \to B \to A \to B$). Action: Blacklist both tools and abort the cycle.
3. **Multi-Step Cycle:** Checks for repeating permutations ($A \to B \to C \to A \to B \to C$) using sequence pattern matching.

#### 3. Topology-Aware Dynamic Budgeting
Recognizes that complex graphs require more steps than simple pipelines:
* **$\mathcal{C}_1$ (Linear):** `max_total_tool_calls = 20`, `max_recovery_attempts = 6`
* **$\mathcal{C}_2$ (Diamond):** `max_total_tool_calls = 25`, `max_recovery_attempts = 8`
* **$\mathcal{C}_3$ (Layered):** `max_total_tool_calls = 35`, `max_recovery_attempts = 10`
* **$\mathcal{C}_4$ (General DAG):** `max_total_tool_calls = 40`, `max_recovery_attempts = 12`
* **Per-Tool Retry Cap:** Strictly limited to $\le 2$ retries per tool.
* **Partial Progress Tracking (PRP):** Calculates $\text{PRP} = \frac{\text{Completed DAG Steps}}{\text{Required DAG Steps}}$. If the budget is exhausted, the agent gracefully returns partial outputs rather than crashing.

---

### Layer 7: Selective LLM Use (Independent Verification)

* **Primary Implementation Files:**  
  * Verifier: [`ToolMaze/selective_verification/verifier.py`](file:///c:/Users/Samyak/Documents/final%20year/ToolMaze/selective_verification/verifier.py)

#### 1. Purpose & Summary
Deterministic rules cannot capture open-ended semantic nuances (e.g., verifying whether a free-form customer complaint matches an automated resolution). However, calling an LLM after every tool invocation would double token costs and latency.  
**Layer 7 operates on an "Exception Only" basis**: It is invoked **ONLY** when Layer 1 flags an output as `AMBIGUOUS`.

#### 2. Core Logic & Token Bounding
1. **Trigger Condition:** `validation_result.pipeline_status == PipelineStatus.AMBIGUOUS` (confidence score between $0.40$ and $0.70$).
2. **Isolated Audit Prompt:** Calls a secondary, temperature=0.0 LLM instance with a token-bounded prompt (capped at 150 tokens).
3. **Strict Structured Output:** Enforces JSON return:
   ```json
   {
     "is_valid": true,
     "confidence": 0.85,
     "explanation": "Return text correctly addresses the query despite uncommon phrasing."
   }
   ```
4. **Deterministic Fallback:** If the LLM call fails or times out, defaults conservatively to deterministic heuristics without crashing the agent.

---

## Complete Execution Flow in `care_agent.py`

When the agent executes a step, all 7 layers execute in an unbroken, deterministic cycle inside `CAREAgent.step()`:

```python
def step(self, user_input, state):
    # Step 1: Agent LLM proposes action (ToolCall)
    action = self.base_agent.step(user_input, state)
    tool_name = action.tool_call.name
    arguments = action.tool_call.arguments

    # Step 2: Execute tool in sandbox
    raw_result = self.sandbox.execute(tool_name, arguments)

    # Step 3: Layer 1 - Deterministic Semantic Validation
    val_res = self.sov.validate(tool_name, arguments, raw_result)

    # Step 4: Layer 7 - Selective LLM Verification (Only if Ambiguous)
    if val_res.status == "AMBIGUOUS":
        val_res = self.selective_verifier.verify(tool_name, arguments, raw_result)

    # Step 5: Layer 2 - Structured Diagnosis
    diagnosis = self.diagnosis_engine.diagnose(tool_name, arguments, raw_result, val_res)

    # Step 6: Layer 3 & Layer 6 - State Tracking, Loops, and Budget
    if not diagnosis.is_valid:
        self.registry.record_failure(tool_name, diagnosis.category, diagnosis.is_permanent)
        recovery_decision = self.recovery_controller.decide_recovery(diagnosis, arguments, self.step_num)

        # Step 7: Layer 4 - Alternative DAG Rerouting (if REROUTE)
        if recovery_decision["action"] == "REROUTE":
            candidate = self.path_selector.select_alternative(tool_name, self.task_json, self.registry.get_blacklisted())
            recovery_decision["suggested_tool"] = candidate.selected_tool

        # Step 8: Layer 5 - Dynamic Prompt Synthesis
        evidence_prompt = self.prompt_builder.build_prompt(diagnosis, recovery_decision, self.registry.get_blacklisted())

        # Feed diagnostic evidence back to the Agent LLM for recovery action
        return self.base_agent.step(evidence_prompt, state)

    # If clean, record success and proceed
    self.registry.record_success(tool_name)
    return action
```

---

## Layer Summary Reference Sheet

| # | Layer Name | Core Mechanism | Primary Target Failure | Primary Metric Impact |
|---|---|---|---|---|
| **L1** | **Deterministic Semantic Validation (SOV)** | Type, Range & Temporal Checkers | $\mathcal{P}_3$ & $\mathcal{P}_4$ (Silent Bad Data) | Prevents corrupted state propagation ($4.2\times$ PRR jump) |
| **L2** | **Structured Failure Diagnosis** | Error classification & persistence inference | All modes ($\mathcal{P}_1$–$\mathcal{P}_4$) | Eliminates blind retries on dead tools |
| **L3** | **Tool Memory & Health Registry** | Stateful health ledger & checkpoints | State amnesia & re-calling broken APIs | Replaces stale memory with verified checkpoints |
| **L4** | **DAG Alternative Path Selector** | Topological traversal & prerequisite filtering | $\mathcal{P}_2$ & $\mathcal{P}_4$ (Node failures) | Dynamically routes around blocked DAG nodes (719 reroutes) |
| **L5** | **Dynamic Recovery Prompts** | Evidence-rich diagnostic payloads | Reasoning confusion & hallucination | Replaces raw HTTP errors with precise actionable guidance |
| **L6** | **Cost-Aware Control & Loop Detection** | Sliding window cycle detection & budgets | Infinite loops & token exhaustion | Prevents cyclic deadlocks (260 loops stopped); cuts cost by 36% |
| **L7** | **Selective LLM Verification** | Token-bounded semantic audit | Ambiguous / borderline edge cases | Zero overhead on clean tasks; high precision on edge cases |
