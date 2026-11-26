# Test Report

| Field | Details |
|---|---|
| Project | Sales Performance Dashboard, Project 01 |
| Student | Prachi Choudhary |
| Test runner | Python `unittest`; Streamlit `AppTest` |
| Runtime | Python 3.13.3; Pandas 3.1.0; Streamlit 1.66.1; Plotly 7.1.0 |
| Status | PASS — all 13 tests passed |

## Execution

Command:

```powershell
py -m unittest discover -s tests -v
```

Result: **Ran 13 tests in 23.911 seconds — OK.**

## Coverage and results

| Test | Result |
|---|---|
| Load source with expected encoding, schema, record count, and actual sales | PASS |
| Parse date/numeric fields, preserve rows, and report data-quality details | PASS |
| Retain missing/invalid values and exact duplicate transaction rows | PASS |
| Execute all nine named SQL analyses and verify breakdowns | PASS |
| Reconcile SQL sales, profit, order count, average order value, and margin | PASS |
| Confirm SQLite contains every source row | PASS |
| Verify rerunning database setup does not duplicate rows | PASS |
| Verify dashboard KPIs and five charts against actual CSV values | PASS |
| Verify region filter metrics against source transactions | PASS |
| Verify category and segment filters against source transactions | PASS |
| Verify date-range filter against source transactions | PASS |
| Verify product search against source transactions | PASS |
| Verify no-match search returns empty charts and zero-safe KPIs | PASS |

Streamlit's in-process `AppTest` printed a non-fatal `missing ScriptRunContext` warning; all app assertions and tests passed.
