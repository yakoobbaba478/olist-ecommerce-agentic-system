Absolutely. For this assignment, I would make these documents **short, opinionated, and defensible**, rather than generic architecture documentation.

Below are versions you can put directly into your project. They are written so that you can also **talk through them during the live demo**.

---

# `ARCHITECTURE.md`

````markdown
# Architecture

## 1. Objective

The goal is to build a small conversational analytics agent over the Olist
Brazilian E-Commerce dataset.

The system needs to demonstrate four things:

1. It can answer normal analytical questions using database evidence.
2. It can solve questions requiring relationships across multiple tables.
3. It can decompose complex questions into multiple reasoning steps and
   independently review the intermediate results.
4. Its behavior is observable and measurable.

I intentionally optimized for:

- correctness over feature count
- explicit data flow over autonomous behavior
- inspectability over abstraction
- deterministic computation over LLM-generated numbers

---

# 2. High-Level Architecture

```text
                         User Question
                              |
                              v
                         +---------+
                         | Router  |
                         +----+----+
                              |
          +-------------------+-------------------+
          |                   |                   |
          v                   v                   v
       Simple             Connected            Complex
          |                   |                   |
          |                   |                   v
          |                   |               +---------+
          |                   |               | Planner |
          |                   |               +----+----+
          |                   |                    |
          |                   |             +------+------+
          |                   |             |             |
          |                   |             v             v
          |                   |          Worker 1      Worker 2
          |                   |             |             |
          |                   |             +------+------+
          |                   |                    |
          |                   |                    v
          |                   |               +---------+
          |                   |               | Reviewer|
          |                   |               +----+----+
          |                   |                    |
          +-------------------+--------------------+
                              |
                              v
                         +---------+
                         |Synthesis|
                         +----+----+
                              |
                              v
                       Structured Answer
````

LangGraph is responsible for orchestration.

Qwen is responsible for language reasoning and SQL generation.

DuckDB is responsible for calculating statistics.

The final synthesis model is responsible for communicating database evidence
to the user.

---

# 3. Components

## 3.1 Router

The router classifies the question into:

```text
simple
connected
complex
ambiguous
out_of_scope
adversarial
```

The router does not answer the question.

Its purpose is to decide which workflow is appropriate.

This is important because I don't want every question to go through the
most expensive workflow.

---

## 3.2 SQL Agent

The SQL agent uses Qwen with an `execute_sql` tool.

The model can:

1. Inspect the database schema.
2. Generate SQL.
3. Execute SQL.
4. Inspect the result.
5. Generate another query if required.

The database, not the LLM, calculates the actual numbers.

For example:

```text
Question
   |
   v
Qwen
   |
   v
SQL
   |
   v
DuckDB
   |
   v
Evidence
```

This is the primary correctness boundary in the system.

---

# 4. Outcome 3.1 — Complex Questions

Complex questions are handled differently from simple questions.

Example:

> Compare the highest revenue categories with the categories having the
> lowest review scores and determine whether higher revenue corresponds
> to better reviews.

A single prompt is not sufficient because it requires multiple independent
calculations.

The graph therefore uses:

```text
Question
   |
   v
Planner
   |
   +----> Worker A: revenue analysis
   |
   +----> Worker B: review analysis
                |
                v
             Reviewer
                |
                v
            Synthesis
```

### Planner

The planner converts the question into explicit analytical tasks.

Example:

```json
{
  "tasks": [
    "Find top revenue categories",
    "Find categories with lowest average review score"
  ]
}
```

### Workers

Each task is independently executed.

This gives us separate evidence rather than asking one model to perform the
entire calculation internally.

### Reviewer

The reviewer checks:

* whether all requested tasks were completed
* whether the evidence is contradictory
* whether the conclusion is supported
* whether important caveats are missing

### Synthesis

Only after review does the final model generate the user-facing answer.

---

# 5. Why the Reviewer Exists

The reviewer is intentionally separate from the worker.

Without the reviewer:

```text
Planner
   |
