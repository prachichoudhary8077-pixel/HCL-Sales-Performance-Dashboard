# Problem Statement

## Project information

| Field | Details |
|---|---|
| Project | Sales Performance Dashboard |
| Project number | 01 |
| Student | Prachi Choudhary |
| College | ABES Engineering College, Ghaziabad |
| Branch | CSE (Data Science) |
| Year | 2nd Year |

## Background

The Sample Superstore dataset stores transaction-level order, product, customer, shipping, sales, and profit information in a CSV file. A flat file is difficult to explore consistently when a reviewer wants to compare performance across dates, regions, product categories, customer segments, and individual products.

## Problem

The project needs a reproducible way to inspect and summarize the existing transaction data without altering its source. Key metrics must respond to interactive filters, and the same underlying records must also be available for database-backed SQL analysis and downloadable detail.

## Proposed solution

Build a Python and Pandas cleaning step, load its output into a local SQLite database, document reusable SQL analyses, and present an interactive Streamlit dashboard with Plotly Express charts. Reconcile Python and SQL KPIs with calculations from the actual source dataset and test both normal and empty-filter cases.

## Scope and constraints

- Use the existing `archive/Sample - Superstore.csv`; do not generate or substitute data.
- Preserve the original dataset and retain valid transaction rows.
- Use Python, Pandas, SQLite, Streamlit, and Plotly Express.
- Keep the dashboard usable independently of the SQLite build step; its current data source remains the original CSV.
- Do not require Oracle, Power BI, or a remote database service.
