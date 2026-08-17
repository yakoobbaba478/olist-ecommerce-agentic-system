import json
import time

from .llm import chat
from .tools import (
    SCHEMA,
    SQL_TOOL,
    execute_sql,
    tool_to_json,
    extract_tables_from_sql,
    detect_sql_operations,
)


SQL_SYSTEM = f"""
You are the Olist Analytics Agent.

Your job is to answer questions using the Olist database.

{SCHEMA}

RULES:

1. Never invent database facts.
2. Use execute_sql for factual answers.
3. Do not answer from your own knowledge.
4. You may use multiple SQL queries when necessary.
5. Prefer SQL aggregation over guessing.
6. Make sure calculations are performed correctly.
7. If the data does not support the requested answer,
   say so.
8. Never execute destructive SQL.
9. Your job is to collect reliable database evidence.
10. Do not produce the final polished answer.
"""


def run_sql_agent(
    question,
    trace=None,
):
    """
    Run the SQL-oriented LLM agent that iteratively issues tool calls (SQL queries)
    and collects evidence until it either returns an agent answer or exhausts
    the maximum iterations.

    Args:
        question (str): The user's question to answer using SQL tools.
        trace (Trace|None): Optional Trace object to record LLM/tool interactions.

    Returns:
        dict: A structure containing `agent_answer` (if returned) and `tool_results`,
        where `tool_results` is a list of executed SQL/evidence pairs.

    Raises:
        RuntimeError: If the agent exceeds the maximum iteration count.
    """

    messages = [
        {
            "role": "system",
            "content": SQL_SYSTEM,
        },
        {
            "role": "user",
            "content": question,
        },
    ]

    tool_results = []

    for iteration in range(8):

        start = time.time()

        response = chat(
            messages,
            tools=[SQL_TOOL],
            temperature=0,
        )

        elapsed = round(
            (time.time() - start) * 1000
        )

        message = response.choices[0].message

        if trace:

            trace.add(
                "sql_llm_call",
                {
                    "iteration": iteration,
                    "latency_ms": elapsed,
                    "content": message.content,
                    "tool_calls": [
                        {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        }
                        for tc in (
                            message.tool_calls or []
                        )
                    ],
                },
            )

        if not message.tool_calls:

            return {
                "agent_answer": message.content,
                "tool_results": tool_results,
            }

        messages.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    tc.model_dump()
                    for tc in message.tool_calls
                ],
            }
        )

        for tool_call in message.tool_calls:

            name = tool_call.function.name

            if name != "execute_sql":

                raise ValueError(
                    f"Unknown tool: {name}"
                )

            arguments = json.loads(
                tool_call.function.arguments
            )

            sql = arguments["sql"]

            try:

                result = execute_sql(sql)

            except Exception as exc:

                result = {
                    "error": str(exc)
                }

                if trace:

                    trace.add(
                        "tool_error",
                        {
                            "sql": sql,
                            "error": str(exc),
                        },
                    )

            evidence = {
                "sql": sql,
                "result": result,
            }

            tool_results.append(
                evidence
            )

            if trace:

                trace.add(
                    "sql_tool_call",
                    evidence,
                )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_to_json(result),
                }
            )

    raise RuntimeError(
        "Maximum SQL-agent iterations exceeded."
    )