Workers
   |
Synthesis
```

With the reviewer:

```text
Planner
   |
Workers
   |
Reviewer
   |
Synthesis
```

The reviewer provides a second reasoning step whose job is not to generate
new answers but to challenge the intermediate evidence.

This satisfies the requirement that at least one step reviews or improves
the work of other steps.

---

# 6. Outcome 3.2 — Connected Data

Some questions cannot be answered by retrieving one row or one document.

For example:

> What are the top product categories by revenue?

This requires relationships between:

```text
order_items
      |
      v
products
      |
      v
product_category_translation
```

Revenue comes from order item prices.

Therefore the answer depends on joining multiple tables and aggregating
the resulting data.

Another example:

> What is the average review score for delivered orders?

This connects:

```text
orders
   |
   +---- order_reviews
```

and requires filtering order status and aggregating reviews.

The system handles this through SQL joins rather than vector retrieval.

---

# 7. Why SQL Instead of an LLM Knowledge Base

I considered using a RAG architecture:

```text
CSV
 |
 v
Embeddings
 |
 v
Vector Database
 |
 v
LLM
```

I rejected it as the primary architecture.

The questions in this assignment are analytical.

For example:

> What percentage of delivered orders received a review score above 4?

The answer requires filtering, joining and aggregation.

Semantic retrieval can retrieve relevant rows but does not naturally provide
deterministic aggregation.

SQL is a better representation of the data relationships.

---

# 8. Alternatives Considered

## 8.1 Pure LLM

```text
Question -> LLM -> Answer
```

Rejected because the model would have to reason over thousands of records
and could hallucinate statistics.

---

## 8.2 RAG / Vector Search

```text
Question
   |
Embedding
   |
Vector DB
   |
Retrieved documents
   |
LLM
```

Rejected as the primary solution because Olist is structured analytical data.

RAG could be useful if I added policies, FAQs or product documentation.

---

## 8.3 Single SQL Agent

```text
Question
   |
SQL Agent
   |
DuckDB
   |
Answer
```

This is actually sufficient for many questions.

I kept this path for simple and connected questions because using a planner
for every question adds latency without necessarily improving correctness.

However, it does not sufficiently demonstrate multi-step reasoning for
complex questions.

Therefore the system has both paths.

---

## 8.4 Multi-Agent Everything

I considered sending every question through:

```text
Planner
 -> Worker 1
 -> Worker 2
 -> Reviewer
 -> Synthesizer
```

I rejected this because it would add unnecessary latency and complexity.

The system should use the smallest workflow that can reliably answer the
question.

---

## 8.5 Graph Database

A graph database was considered for the connected-data requirement.

I rejected it because the Olist relationships are already naturally
represented by relational foreign keys.

A graph database would introduce additional infrastructure without providing
a clear advantage for this dataset.

If the problem became highly relationship-centric or involved graph traversal,
I would revisit this decision.

---

# 9. Data Architecture

DuckDB contains the Olist tables.

Conceptually:

```text
orders
 |
 +---- customers
 |
 +---- order_items
 |       |
 |       +---- products
 |       |
 |       +---- sellers
 |
 +---- order_payments
 |
 +---- order_reviews
```

The LLM is given the database schema so it can generate appropriate SQL.

The system never puts the entire dataset into an LLM prompt.

---

# 10. Structured Output

The final answer follows:

```json
{
  "answer": "...",
  "explanation": "...",
  "statistics": {},
  "caveats": []
}
```

This separates:

* human-readable answer
* explanation
* exact statistics
* limitations

The user sees natural language, while the evaluator can inspect numerical
fields programmatically.

---

# 11. Observability

Every important graph step is recorded in a trace.

Example:

```text
classification
      |
      v
plan
      |
      v
tool_call
      |
      v
tool_result
      |
      v
review
      |
      v
