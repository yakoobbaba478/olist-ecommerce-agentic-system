
---

# `DECISIONS.md`

```markdown
# Architecture Decisions

This document records the decisions that materially shaped the system.

The goal is not to claim that every decision is optimal. The goal is to
make the reasoning behind each decision explicit.

---

# D1 — Use SQL as the primary data access mechanism

## Decision

Use DuckDB + SQL instead of vector search as the primary way of answering
questions about Olist.

## Considered

- RAG
- Vector database
- Pandas-only analysis
- Graph database
- SQL

## Why

Olist is structured analytical data.

Most important questions require:

- joins
- filtering
- grouping
- aggregation
- counting
- averages
- percentages

SQL represents these operations naturally and deterministically.

## Revisit if

The system starts incorporating large amounts of unstructured information
such as:

- policies
- FAQs
- product descriptions
- support documentation

At that point I would introduce RAG alongside SQL.

---

# D2 — Use DuckDB

## Decision

Use DuckDB locally.

## Considered

- PostgreSQL
- SQLite
- Pandas
- BigQuery
- Snowflake

## Why

The assignment is local and analytical.

DuckDB provides:

- excellent analytical SQL
- easy setup
- no server
- good CSV support
- reproducible local execution

It minimizes infrastructure work.

## Revisit if

There are many concurrent users or the dataset becomes too large for a
single local analytical process.

---

# D3 — Use LangGraph for orchestration

## Decision

Use LangGraph for explicit agent workflow orchestration.

## Considered

- Custom Python orchestration
- LangChain AgentExecutor
- LangGraph
- Fully autonomous agent

## Why

The assignment explicitly requires multi-step reasoning, review and
observable execution.

LangGraph represents these steps explicitly.

That makes the workflow easier to inspect and modify.

## Revisit if

The workflow remains simple enough that LangGraph adds more complexity than
value.

---

# D4 — Keep a simple SQL path

## Decision

Simple and connected questions do not automatically go through the full
planner/worker/reviewer pipeline.

## Considered

Everything through the planner.

## Why

Not every question needs multiple agents.

For:

> How many orders are there?

A planner and reviewer provide little value.

The simpler path reduces:

- latency
- LLM calls
- failure points
- cost

## Revisit if

Evaluation shows that routing errors are causing more problems than the
additional latency of a universal workflow.

---

# D5 — Use a planner for complex questions

## Decision

Complex questions are explicitly decomposed into tasks.

## Considered

- Single LLM call
- Single SQL agent
- Planner + workers
- Fully autonomous multi-agent system

## Why

Some questions naturally contain multiple analytical subproblems.

Explicit decomposition makes the reasoning process measurable.

It also gives us independent intermediate evidence.

## Revisit if

Evaluation shows that decomposition consistently performs worse than a
single SQL agent.

---

# D6 — Add an independent reviewer

## Decision

Use a separate reviewer after worker execution.

## Considered

- No review
- Same worker reviews itself
- Final LLM reviews everything
- Independent reviewer

## Why

The assignment specifically asks for a step that reviews or improves the
work of another step.

An independent reviewer also creates a useful separation:

```text
Worker = produce evidence
Reviewer = challenge evidence
Synthesis = communicate evidence