import json
import os

import duckdb


DATA_DIR = "data/olist"


DB_PATH = "data/olist.duckdb"


def build_database():
    """
    Build the DuckDB database file from CSV files in `DATA_DIR`.

    Reads the CSVs listed in `csv_files` and creates corresponding
    tables in `DB_PATH`.

    Returns:
        None
    """

    con = duckdb.connect(DB_PATH)

    csv_files = {
    "customers": ("olist_customers_dataset.csv"),
    "geolocation": ("olist_geolocation_dataset.csv"),
    "order_items": ("olist_order_items_dataset.csv"),
    "payments": ("olist_order_payments_dataset.csv"),
    "reviews": ("olist_order_reviews_dataset.csv"),
    "orders": ("olist_orders_dataset.csv"),
    "products": ("olist_products_dataset.csv"),
    "sellers": ("olist_sellers_dataset.csv"),
    "category_translation": ("product_category_name_translation.csv"),
}

    for table, filename in csv_files.items():

        path = os.path.join(
            DATA_DIR,
            filename,
        )

        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Missing dataset file: {path}"
            )

        con.execute(
            f"""
            CREATE OR REPLACE TABLE {table}
            AS SELECT *
            FROM read_csv_auto(?)
            """,
            [path],
        )

    con.close()


def get_connection():

    """
    Return a new DuckDB connection to the project's database file.

    Returns:
        duckdb.DuckDBPyConnection: A new connection object.
    """

    return duckdb.connect(DB_PATH)


def execute_sql(sql: str):

    sql_clean = sql.strip().lower()

    forbidden = [
        "drop ",
        "delete ",
        "truncate ",
        "alter ",
        "update ",
        "insert ",
        "create ",
        "replace ",
        "attach ",
        "copy ",
    ]

    for keyword in forbidden:

        if keyword in sql_clean:

            raise ValueError(
                "Only read-only SQL is allowed."
            )

    con = get_connection()

    try:

        result = con.execute(sql).fetchdf()

        return result.to_dict(
            orient="records"
        )

    finally:

        con.close()


def extract_tables_from_sql(sql: str):
    """
    Extract table names referenced by FROM and JOIN clauses.

    Used only for human-readable tracing.
    """

    tables = set()

    patterns = [
        r"\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)",
        r"\bJOIN\s+([a-zA-Z_][a-zA-Z0-9_]*)",
    ]

    for pattern in patterns:

        matches = re.findall(
            pattern,
            sql,
            flags=re.IGNORECASE,
        )

        for table in matches:
            tables.add(table)

    return sorted(tables)


def detect_sql_operations(sql: str):
    """
    Detect important SQL operations for tracing.
    """

    operations = []

    checks = [
        ("JOIN", r"\bJOIN\b"),
        ("GROUP BY", r"\bGROUP\s+BY\b"),
        ("SUM", r"\bSUM\s*\("),
        ("AVG", r"\bAVG\s*\("),
        ("COUNT", r"\bCOUNT\s*\("),
        ("MIN", r"\bMIN\s*\("),
        ("MAX", r"\bMAX\s*\("),
        ("ORDER BY", r"\bORDER\s+BY\b"),
        ("LIMIT", r"\bLIMIT\b"),
        ("WHERE", r"\bWHERE\b"),
    ]

    for name, pattern in checks:

        if re.search(
            pattern,
            sql,
            flags=re.IGNORECASE,
        ):
            operations.append(name)

    return operations




SCHEMA = """
You have access to these Olist tables.

orders:
- order_id
- customer_id
- order_status
- order_purchase_timestamp
- order_approved_at
- order_delivered_carrier_date
- order_delivered_customer_date
- order_estimated_delivery_date

order_items:
- order_id
- order_item_id
- product_id
- seller_id
- shipping_limit_date
- price
- freight_value

order_payments:
- order_id
- payment_sequential
- payment_type
- payment_installments
- payment_value

order_reviews:
- review_id
- order_id
- review_score
- review_comment_title
- review_comment_message
- review_creation_date
- review_answer_timestamp

customers:
- customer_id
- customer_unique_id
- customer_zip_code_prefix
- customer_city
- customer_state

products:
- product_id
- product_category_name
- product_name_lenght
- product_description_lenght
- product_photos_qty
- product_weight_g
- product_length_cm
- product_height_cm
- product_width_cm

sellers:
- seller_id
- seller_zip_code_prefix
- seller_city
- seller_state

category_translation:
- product_category_name
- product_category_name_english

Important relationships:

orders.order_id
    -> order_items.order_id

orders.order_id
    -> order_payments.order_id

orders.order_id
    -> order_reviews.order_id

orders.customer_id
    -> customers.customer_id

order_items.product_id
    -> products.product_id

order_items.seller_id
    -> sellers.seller_id

products.product_category_name
    -> category_translation.product_category_name
"""


SQL_TOOL = {
    "type": "function",
    "function": {
        "name": "execute_sql",
        "description": (
            "Execute a read-only SQL query against "
            "the Olist DuckDB database."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": (
                        "A read-only SQL SELECT query."
                    ),
                }
            },
            "required": ["sql"],
            "additionalProperties": False,
        },
    },
}


def tool_to_json(value):

    """
    Serialize a Python value to a JSON string, using `str` for unknown types.

    Args:
        value (any): The Python value to serialize.

    Returns:
        str: JSON string.
    """

    return json.dumps(
        value,
        default=str,
    )