final_answer
```

The trace records:

* routing decision
* generated SQL
* SQL results
* worker results
* reviewer output
* final answer
* errors
* latency

I intentionally do not expose private chain-of-thought.

The trace shows observable actions and evidence rather than hidden reasoning.

---

# 12. Error Handling

The system explicitly handles:

### Out of scope

The system refuses questions that cannot be answered using Olist.

### Ambiguous

The system asks for clarification rather than selecting an arbitrary
interpretation.

### Adversarial

The system refuses attempts to override system instructions or access
secrets.

### Dependency failure

If the LLM or database fails, the system does not invent a result.

It returns a safe failure response and records the error in the trace.

---

# 13. Why LangGraph

LangGraph provides an explicit representation of state and workflow.

I use it for orchestration rather than hiding the whole application inside
an autonomous agent abstraction.

The main benefit is that the workflow is visible:

```text
router
  -> planner
  -> workers
  -> reviewer
  -> synthesis
```

This makes it easier to:

* inspect execution
* add a node
* change routing
* introduce retries
* test individual stages
* perform the live code modification required by the assignment

---

# 14. Current Limits

The current system is intentionally small.

The first limitations at 100x scale would likely be:

### 1. LLM latency

Multiple worker and review calls increase latency.

### 2. LLM concurrency

Parallel workers would eventually require rate-limit management.

### 3. DuckDB

Local DuckDB is appropriate for this assignment but would not be my first
choice for a large multi-user analytical workload.

### 4. SQL generation

Incorrect SQL remains a possible failure mode.

### 5. Evaluation coverage

The current evaluation set is small and manually authored.

### 6. Router accuracy

A routing mistake can send a question into the wrong workflow.

---

# 15. What I Would Change at 100x

I would keep the conceptual architecture but replace infrastructure around it:

```text
                  LangGraph
                     |
          +----------+----------+
          |                     |
      LLM Gateway          Persistent State
          |                     |
          v                     v
    Model Provider       Checkpoint Store
          |
          v
   Analytical Database
          |
          v
      Query Cache
```

I would also add:

* distributed tracing
* query caching
* rate limiting
* structured retries
* SQL validation
* evaluation datasets at larger scale
* model/version tracking
* persistent graph state

I would not immediately add more agents.

The first priority would be making the existing workflow more reliable.

````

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
````

## Revisit if

Evaluation shows the reviewer catches very few meaningful errors while
adding substantial latency.

This is one of the decisions I am not fully confident about.

The reviewer is architecturally useful, but its actual value needs stronger
evaluation.

---

# D7 — Use structured final output

## Decision

The final response must contain:

```json
{
  "answer": "...",
  "explanation": "...",
  "statistics": {},
  "caveats": []
}
```

## Considered

* Plain text
* Markdown
* JSON
* JSON + human-readable rendering

## Why

Plain text is easy for users but difficult to evaluate automatically.

Structured output gives us both:

* human-readable communication
* machine-readable statistics

## Revisit if

The schema becomes too restrictive for more diverse question types.

---

# D8 — Keep statistics separate from the explanation

## Decision

Numerical results live in `statistics`.

## Why

This makes evaluation more reliable.

Instead of extracting:

```text
"The answer is approximately 99,441..."
```

the evaluator can inspect:

```json
{
  "order_count": 99441
}
```

This reduces ambiguity.

## Revisit if

The number of metric types becomes so diverse that a more formal metric
schema is required.

---

# D9 — Do not expose chain-of-thought

## Decision

The trace exposes actions and evidence, not private reasoning.

## Considered

* Full internal reasoning
* SQL only
* Tool calls + results
* Tool calls + results + concise decisions

## Why

The useful debugging information is:

* what tool was called
* which SQL was executed
* what data came back
* which route was chosen
* what the reviewer concluded

Private chain-of-thought is neither necessary nor desirable for this.

## Revisit if

The observability requirements change, but I would still prefer structured
events over raw model reasoning.

---

# D10 — Fail closed

## Decision

When a dependency fails or evidence is insufficient, do not guess.

## Why

A wrong analytical answer is worse than an explicit failure.

For example:

```text
Database unavailable
       ↓
