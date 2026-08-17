from .llm import chat
from .tools import (
    SCHEMA,
    SQL_TOOL,
    execute_sql,
    tool_to_json,
    extract_tables_from_sql,
    detect_sql_operations,
)
from .agent import run_sql_agent


SYSTEM = f"""
You are a single-step Olist analytics agent.

Answer the user's question using the database.

Do not decompose the question into multiple workers.
Use SQL when necessary.

Database schema:

{SCHEMA}
"""


def run_single_step(question):
    """
    Run a single-step LLM-based SQL agent that should answer the question
    without decomposition.

    Args:
        question (str): The user's question.

    Returns:
        str: The LLM assistant content (text) produced for the question.
    """

    response = chat(
        [
            {
                "role": "system",
                "content": SYSTEM,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        tools=[SQL_TOOL],
        temperature=0,
    )

    return response.choices[0].message.content