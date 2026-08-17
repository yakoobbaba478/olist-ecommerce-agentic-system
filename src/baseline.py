import re

from .database import db
from .llm import chat


def search_records(question, limit=10):
    """
    Retrieve a set of database records relevant to `question` and ask the LLM
    to produce a textual answer based only on those records.

    Args:
        question (str): The user's question to search for.
        limit (int): Approximate number of record groups to retrieve (default 10).

    Returns:
        str: The text response produced by the LLM based on retrieved records.
    """

    words = re.findall(
        r"[a-zA-Z]{4,}",
        question.lower(),
    )

    # A deliberately simple search/read baseline.
    # It searches textual order/product/review information,
    # rather than performing relational reasoning.

    query = """
    SELECT
        o.order_id,
        o.order_status,
        o.customer_id,
        oi.product_id,
        oi.seller_id,
        oi.price,
        p.product_category_name,
        r.review_score,
        r.review_comment_message
    FROM orders o
    LEFT JOIN order_items oi
        ON o.order_id = oi.order_id
    LEFT JOIN products p
        ON oi.product_id = p.product_id
    LEFT JOIN reviews r
        ON o.order_id = r.order_id
    LIMIT ?
    """

    df = db.execute(
        query,
        [limit * 20],
    )

    text = df.to_string(
        index=False
    )

    prompt = f"""
You are a basic search-and-read baseline.

Answer the question using ONLY the retrieved records.

Do not perform complex relational calculations.

Question:
{question}

Retrieved records:
{text}
"""

    response = chat(
        [
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0,
    )

    return response.choices[0].message.content