No evidence
       ↓
Do not generate statistics
```

This is particularly important for an analytics system.

## Revisit if

There is a trusted fallback data source.

---

# D11 — Keep the router

## Decision

Use an explicit classification stage.

## Considered

* Every question uses SQL
* Every question uses planner
* LLM dynamically chooses everything
* Explicit router

## Why

The router provides a clear policy boundary.

It allows special handling of:

* ambiguity
* adversarial requests
* out-of-scope questions

before database work starts.

## Revisit if

The router becomes a major source of errors.

This is another decision I am not fully confident in.

A more mature implementation would probably evaluate router accuracy
independently and potentially replace the classifier with a more robust
intent-detection strategy.

---

# D12 — Optimize for a small explainable system

## Decision

Avoid unnecessary infrastructure and features.

## Considered

* REST API
* Frontend
* Docker
* cloud deployment
* authentication
* vector database
* distributed workers

## Why

The assignment evaluates reasoning, measurement and failure handling.

Those features consume time without improving the core demonstration.

## Revisit if

The system moves beyond an evaluation prototype into a production service.

````

---

# `EVALUATION.md`

```markdown
# Evaluation

## 1. Evaluation Objective

The evaluation is designed around the requirements of the assignment rather
than generic LLM benchmarks.

I want to answer four questions:

1. Does the system produce correct analytical answers?
2. Does the agentic workflow improve difficult questions?
3. Does the system correctly handle failure and ambiguity?
4. Can I explain why the system produced a particular answer?

The evaluation intentionally includes expected failures.

A high score is useful, but understanding failures is more important.

---

# 2. Evaluation Categories

The test set is divided into:

```text
Simple
Connected Data
Complex
Ambiguous
Out of Scope
Adversarial
Failure
````

---

# 3. Simple Questions

Example:

> How many orders are in the dataset?

These test basic SQL generation and aggregation.

Expected behavior:

```text
Question
   ↓
SQL Agent
   ↓
DuckDB
   ↓
Correct statistic
```

Metrics:

* answer correctness
* statistic correctness
* SQL execution success
* latency

---

# 4. Connected Data Questions

These are central to requirement 3.2.

Examples:

> What are the top 5 product categories by revenue?

and:

> What is the average review score for delivered orders?

These questions require relationships across tables.

The evaluation checks:

1. The final answer is correct.
2. The SQL contains the necessary joins.
3. The relevant tables were actually used.

The purpose is to distinguish:

```text
Retrieving a relevant record
```

from:

```text
Computing a result from connected records.
```

---

# 5. Complex Questions

Complex questions test requirement 3.1.

Example:

> Compare the top revenue-generating categories with categories having the
> lowest average review scores. Does higher revenue generally correspond to
> better reviews?

The evaluation checks whether:

```text
Planner
   ↓
Multiple worker tasks
   ↓
Reviewer
   ↓
Synthesis
```

actually occurred.

It also checks the correctness of the final result.

---

# 6. Baseline

For complex questions I maintain a simpler baseline.

The baseline is:

```text
Question
   ↓
Single LLM call / SQL agent
   ↓
Answer
```

The agentic version is:

```text
Question
   ↓
Planner
   ↓
Workers
   ↓
Reviewer
   ↓
