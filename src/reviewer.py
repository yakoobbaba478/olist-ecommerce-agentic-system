import json

from .llm import chat


REVIEW_PROMPT = """
You are a senior analytics reviewer.

Review the analytical worker results against the original
question.

Check:

1. Whether all parts of the question were answered.
2. Whether the calculations appear consistent.
3. Whether workers used appropriate evidence.
4. Whether there are contradictions.
5. Whether important caveats are missing.
6. Whether additional verification is needed.

Return JSON:

{
  "approved": true,
  "issues": [],
  "recommendations": []
}

Do not invent facts.
"""


def review(
    question,
    worker_results,
):
    """
    Review aggregated worker results against the original question.

    Args:
        question (str): The original user question.
        worker_results (list): The list of worker result dicts to review.

    Returns:
        dict: A JSON-like review containing `approved`, `issues`, and `recommendations`.
    """

    payload = {
        "question": question,
        "worker_results": worker_results,
    }

    response = chat(
        [
            {
                "role": "system",
                "content": REVIEW_PROMPT,
            },
            {
                "role": "user",
                "content": json.dumps(
                    payload,
                    default=str,
                ),
            },
        ],
        temperature=0,
    )

    return json.loads(
        response.choices[0].message.content
    )