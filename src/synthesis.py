import json
import time

from .llm import (
    ANSWER_SCHEMA,
    chat,
)


SYNTHESIS_PROMPT = """
You are the final answer agent for an Olist analytics system.

Answer the user's original question using ONLY the evidence
provided by the SQL agent, workers, and reviewer.

Do not invent numbers or facts.

Return the answer using the supplied JSON schema.

Requirements:

- "answer" must be concise and human-readable.
- "explanation" must briefly explain how the answer was determined.
- "statistics" must contain exact results supported by evidence.
- "caveats" must contain important limitations or assumptions.
- Mention sample sizes where relevant.
- Mention important filters or conditions.
- Do not expose chain-of-thought.
- If evidence is insufficient, explicitly say so.
"""


def synthesize(
    question,
    evidence,
    review_result=None,
    trace=None,
):
    """
    Produce a final structured answer from provided evidence and optional review.

    Args:
        question (str): The original user question.
        evidence (any): Evidence produced by the SQL agent or workers (list/dict).
        review_result (dict|None): Optional review output to consider.
        trace (Trace|None): Optional Trace object for instrumenting latency/content.

    Returns:
        dict: Parsed JSON object containing keys `answer`, `explanation`, `statistics`, and `caveats`.

    Raises:
        RuntimeError: If the synthesis returned empty content or invalid/missing fields.
    """

    payload = {
        "question": question,
        "evidence": evidence,
        "review": review_result,
    }

    start = time.time()

    response = chat(
        [
            {
                "role": "system",
                "content": SYNTHESIS_PROMPT,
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
        response_schema=ANSWER_SCHEMA,
    )

    elapsed = round(
        (time.time() - start) * 1000
    )

    content = response.choices[0].message.content

    if trace:

        trace.add(
            "synthesis",
            {
                "latency_ms": elapsed,
                "content": content,
            },
        )

    if not content:

        raise RuntimeError(
            "Synthesis returned empty content."
        )

    try:

        result = json.loads(content)

    except json.JSONDecodeError as exc:

        raise RuntimeError(
            "Synthesis returned invalid JSON."
        ) from exc

    required = [
        "answer",
        "explanation",
        "statistics",
        "caveats",
    ]

    for field in required:

        if field not in result:

            raise RuntimeError(
                f"Synthesis missing field: {field}"
            )

    return result