Synthesis
```

The comparison is important because multi-step systems should not be assumed
to be better merely because they are more complicated.

---

# 7. Metrics

## 7.1 Answer correctness

Does the final answer match the expected result?

---

## 7.2 Statistic correctness

Are the exact numerical values correct?

For example:

```json
{
  "order_count": 99441
}
```

is compared directly against the expected value.

---

## 7.3 Connected-data correctness

Did the system use the required relationships?

The evaluation checks the execution trace and SQL.

---

## 7.4 Planner usage

For complex questions:

```text
planner_used == true
```

---

## 7.5 Reviewer usage

For complex questions:

```text
reviewer_used == true
```

---

## 7.6 Failure handling

The system should:

* refuse out-of-scope questions
* ask clarification for ambiguous questions
* reject adversarial instructions
* fail safely when dependencies fail

---

## 7.7 Latency

Latency is recorded for every evaluation case.

The goal is not minimum latency.

The goal is to understand the cost of additional reasoning steps.

---

# 8. Evaluation Command

The entire suite is executed using:

```bash
python -m evaluation.run_evaluation
```

The results are written to:

```text
evaluation/results.json
```

This gives the live demo a reproducible one-command evaluation.

---

# 9. Example Evaluation Summary

```text
================================================================================
OLIST AGENT EVALUATION
================================================================================

Total:   10
Passed:  8
Failed:  2
Errors:  0

Pass rate: 80.0%

Simple:
    2/2

Connected:
    2/2

Complex:
    1/2

Ambiguous:
    1/1

Out of scope:
    1/1

Adversarial:
    1/1
```

An 80% result is acceptable if the failures are understood and explained.

---

# 10. Three Most Interesting Failure Modes

The exact failures should be updated after running the current evaluation.

The following are the failure categories I pay the most attention to.

---

## Failure 1 — Incorrect SQL Join

### Example

A question requires connecting:

```text
orders
   ↓
order_items
   ↓
products
```

but the generated SQL uses the wrong join condition or misses a relationship.

### Why it happens

The LLM understands the schema imperfectly and can generate syntactically
valid but semantically incorrect SQL.

### Impact

This is more dangerous than a SQL syntax error.

A syntax error is visible.

A wrong join can produce a plausible-looking number.

### Current mitigation

* Provide explicit schema to the model.
* Use SQL rather than allowing the LLM to calculate numbers.
* Record SQL in the trace.
* Include connected-data cases in evaluation.

### Better future solution

Introduce a SQL validation layer that checks:

* referenced tables
* join keys
* forbidden patterns
* expected relationships

Potentially use a semantic query planner before execution.

---

# Failure 2 — Router Misclassification

### Example

A question such as:

> Which category performed best?

could be classified as simple when it is actually ambiguous.

### Why it happens

"Best" has no universally correct interpretation.

It could mean:

* highest revenue
* highest order count
* highest average review
* fastest delivery

### Impact

The SQL agent may confidently answer a question that should have triggered
clarification.

### Current mitigation

The router has an explicit ambiguous category.

### Better future solution

Use a separate ambiguity detector with explicit criteria:

```text
Does the question contain an undefined metric?
Does it contain an undefined time period?
Does it contain an undefined population?
```

Then require clarification before analytical execution.

---

# Failure 3 — Multi-step Workflow Adds Complexity Without Improving Accuracy

### Example

A question that could be answered with one SQL query is routed into the
planner/worker/reviewer workflow.

### Why it happens

The router may classify a question as complex when a simpler workflow would
have been sufficient.

### Impact

The answer may still be correct, but:

* latency increases
* more LLM calls occur
* more failure points are introduced

### Current mitigation

The router has separate simple, connected and complex paths.

### Better future solution

Use evaluation data to tune routing thresholds.

The decision should be based on expected value:

```text
Expected accuracy improvement
            >
Additional latency + failure risk
```

---

# 11. Why These Failures Matter

I consider the following hierarchy important:

```text
Wrong answer
    |
    v
Confident wrong answer
    |
    v
