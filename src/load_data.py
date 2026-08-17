from pathlib import Path

import duckdb


DATA_DIR = Path("data/olist")
DB_PATH = "data/olist.duckdb"


FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}


def main():
    """
    Load CSV dataset files into the DuckDB database at `DB_PATH`.

    The function creates the `data/olist` directory (if missing),
    reads each CSV listed in `FILES`, creates tables and prints counts.

    Returns:
        None
    """
    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    conn = duckdb.connect(DB_PATH)

    for table, filename in FILES.items():

        path = DATA_DIR / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Missing dataset file: {path}"
            )

        print(f"Loading {filename}...")

        conn.execute(
            f"""
            CREATE OR REPLACE TABLE {table} AS
            SELECT *
            FROM read_csv_auto(
                '{path.as_posix()}',
                header=True,
                ignore_errors=False
            )
            """
        )

        count = conn.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        print(
            f"  {table}: {count:,} rows"
        )

    conn.close()

    print("\nDatabase created:")
    print(DB_PATH)


if __name__ == "__main__":
    main()