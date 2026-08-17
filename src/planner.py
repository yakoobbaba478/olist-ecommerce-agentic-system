import json

from .llm import chat


PLANNER_PROMPT = """
You are an analytical planner for an Olist e-commerce
analytics system.

Break a complex question into independent analytical tasks.

Each task should be answerable independently using the
Olist database.

Return JSON:

{
  "tasks": [
    {
      "id": "task_1",
      "question": "..."
    },
    {
      "id": "task_2",
      "question": "..."
    }
  ]
}

Rules:

- Create 2 to 4 tasks.
- Tasks should cover different parts of the question.
- Avoid duplicate tasks.
- Make each task precise.
"""


def create_plan(question):
    """
    Use the planner LLM prompt to decompose a complex question into tasks.

    Args:
        question (str): The user's natural-language question.

    Returns:
        dict: Parsed JSON result containing a `tasks` list of task dicts.

    Raises:
        ValueError: If the planner's response does not include `tasks`.
    """

    response = chat(
        [
            {
                "role": "system",
                "content": PLANNER_PROMPT,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        temperature=0,
    )

    result = json.loads(
        response.choices[0].message.content
    )

    if "tasks" not in result:

        raise ValueError(
            "Planner did not return tasks."
        )

    return result