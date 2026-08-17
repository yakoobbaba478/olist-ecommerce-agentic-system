from .graph import graph
from .trace import Trace

def build_evidence_summary(trace):

    tables = set()
    sql_operations = []
    database_calls = 0

    for step in trace.steps:

        if step["type"] == "tool_call":

            database_calls += 1

            data = step["data"]

            for table in data.get(
                "tables",
                [],
            ):
                tables.add(table)

            for operation in data.get(
                "operation",
                [],
            ):
                if operation not in sql_operations:
                    sql_operations.append(
                        operation
                    )

    return {
        "database_calls": database_calls,
        "tables_used": sorted(tables),
        "operations": sql_operations,
        "evidence_source": "Olist database",
        "status": (
            "Database evidence collected"
            if database_calls
            else "No database evidence collected"
        ),
    }

def answer_question(question):
    """
    Answer a user question using the compiled agent graph.

    Args:
        question (str): The user's natural-language question.

    Returns:
        tuple: (answer, trace) where `answer` is a dict-like
        structured response (answer/explanation/statistics/caveats)
        and `trace` is a `Trace` object recording execution events.
    """

    trace = Trace(question)

    try:

        result = graph.invoke(
            {
                "question": question,
                "trace": trace,
            }
        )

        answer = result["answer"]
        trace.add(
            "evidence",
            build_evidence_summary(trace),
        )
        trace.finish(answer)

        return answer, trace

    except Exception as exc:

        trace.add(
            "system_error",
            {
                "error": str(exc),
                "error_type": type(exc).__name__,
            },
        )

        answer = {
            "answer": (
                "I couldn't complete the analysis "
                "because one of my dependencies failed."
            ),
            "explanation": (
                "The system encountered an error and "
                "did not guess the result."
            ),
            "statistics": {},
            "caveats": [
                "Please retry the question."
            ],
        }

        trace.finish(answer)

        return answer, trace