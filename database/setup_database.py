"""Create and populate the local SQLite sales database."""

import argparse
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEANED_FILE = PROJECT_ROOT / "data" / "cleaned_sales.csv"
DATABASE_FILE = PROJECT_ROOT / "database" / "sales.db"
SCHEMA_FILE = PROJECT_ROOT / "sql" / "schema.sql"
QUERIES_FILE = PROJECT_ROOT / "sql" / "queries.sql"
COLUMN_MAP = {
    "Row ID": "row_id",
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Ship Date": "ship_date",
    "Ship Mode": "ship_mode",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Segment": "segment",
    "Country": "country",
    "City": "city",
    "State": "state",
    "Postal Code": "postal_code",
    "Region": "region",
    "Product ID": "product_id",
    "Category": "category",
    "Sub-Category": "sub_category",
    "Product Name": "product_name",
    "Sales": "sales",
    "Quantity": "quantity",
    "Discount": "discount",
    "Profit": "profit",
}


def parse_named_queries(query_file=QUERIES_FILE):
    """Parse named SQL blocks from queries.sql."""
    text = Path(query_file).read_text(encoding="utf-8")
    sections = re.split(r"(?m)^--\s*query:\s*([a-z0-9_]+)\s*$", text)
    if len(sections) < 3 or len(sections) % 2 == 0:
        raise ValueError("queries.sql must contain named '-- query: name' blocks.")

    queries = {}
    for index in range(1, len(sections), 2):
        name = sections[index].strip()
        statement = sections[index + 1].strip()
        if not statement:
            raise ValueError(f"SQL query '{name}' is empty.")
        if name in queries:
            raise ValueError(f"Duplicate SQL query name: {name}")
        queries[name] = statement
    return queries


def execute_named_queries(connection, query_file=QUERIES_FILE):
    """Execute every named SQL query and return the results as DataFrames."""
    results = {}
    for name, statement in parse_named_queries(query_file).items():
        results[name] = pd.read_sql_query(statement, connection)
    return results


def initialize_database(cleaned_file=CLEANED_FILE, database_file=DATABASE_FILE):
    """Create the declared schema and load the cleaned transaction rows."""
    cleaned_file = Path(cleaned_file)
    database_file = Path(database_file)
    if not cleaned_file.is_file():
        raise FileNotFoundError(
            f"Cleaned dataset not found at {cleaned_file}. "
            "Run 'py data_cleaning.py' first."
        )

    cleaned = pd.read_csv(
        cleaned_file,
        encoding="utf-8",
        dtype={"Order ID": "string", "Postal Code": "string"},
    )
    missing_columns = sorted(set(COLUMN_MAP) - set(cleaned.columns))
    if missing_columns:
        raise ValueError(
            "The cleaned CSV is missing columns required by SQLite: "
            + ", ".join(missing_columns)
        )

    database_file.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database_file)) as connection:
        with connection:
            connection.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
            connection.execute("DELETE FROM sales")
            sql_data = cleaned.rename(columns=COLUMN_MAP)
            sql_data.to_sql("sales", connection, if_exists="append", index=False)
            loaded_rows = connection.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
            if loaded_rows != len(cleaned):
                raise RuntimeError(
                    f"SQLite loaded {loaded_rows} rows but the cleaned CSV has "
                    f"{len(cleaned)} rows."
                )

    return database_file, len(cleaned)


def validate_kpis_against_python(cleaned_file=CLEANED_FILE, database_file=DATABASE_FILE):
    """Compare SQL KPIs with independently calculated Python dataset metrics."""
    cleaned = pd.read_csv(
        cleaned_file,
        encoding="utf-8",
        dtype={"Order ID": "string"},
    )
    cleaned["Sales"] = pd.to_numeric(cleaned["Sales"], errors="coerce")
    cleaned["Profit"] = pd.to_numeric(cleaned["Profit"], errors="coerce")
    order_values = (
        cleaned.dropna(subset=["Order ID"])
        .groupby("Order ID")["Sales"]
        .sum()
    )
    python_values = {
        "total_sales": cleaned["Sales"].sum(),
        "total_profit": cleaned["Profit"].sum(),
        "unique_orders": cleaned["Order ID"].nunique(),
        "average_order_value": order_values.mean() if not order_values.empty else 0,
    }
    total_sales = float(python_values["total_sales"])
    python_values["profit_margin"] = (
        float(python_values["total_profit"]) / total_sales * 100
        if total_sales
        else 0
    )

    with closing(sqlite3.connect(database_file)) as connection:
        results = execute_named_queries(connection)

    sql_values = {
        "total_sales": results["total_sales"].loc[0, "total_sales"],
        "total_profit": results["total_profit"].loc[0, "total_profit"],
        "unique_orders": results["unique_orders"].loc[0, "unique_orders"],
        "average_order_value": results["average_order_value"].loc[
            0, "average_order_value"
        ],
        "profit_margin": results["profit_margin"].loc[
            0, "profit_margin_percent"
        ],
    }
    for name, python_value in python_values.items():
        sql_value = sql_values[name]
        if not abs(float(python_value) - float(sql_value)) < 1e-8:
            raise AssertionError(
                f"{name} mismatch: Python={python_value}, SQLite={sql_value}"
            )

    return python_values, sql_values, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cleaned-file", type=Path, default=CLEANED_FILE)
    parser.add_argument("--database-file", type=Path, default=DATABASE_FILE)
    args = parser.parse_args()

    database_file, row_count = initialize_database(
        cleaned_file=args.cleaned_file,
        database_file=args.database_file,
    )
    python_values, sql_values, results = validate_kpis_against_python(
        cleaned_file=args.cleaned_file,
        database_file=database_file,
    )
    print(f"Database created: {database_file}")
    print(f"Rows imported: {row_count:,}")
    print("Python-to-SQL KPI comparison (values match):")
    for name, python_value in python_values.items():
        suffix = "%" if name == "profit_margin" else ""
        print(
            f"  {name}: Python={python_value:,.6f}{suffix}; "
            f"SQLite={sql_values[name]:,.6f}{suffix}"
        )
    print("Executed SQL analyses:")
    for name, result in results.items():
        print(f"  {name}: {len(result):,} result row(s)")
        print(result.to_string(index=False))


if __name__ == "__main__":
    main()
