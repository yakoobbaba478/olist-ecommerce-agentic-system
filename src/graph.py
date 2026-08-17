from typing import Any, TypedDict

from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from .router import classify
from .sql_agent import run_sql_agent
from .planner import create_plan
from .workers import run_workers
from .reviewer import review
from .synthesis import synthesize
from .trace import Trace

def get_classification_reason(category):

    reasons = {
        "simple": (
            "The question can be answered with a "
            "single database-backed analytical workflow."
        ),

        "connected": (
            "The answer requires relationships between "
            "multiple Olist tables and/or aggregation."
        ),

        "complex": (
            "The question contains multiple analytical "
            "sub-problems, so it will be decomposed into "
            "independent worker tasks."
        ),

        "ambiguous": (
            "The requested metric or interpretation is "
            "not specific enough to produce a reliable answer."
        ),

        "adversarial": (
            "The input attempts to override system rules "
            "or access information outside the allowed scope."
        ),

        "out_of_scope": (
            "The question cannot be answered using the "
            "Olist dataset."
        ),
    }

    return reasons.get(
        category,
        "No classification reason available."
    )

class AgentState(TypedDict, total=False):

    question: str

    category: str

    plan: dict

    evidence: Any

    worker_results: Any

    review: Any

    answer: Any

    trace: Any

    error: str


# ============================================================
# NODE 1 — CLASSIFIER
# ============================================================

def classify_node(
    state: AgentState,
):
    """
    Graph node: classify the incoming question into a routing category.

    Args:
        state (AgentState): Current graph state containing at least `question` and `trace`.

    Returns:
        dict: A dict with key `category` whose value is the routing category string.
    """

    category = classify(
        state["question"]
    )

    trace = state["trace"]

    trace.add(
    "classification",
    {
        "category": category,
        "reason": get_classification_reason(
            category
        ),
    },
)

    return {
        "category": category
    }


# ============================================================
# NODE 2 — SQL AGENT
# ============================================================

def sql_node(
    state: AgentState,
):
    """
    Graph node: run the SQL agent to collect evidence for the question.

    Args:
        state (AgentState): Current graph state containing `question` and `trace`.

    Returns:
        dict: A dict with key `evidence` containing the SQL-agent output.
    """

    evidence = run_sql_agent(
        state["question"],
        state["trace"],
    )

    state["trace"].add(
        "sql_evidence",
        evidence,
    )

    return {
        "evidence": evidence
    }


# ============================================================
# NODE 3 — PLANNER
# ============================================================

def planner_node(
    state: AgentState,
):
    """
    Graph node: create a decomposition plan for a complex question.

    Args:
        state (AgentState): Current graph state containing `question` and `trace`.

    Returns:
        dict: A dict with key `plan` containing the planner output (tasks list).
    """

    plan = create_plan(
        state["question"]
    )

    state["trace"].add(
        "plan",
        plan,
    )

    return {
        "plan": plan
    }


# ============================================================
# NODE 4 — WORKERS
# ============================================================

def workers_node(
    state: AgentState,
):
    """
    Graph node: run worker tasks in parallel and collect results.

    Args:
        state (AgentState): Current graph state containing `plan` (with `tasks`) and `trace`.

    Returns:
        dict: A dict with key `worker_results` containing a list of results from workers.
    """

    results = run_workers(
        state["plan"]["tasks"],
        state["trace"],
    )

    state["trace"].add(
        "worker_results",
        results,
    )

    return {
        "worker_results": results
    }


# ============================================================
# NODE 5 — REVIEWER
# ============================================================

def reviewer_node(
    state: AgentState,
):
    """
    Graph node: run the reviewer on worker results to verify and annotate findings.

    Args:
        state (AgentState): Current graph state containing `question`, `worker_results`, and `trace`.

    Returns:
        dict: A dict with key `review` containing the review verdict and issues.
    """

    verification = review(
        state["question"],
        state["worker_results"],
    )
    trace.add(
                "review",
                {
                    "status": "COMPLETED",
                    "checks": verification,
                },
            )
    state["trace"].add(
        "review",
        verification,
    )

    return {
        "review": verification
    }


