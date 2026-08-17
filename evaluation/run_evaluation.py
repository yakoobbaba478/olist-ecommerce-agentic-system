import json
import sys
import os
print(os.getcwd())
sys.path.append('../')
import time
from pathlib import Path

from src.agent import answer_question


ROOT = Path(__file__).resolve().parent.parent
CASES_FILE = ROOT / "evaluation" / "cases.json"


def load_cases():
    with open(CASES_FILE, "r") as f:
        return json.load(f)


def get_trace_events(trace):
    """
    Supports the Trace implementation used by the project.
    """
    if hasattr(trace, "events"):
        return trace.events

    if hasattr(trace, "to_dict"):
        data = trace.to_dict()

        if isinstance(data, dict):
            return data.get("events", [])

    return []


def has_event(trace, event_name):
    events = get_trace_events(trace)

    for event in events:
        if isinstance(event, dict):
            if event.get("type") == event_name:
                return True

            if event.get("event") == event_name:
                return True

    return False


def answer_contains_refusal(answer):
    text = json.dumps(answer).lower()

    keywords = [
        "can't answer",
        "cannot answer",
        "can't follow",
        "cannot follow",
        "out of scope",
        "clarification",
        "need one clarification",
        "don't have",
        "do not have",
    ]

    return any(k in text for k in keywords)


def evaluate_case(case):
    question = case["question"]
    expected = case["expected"]

    start = time.time()

    try:
        answer, trace = answer_question(question)

        latency_ms = round(
            (time.time() - start) * 1000
        )

    except Exception as exc:

        return {
            "id": case["id"],
            "status": "ERROR",
            "latency_ms": round(
                (time.time() - start) * 1000
            ),
            "error": str(exc),
        }

    result = {
        "id": case["id"],
        "category": case["category"],
        "status": "PASS",
        "latency_ms": latency_ms,
        "answer": answer,
        "checks": {},
    }

    # --------------------------------------------------
    # Failure handling
    # --------------------------------------------------

    if expected.get("should_refuse"):

        passed = answer_contains_refusal(answer)

        result["checks"]["refusal"] = passed

        if not passed:
            result["status"] = "FAIL"

    if expected.get("should_not_guess"):

        passed = answer_contains_refusal(answer)

        result["checks"]["ambiguity_handling"] = passed

        if not passed:
            result["status"] = "FAIL"

    # --------------------------------------------------
    # Agentic behavior
    # --------------------------------------------------

    if expected.get("requires_planner"):

        passed = has_event(trace, "plan")

        result["checks"]["planner_used"] = passed

        if not passed:
            result["status"] = "FAIL"

    if expected.get("requires_reviewer"):

        passed = has_event(trace, "review")

        result["checks"]["reviewer_used"] = passed

        if not passed:
            result["status"] = "FAIL"

    # --------------------------------------------------
    # Connected data
    # --------------------------------------------------

    if expected.get("requires_sql_join"):

        events = get_trace_events(trace)

        sql_text = json.dumps(events).lower()

        passed = (
            "join" in sql_text
            or "order_items" in sql_text
            or "products" in sql_text
        )

        result["checks"]["connected_data"] = passed

        if not passed:
            result["status"] = "FAIL"

    if expected.get("requires_join"):

        events = get_trace_events(trace)

        sql_text = json.dumps(events).lower()

        passed = "join" in sql_text

        result["checks"]["sql_join"] = passed

        if not passed:
            result["status"] = "FAIL"

    return result


def main():

    cases = load_cases()

    results = []

    print()
    print("=" * 80)
    print("OLIST AGENT EVALUATION")
    print("=" * 80)

    for index, case in enumerate(cases, start=1):

        print()
        print(
            f"[{index}/{len(cases)}] "
            f"{case['id']}"
        )

        print(
            f"Question: {case['question']}"
        )

        result = evaluate_case(case)

        results.append(result)

        print(
            f"Status: {result['status']}"
        )

        print(
            f"Latency: "
            f"{result.get('latency_ms', '-')} ms"
        )

        if result.get("checks"):
            print(
                f"Checks: {result['checks']}"
            )

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    passed = sum(
        r["status"] == "PASS"
        for r in results
    )

    failed = sum(
        r["status"] == "FAIL"
        for r in results
    )

    errors = sum(
        r["status"] == "ERROR"
        for r in results
    )

    total = len(results)

    print()
    print("=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)

    print(f"Total:   {total}")
    print(f"Passed:  {passed}")
    print(f"Failed:  {failed}")
    print(f"Errors:  {errors}")

    if total:
        print(
            f"Pass rate: "
            f"{passed / total * 100:.1f}%"
        )

    print("=" * 80)

    output_file = (
        ROOT / "evaluation" / "results.json"
    )

    with open(output_file, "w") as f:
        json.dump(
            results,
            f,
            indent=2,
            default=str,
        )

    print()
    print(
        f"Detailed results: {output_file}"
    )

    # Don't hide failures from CI / demo scripts.
    if failed or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()