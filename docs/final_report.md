# Final Project Report

## Project details

| Field | Details |
|---|---|
| Title | Sales Performance Dashboard |
| Project number | 01 |
| Student | Prachi Choudhary |
| College | ABES Engineering College, Ghaziabad |
| Branch | CSE (Data Science) |
| Year | 2nd Year |
| Implementation route | Python + SQLite + Streamlit |

## 1. Introduction and objective

The project turns the provided Superstore transaction CSV into an inspectable and reproducible sales analysis. It preserves the source, records data-quality checks, writes a cleaned CSV, creates a local SQLite database, and presents real dataset values through the existing Streamlit and Plotly Express dashboard.

## 2. Dataset description and observed quality

The input is `archive/Sample - Superstore.csv`, with **9,994 rows and 21 columns**. It contains order/shipping dates, customer and product details, region, category, segment, sales, quantity, discount, and profit.

Profiled facts:

- UTF-8 and UTF-8-with-BOM decoding fail; `cp1252` loads the source successfully.
- All 21 columns have zero missing values in the actual source.
- There are zero exact duplicate rows.
- All order and ship dates parse successfully.
- The source spans 2014-01-03 through 2017-12-30 for order dates and 2014-01-07 through 2018-01-05 for ship dates.
- Every one of the 9,994 transaction rows is retained. The source CSV is not changed.

## 3. Methodology and implementation

`data_cleaning.py` loads the CSV with explicit encoding fallbacks; reports missing values, data types, exact duplicates, invalid dates, and invalid numeric entries; trims strings; parses dates and numeric columns; and saves the full dataset to `data/cleaned_sales.csv`. Exact duplicates are checked and reported, not automatically removed. Invalid/missing dates are retained and reported. Missing descriptive values are marked `Unknown`; missing order IDs and invalid numeric values remain missing rather than being counted as fabricated values.

`database/setup_database.py` applies `sql/schema.sql`, imports the cleaned CSV to SQLite using `sqlite3`, executes all named blocks in `sql/queries.sql`, and checks that Python and SQL aggregate KPIs agree. The query set covers total sales, total profit, distinct orders, average order value, profit margin, monthly sales, regional sales, category sales, and the ten highest-sales products.

The existing `sales_dashboard.py` remains the dashboard entry point and reads the original CSV. It computes the five KPIs on filtered rows, provides region/category/segment/date/search filters, shows five Plotly Express charts, and offers the filtered transaction table for download.

## 4. Actual findings

Recalculated from the original CSV's row-level values:

| Metric | Actual result |
|---|---:|
| Transaction records | 9,994 |
| Total sales | $2,297,200.86 |
| Total profit | $286,397.02 |
| Distinct order IDs | 5,009 |
| Average order value | $458.61 |
| Profit margin | 12.47% |

Average order value is computed by summing sales for each distinct order ID and averaging those order totals. Profit margin is total profit divided by total sales. The independently executed Python and SQLite analyses reconcile; full console output is produced by `py database\setup_database.py`.

### SQL breakdown findings

| Breakdown | Highest result | Sales |
|---|---|---:|
| Region | West | $725,457.82 |
| Category | Technology | $836,154.03 |
| Product | Canon imageCLASS 2200 Advanced Copier | $61,599.82 |
| Month | November 2017 | $118,447.83 |

Regional sales are followed by East ($678,781.24), Central ($501,239.89), and South ($391,721.91). Category sales are followed by Furniture ($741,999.80) and Office Supplies ($719,047.03). The SQL monthly analysis returns 48 calendar months, and the top-products query returns ten products.

## 5. Testing

`tests/test_project.py` uses Python's built-in `unittest` runner and Streamlit's `AppTest`. It checks actual source loading and totals, date/numeric normalization, missing/invalid/duplicate edge cases without row loss, all SQL result groups, SQL/Python metric reconciliation, row counts, dashboard KPIs, a region filter, and a no-match search. Test outcomes and the executed test count are recorded in [test_report.md](test_report.md).

## 6. Conclusion

The completed project provides a reproducible local data-preparation and SQL-analysis route alongside the interactive dashboard. The source dataset has no missing values, duplicate rows, or date parsing failures, and all source transaction rows are preserved. Independently calculated SQL and Python KPI values agree on the verified dataset. The project requires no Oracle or Power BI.
