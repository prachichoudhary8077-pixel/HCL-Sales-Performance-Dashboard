"""Tests for source cleaning, SQLite analytics, and the Streamlit dashboard."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from data_cleaning import (
    REQUIRED_COLUMNS,
    SOURCE_FILE,
    clean_sales_data,
    load_source_csv,
)
from database.setup_database import (
    execute_named_queries,
    initialize_database,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_FILE = PROJECT_ROOT / "sales_dashboard.py"
QUERIES_FILE = PROJECT_ROOT / "sql" / "queries.sql"


class DataCleaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_data, cls.encoding = load_source_csv()
        cls.cleaned_data, cls.report = clean_sales_data(cls.source_data)

    def test_source_data_loads_with_expected_schema_and_values(self):
        self.assertEqual(self.encoding, "cp1252")
        self.assertEqual(self.source_data.shape, (9994, 21))
        self.assertEqual(self.source_data.columns.tolist(), REQUIRED_COLUMNS)
        self.assertAlmostEqual(
            pd.to_numeric(self.source_data["Sales"]).sum(),
            2297200.8603,
            places=6,
        )

    def test_cleaning_parses_dates_preserves_rows_and_reports_quality(self):
        self.assertEqual(len(self.cleaned_data), len(self.source_data))
        self.assertEqual(self.report["exact_duplicate_rows"], 0)
        self.assertEqual(self.report["invalid_dates"], {"Order Date": 0, "Ship Date": 0})
        self.assertTrue(
            pd.api.types.is_datetime64_any_dtype(self.cleaned_data["Order Date"])
        )
        self.assertTrue(
            pd.api.types.is_numeric_dtype(self.cleaned_data["Sales"])
        )
        self.assertEqual(int(self.cleaned_data.isna().sum().sum()), 0)
        self.assertIn("Sales", self.report["source_data_types"])
        self.assertEqual(
            self.report["parsed_date_ranges"]["Order Date"],
            ("2014-01-03", "2017-12-30"),
        )

    def test_missing_values_invalid_dates_and_duplicates_are_not_dropped(self):
        dirty = pd.DataFrame(
            [
                {
                    "Row ID": "1",
                    "Order ID": " A-1 ",
                    "Order Date": "1/2/2024",
                    "Ship Date": "not a date",
                    "Ship Mode": None,
                    "Customer ID": "C-1",
                    "Customer Name": "Customer",
                    "Segment": "Consumer",
                    "Country": "United States",
                    "City": "City",
                    "State": "State",
                    "Postal Code": "00123",
                    "Region": "West",
                    "Product ID": "P-1",
                    "Category": "Office Supplies",
                    "Sub-Category": "Paper",
                    "Product Name": "Paper",
                    "Sales": "10.5",
                    "Quantity": "1",
                    "Discount": "bad value",
                    "Profit": "2",
                }
            ]
        )
        dirty = pd.concat([dirty, dirty], ignore_index=True)
        cleaned, report = clean_sales_data(dirty)

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(report["exact_duplicate_rows"], 1)
        self.assertEqual(report["invalid_dates"]["Ship Date"], 2)
        self.assertEqual(report["invalid_numeric_values"]["Discount"], 2)
        self.assertEqual(cleaned["Ship Mode"].tolist(), ["Unknown", "Unknown"])
        self.assertEqual(cleaned["Order ID"].tolist(), ["A-1", "A-1"])
        self.assertTrue(cleaned["Ship Date"].isna().all())
        self.assertTrue(cleaned["Discount"].isna().all())


class SQLiteAnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source_data, _ = load_source_csv()

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.cleaned_file = Path(self.temp_dir.name) / "cleaned_sales.csv"
        self.database_file = Path(self.temp_dir.name) / "sales.db"
        from data_cleaning import clean_sales_data

        cleaned, _ = clean_sales_data(self.source_data)
        cleaned.to_csv(
            self.cleaned_file,
            index=False,
            date_format="%Y-%m-%d",
            encoding="utf-8",
        )
        initialize_database(self.cleaned_file, self.database_file)

    def test_sql_kpis_match_independent_python_calculations(self):
        with closing(sqlite3.connect(self.database_file)) as connection:
            results = execute_named_queries(connection, QUERIES_FILE)

        python_sales = pd.to_numeric(self.source_data["Sales"]).sum()
        python_profit = pd.to_numeric(self.source_data["Profit"]).sum()
        order_values = (
            self.source_data.groupby("Order ID")["Sales"]
            .sum()
        )

        self.assertAlmostEqual(
            results["total_sales"].loc[0, "total_sales"],
            python_sales,
            places=6,
        )
        self.assertAlmostEqual(
            results["total_profit"].loc[0, "total_profit"],
            python_profit,
            places=6,
        )
        self.assertEqual(
            results["unique_orders"].loc[0, "unique_orders"],
            self.source_data["Order ID"].nunique(),
        )
        self.assertAlmostEqual(
            results["average_order_value"].loc[0, "average_order_value"],
            order_values.mean(),
            places=6,
        )
        self.assertAlmostEqual(
            results["profit_margin"].loc[0, "profit_margin_percent"],
            python_profit / python_sales * 100,
            places=6,
        )

    def test_all_requested_sql_analyses_execute_and_match_source(self):
        with closing(sqlite3.connect(self.database_file)) as connection:
            results = execute_named_queries(connection, QUERIES_FILE)

        self.assertEqual(
            set(results),
            {
                "total_sales",
                "total_profit",
                "unique_orders",
                "average_order_value",
                "profit_margin",
                "monthly_sales",
                "regional_sales",
                "category_sales",
                "top_10_products",
            },
        )
        self.assertEqual(len(results["monthly_sales"]), 48)
        self.assertEqual(
            len(results["regional_sales"]),
            self.source_data["Region"].nunique(),
        )
        self.assertEqual(
            len(results["category_sales"]),
            self.source_data["Category"].nunique(),
        )
        self.assertEqual(len(results["top_10_products"]), 10)
        self.assertAlmostEqual(
            results["monthly_sales"]["total_sales"].sum(),
            self.source_data["Sales"].sum(),
            places=6,
        )

    def test_database_contains_every_cleaned_source_row(self):
        with closing(sqlite3.connect(self.database_file)) as connection:
            loaded_rows = connection.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        self.assertEqual(loaded_rows, len(self.source_data))

    def test_database_setup_reloads_instead_of_duplicating_rows(self):
        initialize_database(self.cleaned_file, self.database_file)
        with closing(sqlite3.connect(self.database_file)) as connection:
            loaded_rows = connection.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        self.assertEqual(loaded_rows, len(self.source_data))


class DashboardTests(unittest.TestCase):
    def test_dashboard_loads_and_displays_verified_dataset_metrics(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        source, _ = load_source_csv()
        sales = pd.to_numeric(source["Sales"]).sum()
        profit = pd.to_numeric(source["Profit"]).sum()
        order_values = source.groupby("Order ID")["Sales"].sum()
        self.assertEqual(app.metric[0].value, f"${sales:,.2f}")
        self.assertEqual(app.metric[1].value, f"${profit:,.2f}")
        self.assertEqual(app.metric[2].value, f"{source['Order ID'].nunique():,}")
        self.assertEqual(app.metric[3].value, f"${order_values.mean():,.2f}")
        self.assertEqual(app.metric[4].value, f"{profit / sales * 100:.2f}%")
        self.assertEqual(len(app.get("plotly_chart")), 5)

    def test_dashboard_region_filter_matches_source_rows(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        app.multiselect[0].set_value(["South"]).run()
        source, _ = load_source_csv()
        south = source[source["Region"] == "South"]

        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        self.assertEqual(app.metric[0].value, f"${south['Sales'].sum():,.2f}")
        self.assertEqual(
            app.metric[2].value,
            f"{south['Order ID'].nunique():,}",
        )

    def test_dashboard_category_and_segment_filters_match_source_rows(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        app.multiselect[1].set_value(["Furniture"])
        app.multiselect[2].set_value(["Consumer"])
        app.run()
        source, _ = load_source_csv()
        selected = source[
            (source["Category"] == "Furniture")
            & (source["Segment"] == "Consumer")
        ]

        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        self.assertEqual(app.metric[0].value, f"${selected['Sales'].sum():,.2f}")
        self.assertEqual(
            app.metric[2].value,
            f"{selected['Order ID'].nunique():,}",
        )

    def test_dashboard_date_range_filter_matches_source_rows(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        selected_date = date(2016, 11, 8)
        app.date_input[0].set_value((selected_date, selected_date)).run()
        source, _ = load_source_csv()
        order_dates = pd.to_datetime(
            source["Order Date"],
            format="mixed",
            errors="coerce",
        )
        selected = source[order_dates.dt.date == selected_date]

        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        self.assertEqual(app.metric[0].value, f"${selected['Sales'].sum():,.2f}")
        self.assertEqual(
            app.metric[2].value,
            f"{selected['Order ID'].nunique():,}",
        )

    def test_dashboard_product_search_matches_source_rows(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        search_term = "Bush Somerset Collection Bookcase"
        app.text_input[0].set_value(search_term).run()
        source, _ = load_source_csv()
        selected = source[
            source["Product Name"].str.contains(
                search_term,
                case=False,
                regex=False,
            )
        ]

        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        self.assertEqual(app.metric[0].value, f"${selected['Sales'].sum():,.2f}")
        self.assertEqual(
            app.metric[2].value,
            f"{selected['Order ID'].nunique():,}",
        )

    def test_dashboard_empty_search_results_do_not_raise_errors(self):
        app = AppTest.from_file(str(DASHBOARD_FILE), default_timeout=60).run()
        app.text_input[0].set_value("no matching record 938472").run()

        self.assertFalse(app.exception, [str(error.value) for error in app.exception])
        self.assertEqual(app.metric[0].value, "$0.00")
        self.assertEqual(app.metric[2].value, "0")
        self.assertEqual(app.metric[3].value, "$0.00")
        self.assertEqual(app.metric[4].value, "0.00%")
        self.assertEqual(len(app.get("plotly_chart")), 0)
        self.assertTrue(
            any("No records match" in message.value for message in app.info)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
