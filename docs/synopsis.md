# Project Synopsis

## Project details

**Sales Performance Dashboard — HCL Tech Data Analyst Project No. 01**

| Student | College | Branch / year |
|---|---|---|
| Prachi Choudhary | ABES Engineering College, Ghaziabad | CSE (Data Science), 2nd Year |

## Abstract

This project analyzes the provided Sample Superstore order-line dataset using Python and Pandas, stores a cleaned copy in SQLite, and presents interactive sales and profit analysis in Streamlit. The dashboard supports filtering by region, category, segment, order date, and search text. Plotly Express visualizations show monthly sales, regional sales, top products, category sales, and sub-category profit. SQL results are compared with Python calculations on the cleaned transactions.

## Objectives

1. Inspect the actual source file, encoding, schema, completeness, dates, and duplicate rows.
2. Produce a standardized CSV while retaining transaction rows and leaving the original CSV untouched.
3. Design a local SQLite table and execute documented, repeatable analytical queries.
4. Present filtered KPIs, charts, and exportable order-line data in the existing dashboard.
5. Test the cleaning, KPI calculations, SQL analyses, dashboard filtering, and empty-result behavior.

## Methodology

1. Profile the existing CSV before applying transformations.
2. Load with an encoding fallback, normalize date and numeric types, and record data-quality observations.
3. Preserve all transaction rows; do not remove duplicates automatically.
4. Save the cleaned CSV and create the SQLite schema with Python's built-in `sqlite3`.
5. Execute named SQL KPI and sales-breakdown queries and reconcile the principal KPIs against Pandas.
6. Exercise the Streamlit app and its filters with automated tests.

## Deliverables

The dashboard, cleaning script, cleaned dataset, SQLite setup script and database, SQL schema and queries, project documents, test suite, dependency list, and Git ignore rules are included in this workspace.
