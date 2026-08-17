# Olist Analytics Agent

This repository implements an LLM-driven analytics agent for the Olist e-commerce dataset. It composes classification, SQL-driven evidence collection, task planning, parallel workers, reviewer checks, and a final synthesis step to produce structured, evidence-backed answers.

## Project Architecture

- `src/` — Core implementation modules:
  - `agent.py` — Top-level entry point that invokes the compiled execution graph.
  - `graph.py` — State graph that wires together the nodes (classifier, sql agent, planner, workers, reviewer, synthesis, safe responses).
  - `router.py` — Classifies incoming questions into routing categories (simple, connected, complex, ambiguous, out_of_scope, adversarial).
  - `sql_agent.py` — Iterative SQL-oriented agent that issues read-only SQL tool calls and collects evidence.
  - `tools.py` — Database access helpers and small utilities (DuckDB connection, read-only SQL execution, dataset schema and SQL tool descriptor).
  - `database.py` — Lower-level DuckDB wrapper and validation helpers for queries.
  - `planner.py` — Decomposes complex questions into independent analytic tasks.
  - `workers.py` — Runs worker tasks (calls into `sql_agent`) in parallel and aggregates results.
  - `reviewer.py` — Validates worker outputs and surfaces issues/recommendations.
  - `synthesis.py` — Produces the final structured answer (answer, explanation, statistics, caveats) from evidence and review.
  - `llm.py` — Thin wrapper around the configured LLM client with response schema helper.
  - `trace.py` — Lightweight execution trace recorder used across nodes for observability.
  - `load_data.py` / `tools.build_database()` — Helpers to create the DuckDB database from CSVs in `data/`.

- Top-level runner:
  - `main.py` — Simple REPL that prompts for a question, invokes the agent, prints the answer and optionally the trace.

## Key Concepts

- Read-only SQL tool: the system exposes a safe, read-only SQL executor for factual evidence retrieval. Destructive SQL is blocked.
- Structured LLM responses: the final synthesis enforces a JSON schema (`answer`, `explanation`, `statistics`, `caveats`) to produce reliable outputs.
- Execution trace: each run records events (LLM calls, tool calls, latencies, errors) into a `Trace` object for debugging.

## Execution Flow

1. User supplies a natural-language question to `agent.answer_question(question)` (or via `main.py` REPL).
2. The graph (`graph.py`) starts: the `classify` node calls `router.classify()` to determine the question category.
3. Routing decision:
   - `simple` / `connected` → `sql` node: `sql_agent.run_sql_agent()` is run to iteratively request SQL evidence using the `execute_sql` tool.
   - `complex` → `planner` node: `planner.create_plan()` decomposes the question into 2–4 tasks; tasks are executed by `workers.run_workers()` which calls `run_sql_agent` for each task in parallel.
   - `ambiguous` / `out_of_scope` / `adversarial` → `safe_response` node: returns a pre-canned safe response.
4. If workers ran, `reviewer.review()` validates worker outputs and identifies issues or recommendations.
5. `synthesis.synthesize()` receives the assembled evidence (SQL results, worker outputs, and reviewer verdict) and produces a final structured answer following the project schema.
6. The `Trace` is finished and, if requested, printed to help inspect LLM/tool interactions and timings.

## How to run (local)

1. Ensure dependencies are installed (see `requirements.txt`).
2. Provide API/config via environment variables (`DASHSCOPE_API_KEY`, `DASHSCOPE_BASE_URL`, optionally `QWEN_MODEL`).
3. Prepare the database (one of):

```bash
# Option A: build DuckDB from CSVs
python -m src.load_data

# Option B: use prebuilt database file in `data/olist.duckdb`
```

4. Start the REPL:

```bash
python main.py
```

Type a question (or `exit`) and, when shown, optionally print the execution trace.

## Notes and Safety

- The system enforces read-only SQL and filters forbidden keywords.
- The SQL agent iteratively executes queries; errors are recorded in the trace and surfaced as evidence errors.
- The final answer must not invent database facts — synthesis validates required fields and errors if evidence is missing or malformed.

## File map (quick)

- `src/agent.py` — orchestrates a single question run.
- `src/graph.py` — compiled state graph connecting nodes.
- `src/sql_agent.py` — LLM-driven SQL tool loop.
- `src/tools.py` — DB helpers + tool descriptor exposed to the model.
- `src/synthesis.py` — final answer synthesis and schema enforcement.

---

For implementation details, see the code in `src/` (each function includes docstrings describing inputs and outputs).

## Recent updates (summary)

- Added concise docstrings across the codebase describing each function's purpose, inputs, and outputs. This improves discoverability and makes the implementation easier to inspect and test.
- Files updated with docstrings and minor refactors: `src/agent.py`, `src/baseline.py`, `src/database.py`, `src/graph.py`, `src/llm.py`, `src/planner.py`, `src/router.py`, `src/reviewer.py`, `src/synthesis.py`, `src/tools.py`, `src/sql_agent.py`, `src/load_data.py`, `src/single_step.py`, `src/search_baseline.py`, `src/trace.py`, `src/workers.py`, and `main.py`.
- The `Trace` class gained richer serialization and pretty-print helpers; traces continue to record LLM calls, tool calls, SQL statements, results, errors and timing.
- `graph.py` nodes are now documented (classifier, sql, planner, workers, reviewer, synthesis, safe_response) with clear inputs/outputs for each node.
- The SQL agent (`src/sql_agent.py`) documents its iterative tool-call loop and return structure (`agent_answer` + `tool_results`).
- `src/tools.py` documents the read-only SQL tool and helpers used by the LLM.

If you prefer the longer, tutorial-style README, see `README_old.md` for a more detailed walkthrough and example prompts.
