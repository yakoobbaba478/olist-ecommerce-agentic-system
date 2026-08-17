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