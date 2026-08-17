import json
import re

import pandas as pd

from .llm import chat


class PlainSearchBaseline:

    def __init__(self, data_dir="data/olist"):
        """
        Initialize the plain search baseline by loading sample tables into memory.

        Args:
            data_dir (str): Path to the directory containing CSV files.
        """
        self.data_dir = data_dir

        self.tables = {
            "orders": pd.read_csv(
                f"{data_dir}/olist_orders_dataset.csv"
            ),
            "order_items": pd.read_csv(
                f"{data_dir}/olist_order_items_dataset.csv"
            ),
            "products": pd.read_csv(
                f"{data_dir}/olist_products_dataset.csv"
            ),
            "reviews": pd.read_csv(
                f"{data_dir}/olist_order_reviews_dataset.csv"
            ),
            "sellers": pd.read_csv(
                f"{data_dir}/olist_sellers_dataset.csv"
            ),
        }

    def search(self, question, top_k=10):
        """
        Perform a simple term-overlap search across a small sample of each table.

        Args:
            question (str): The user's question or search query.
            top_k (int): Number of top matches to return.

        Returns:
            list: A list of match dicts with keys `table`, `row`, and `score`.
        """

        terms = set(
            re.findall(
                r"\w+",
                question.lower(),
            )
        )

        results = []

        for table_name, df in self.tables.items():

            # Convert only a sample of rows to searchable text.
            for index, row in df.head(5000).iterrows():

                text = " ".join(
                    str(value)
                    for value in row.values
                ).lower()

                score = sum(
                    1
                    for term in terms
                    if term in text
                )

                if score > 0:

                    results.append(
                        {
                            "table": table_name,
                            "row": row.to_dict(),
                            "score": score,
                        }
                    )

        results.sort(
            key=lambda x: x["score"],
            reverse=True,
        )

        return results[:top_k]

    def answer(self, question):
        """
        Produce an LLM answer using only the records returned by the baseline search.

        Args:
            question (str): The user's question.

        Returns:
            str: The assistant's textual response.
        """

        results = self.search(question)

        prompt = f"""
You are a baseline search-and-read system.

Answer the user's question using ONLY the retrieved records.

IMPORTANT:

- Do not perform SQL.
- Do not join tables.
- Do not perform calculations over the full dataset.
- Do not invent missing information.
- If the retrieved records are insufficient, say so.

Question:

{question}

Retrieved records:

{json.dumps(results, default=str, indent=2)}
"""

        response = chat(
            [
                {
                    "role": "system",
                    "content": prompt,
                },
                {
                    "role": "user",
                    "content": question,
                },
            ],
            temperature=0,
        )

        return response.choices[0].message.content