# Software Requirements Specification

## 1. Purpose

Specify the behavior and constraints for the Sales Performance Dashboard project, including source-data cleaning, local SQL analysis, visual reporting, and verification.

## 2. Product context and architecture

```text
archive/Sample - Superstore.csv
       ├──> sales_dashboard.py ──> Streamlit filters / KPIs / Plotly charts / CSV download
       └──> data_cleaning.py ────> data/cleaned_sales.csv
                                      └──> database/setup_database.py
                                               ├──> sql/schema.sql
                                               └──> sql/queries.sql
                                                       └──> database/sales.db
```

The dashboard reads the original CSV using its own encoding fallback. The cleaning and SQLite pipeline produces reproducible analysis artifacts. No Oracle, Power BI, external database, or generated sample data is required.

## 3. Dataset

The provided source is `archive/Sample - Superstore.csv`, a 9,994-row, 21-column transaction-level dataset. Fields include order and shipping dates, order/customer/product identifiers, customer segment, geographic attributes, category and sub-category, sales, quantity, discount, and profit. The source was successfully read with `cp1252`; it is not valid UTF-8. Full profiling results are in [final_report.md](final_report.md).

## 4. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Read the existing Superstore CSV without modifying it. |
| FR-02 | Detect supported CSV text encodings and report required-column or parsing errors. |
| FR-03 | Inspect missing values, data types, exact duplicate rows, numeric values, and order/shipping dates. |
| FR-04 | Save all input transaction rows and source columns as `data/cleaned_sales.csv`; standardize valid dates and numeric fields without fabricating values. |
| FR-05 | Create `database/sales.db` using Python's built-in `sqlite3` and load cleaned data into a typed `sales` table. |
| FR-06 | Execute SQL for total sales, total profit, unique orders, average order value, profit margin, monthly sales, regional sales, category sales, and top ten products. |
| FR-07 | Show total sales, total profit, unique orders, average order value, and profit margin in the dashboard. |
| FR-08 | Filter dashboard results by region, category, segment, order-date range, and free-text search. |
| FR-09 | Display monthly sales, region sales, ten leading products, category sales, and sub-category profit charts. |
| FR-10 | Display a filtered transaction table and allow CSV download. |
| FR-11 | Handle empty search/filter results and avoid division-by-zero errors. |
| FR-12 | Verify Python KPI results against SQL aggregates and test dashboard filters. |

### Metric definitions

- **Total sales:** sum of sales on the selected transaction lines.
- **Total profit:** sum of profit on the selected transaction lines.
- **Unique orders:** distinct non-missing order IDs.
- **Average order value:** sum sales per order ID, then average the resulting order totals.
- **Profit margin:** total profit divided by total sales, multiplied by 100; zero when total sales are zero.

## 5. Non-functional requirements

- **Data integrity:** Do not write to or replace the original CSV. Do not silently drop valid transactions or deduplicate records without a documented business rule.
- **Reproducibility:** Cleaning, database creation, SQL, and tests run locally with documented commands.
- **Usability:** Provide clear filter labels, readable KPIs and charts, and exportable filtered records.
- **Robustness:** Handle supported text encodings, unparsable dates, missing values, and empty filter results explicitly.
- **Portability:** Use Python and ordinary local filesystem paths; SQLite is embedded and requires no database server.
- **Maintainability:** Keep schema, queries, setup code, documentation, and tests in separate named files.

## 6. Data-cleaning policy

Trim whitespace, parse dates using mixed-format parsing, convert numeric fields with invalid values retained as missing, and represent missing descriptive text as `Unknown` while leaving a missing order ID missing. Report source and cleaned data types and parsed date ranges. Count exact duplicate rows, but retain them rather than assuming repeated lines are erroneous. Retain rows with invalid or missing dates and report the issue instead of discarding transaction data.

## 7. Interface and execution

The main interface is `sales_dashboard.py`. Run it with `py -m streamlit run sales_dashboard.py`. The data preparation sequence is `py data_cleaning.py` followed by `py database\setup_database.py`; rerunning database setup reloads rather than duplicates the transaction rows.

## 8. Acceptance criteria

1. The source file remains unchanged and all 9,994 source rows flow into the cleaned output and SQLite table.
2. Python and SQL total sales, profit, order count, and average order value reconcile with tolerance below `1e-8` for the generated dataset.
3. All nine named SQL analyses execute.
4. Dashboard KPI values agree with the source; region and text/date filters update results; no-match search returns zero-valued KPIs without chart exceptions.
5. The automated test suite passes.
