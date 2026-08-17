from pathlib import Path

import duckdb
import pandas as pd
import os

from .config import DATABASE_PATH

def validate_sql(sql):
    """
    Validate that a SQL string is read-only and safe to execute.

    Args:
        sql (str): The SQL statement to validate.

    Returns:
        bool: True if the SQL is allowed; raises ValueError if not.
    """

    normalized = sql.strip().lower()

    if ";" in normalized.rstrip(";"):
        raise ValueError(
            "Multiple SQL statements are not allowed."
        )

    if not (
        normalized.startswith("select")
        or normalized.startswith("with")
    ):
        raise ValueError(
            "Only SELECT/WITH queries are allowed."
        )

    forbidden = [
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "create",
        "truncate",
        "copy",
        "attach",
        "install",
        "load",
    ]

    for word in forbidden:
        if f" {word} " in f" {normalized} ":
            raise ValueError(
                f"Forbidden SQL operation: {word}"
            )

    return True
class Database:

    def __init__(self):
        Path(DATABASE_PATH).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.conn = duckdb.connect(DATABASE_PATH)
    
    def execute(
        self,
        sql: str,
        params=None,
    ):
        """
        Execute a SQL statement and return the results as a pandas DataFrame.

        Args:
            sql (str): The SQL statement to execute.
            params (list|tuple|None): Optional parameters for parameterized queries.

        Returns:
            pandas.DataFrame: The query result as a DataFrame.
        """
        if params:
            result = self.conn.execute(
                sql,
                params,
            )
        else:
            result = self.conn.execute(sql)

        return result.df()

    # def execute_readonly(
    #     self,
    #     sql: str,
    # ):
    #     sql_clean = sql.strip().lower()

    #     allowed = (
    #         sql_clean.startswith("select")
    #         or sql_clean.startswith("with")
    #     )

    #     if not allowed:
    #         raise ValueError(
    #             "Only SELECT/WITH queries are allowed."
    #         )

    #     return self.execute(sql)
    def execute_readonly(
        self,
        sql: str,
    ):
        """
        Execute a read-only SQL statement after basic safety checks.

        Args:
            sql (str): The SQL SELECT/WITH statement to execute.

        Returns:
            pandas.DataFrame: The query result as a DataFrame.

        Raises:
            TimeoutError: If the SIMULATE_DB_FAILURE env var is set.
            ValueError: If the SQL is not a SELECT/WITH statement.
        """

        if os.getenv(
            "SIMULATE_DB_FAILURE"
        ) == "1":

            raise TimeoutError(
                "Simulated database timeout"
            )

        sql_clean = sql.strip().lower()

        allowed = (
            sql_clean.startswith("select")
            or sql_clean.startswith("with")
        )

        if not allowed:
            raise ValueError(
                "Only SELECT/WITH queries are allowed."
            )

        return self.execute(sql)

    def table_exists(self, table_name):
        """
        Check whether a table exists in the connected DuckDB database.

        Args:
            table_name (str): The lower-case name of the table to check.

        Returns:
            bool: True if the table exists, False otherwise.
        """
        result = self.conn.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_name = ?
            """,
            [table_name],
        ).fetchone()

        return result[0] > 0

    def close(self):
        """
        Close the underlying DuckDB connection.

        Returns:
            None
        """
        self.conn.close()


db = Database()



#SIMULATE_DB_FAILURE=1 python main.py "How many orders are there?"