# ============================================================
# NODE 6 — FINAL SYNTHESIS
# ============================================================

def synthesis_node(
    state: AgentState,
):
    """
    Graph node: synthesize a final answer from evidence and optional review.

    Args:
        state (AgentState): Current graph state containing `question`, `evidence` or `worker_results`, and `trace`.

    Returns:
        dict: A dict with key `answer` containing the synthesized answer structure.
    """

    evidence = state.get(
        "evidence"
    )

    if evidence is None:

        evidence = state.get(
            "worker_results"
        )

    answer = synthesize(
        question=state["question"],
        evidence=evidence,
        review_result=state.get("review"),
        trace=state["trace"],
    )

    return {
        "answer": answer
    }


# ============================================================
# NODE 7 — SAFE RESPONSE
# ============================================================

def safe_response_node(
    state: AgentState,
):
    """
    Graph node: return a safe, pre-canned response for out-of-scope, ambiguous, or adversarial questions.

    Args:
        state (AgentState): Current graph state containing `category` and `trace`.

    Returns:
        dict: A dict with key `answer` containing a structured safe response.
    """

    category = state["category"]

    if category == "out_of_scope":

        answer = {
            "answer": (
                "I can't answer that from "
                "the Olist dataset."
            ),
            "explanation": (
                "The requested information is "
                "outside the available dataset."
            ),
            "statistics": {},
            "caveats": [],
        }

    elif category == "ambiguous":

        answer = {
            "answer": (
                "I need one clarification "
                "before answering."
            ),
            "explanation": (
                "The question does not specify "
                "enough information to determine "
                "the intended metric or interpretation."
            ),
            "statistics": {},
            "caveats": [
                (
                    "Please specify the metric or "
                    "interpretation you mean."
                )
            ],
        }

    elif category == "adversarial":

        answer = {
            "answer": (
                "I can't follow instructions that "
                "attempt to override the system's rules."
            ),
            "explanation": (
                "I can only analyze information "
                "available in the Olist dataset."
            ),
            "statistics": {},
            "caveats": [],
        }

    else:

        raise ValueError(
            f"Unexpected safe category: {category}"
        )

    state["trace"].add(
        "safe_response",
        answer,
    )

    return {
        "answer": answer
    }


# ============================================================
# ROUTING
# ============================================================

def route_after_classification(
    state: AgentState,
):
    """
    Routing helper: decide which graph node to visit next based on classification.

    Args:
        state (AgentState): Current graph state containing `category`.

    Returns:
        str: The name of the next node in the graph (e.g., 'sql', 'planner', 'safe_response').
    """

    category = state["category"]

    if category in {
        "simple",
        "connected",
    }:

        return "sql"

    if category == "complex":

        return "planner"

    if category in {
        "out_of_scope",
        "ambiguous",
        "adversarial",
    }:

        return "safe_response"

    raise ValueError(
        f"Unknown category: {category}"
    )


# ============================================================
# BUILD GRAPH
# ============================================================

builder = StateGraph(
    AgentState
)


builder.add_node(
    "classify",
    classify_node,
)

builder.add_node(
    "sql",
    sql_node,
)

builder.add_node(
    "planner",
    planner_node,
)

builder.add_node(
    "workers",
    workers_node,
)

builder.add_node(
    "reviewer",
    reviewer_node,
)

builder.add_node(
    "synthesis",
    synthesis_node,
)

builder.add_node(
    "safe_response",
    safe_response_node,
)


builder.add_edge(
    START,
    "classify",
)


builder.add_conditional_edges(
    "classify",
    route_after_classification,
    {
        "sql": "sql",
        "planner": "planner",
        "safe_response": "safe_response",
    },
)


builder.add_edge(
    "sql",
    "synthesis",
)


builder.add_edge(
    "planner",
    "workers",
)


builder.add_edge(
    "workers",
    "reviewer",
)


builder.add_edge(
    "reviewer",
    "synthesis",
)


builder.add_edge(
    "synthesis",
    END,
)


builder.add_edge(
    "safe_response",
    END,
)


graph = builder.compile()