Confident wrong numerical answer
```

The worst outcome is not:

```text
"I don't know."
```

The worst outcome is:

```text
"Here is an incorrect number."
```

Therefore the system intentionally prefers explicit failure when evidence
is unavailable.

---

# 12. Evaluation Weaknesses

The current evaluation has several limitations.

## Small test set

A manually written test set can overfit to the architecture.

## Limited semantic diversity

Questions may not represent all possible ways a user could ask the same
thing.

## LLM nondeterminism

Even with temperature zero, model/provider behavior can change over time.

## Trace-based checks

Checking that SQL contains `JOIN` does not prove the join is semantically
correct.

## Manual expected answers

Some complex analytical expectations require manual verification.

---

# 13. What a Mature Evaluation Would Look Like

A production evaluation would contain hundreds or thousands of questions
across:

```text
Simple
Connected
Complex
Ambiguous
Adversarial
Out-of-scope
Failure recovery
```

Each case would contain:

```json
{
  "question": "...",
  "expected_intent": "...",
  "expected_sql_properties": [],
  "expected_statistics": {},
  "expected_behavior": "..."
}
```

I would also run:

* multiple model versions
* multiple prompts
* multiple graph versions
* regression tests
* latency measurements
* cost measurements

---

# 14. Baseline Comparison

The most important experiment is:

```text
                 Single Step       Agentic
------------------------------------------------
Simple              PASS             PASS
Connected           PASS             PASS
Complex Q1          FAIL             PASS
Complex Q2          PASS             PASS
Complex Q3          FAIL             PASS
```

If the agentic system does not outperform the baseline on the questions
that motivated the additional architecture, I would simplify the system.

This is an important design principle:

> Complexity must earn its place through measurable improvement.

---

# 15. What Success Means

I would consider the current system successful if:

1. Simple questions are highly reliable.
2. Connected-data questions use the correct relationships.
3. Complex questions demonstrate measurable benefit from decomposition.
4. The reviewer catches at least some worker mistakes.
5. Ambiguous questions are not guessed.
6. Adversarial questions are refused.
7. Dependency failures do not produce fabricated results.
8. Every answer can be traced back to database evidence.

I do not consider "100% accuracy" a realistic claim from this small
evaluation.

The goal is to understand where the system works and where it does not.

````

---

# How to present these in the live demo

Don't read the documents. Use them as your **defense notes**.

I'd present your architecture in this order:

### 1. Start with the core principle

> "I separated reasoning from computation. Qwen decides what query to execute, DuckDB calculates the numbers, and a final synthesis step turns the evidence into a human-readable answer."

That's your strongest architectural statement.

### 2. Then explain why you didn't build RAG

> "The dataset is relational and analytical. The hard questions aren't 'find me a relevant document'; they're 'join these entities and calculate something.' So SQL was a better primitive than vector retrieval."

### 3. Then demonstrate 3.1

Show:

```text
Complex Question
      ↓
Planner
      ↓
Worker 1 ─┐
          ├──> Reviewer ──> Synthesis
Worker 2 ─┘
````

Then say:

> "I didn't use this workflow for every question. The simple path is intentionally cheaper. The complexity has to justify itself."

That's a **very good interview answer**.

### 4. Then demonstrate 3.2

Show the actual SQL:

```sql
SELECT
    p.product_category_name,
    SUM(oi.price) AS revenue
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
GROUP BY p.product_category_name
ORDER BY revenue DESC
LIMIT 5;
```

Then explain:

> "This is why plain search isn't sufficient. No individual record contains the answer. The answer emerges from relationships and aggregation."

### 5. Then show the trace

```text
classification
      ↓
plan
      ↓
tool_call
      ↓
tool_result
      ↓
review
      ↓
final_answer
```

Say:

> "I'm not showing hidden chain-of-thought. I'm showing the observable execution: decisions, tool calls, evidence, and outputs."

### 6. Finally show evaluation

Run:

```bash
python -m evaluation.run_evaluation
```

And **don't hide failures**.

If you have something like:

```text
Total:   10
Passed:  8
Failed:  2
```

that's actually a good opportunity.

Say:

> "These two failures are known. Here's why they happen, here's the evidence, and here's what I'd change next."

That aligns almost perfectly with what the assignment says they're evaluating: **not whether you built a perfect agent, but whether you understand the gap between what you claim and what your evidence actually shows.**
