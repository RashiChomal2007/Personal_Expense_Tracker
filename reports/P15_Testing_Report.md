# P15 – Testing Report

**Project:** Personal Expense Tracker and Budget Dashboard  
**Test Framework:** Python built-in `unittest`  
**Command Executed:** `python -m unittest discover -s tests -v`  
**Overall Result:** **19 passed, 0 failed, 0 errors** (`0.426s`)

> **Oracle Database Scope Note:** Oracle Database / SQL*Plus is not installed in this environment, so live Oracle execution was **not** tested. All SQL verification in [test_sql_consistency.py](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/tests/test_sql_consistency.py) consists of **static script checks** and an **in-memory SQLite dry-run** using the Star Schema INSERTs and the 7 queries in [05_analysis_queries.sql](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/sql/05_analysis_queries.sql).

---

## 1. Test Execution Summary

| Test File | Scope | Tests | Passed | Failed |
| :--- | :--- | :---: | :---: | :---: |
| [test_clean_data.py](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/tests/test_clean_data.py) | P6 cleaning logic & `data/clean/` CSV checks | `7` | `7` | `0` |
| [test_analyze_data.py](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/tests/test_analyze_data.py) | P9 refund/budget math, `kpis.json`, & 4 PNG charts | `3` | `3` | `0` |
| [test_sql_consistency.py](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/tests/test_sql_consistency.py) | P7/P8 static SQL checks & in-memory Python/SQL parity | `9` | `9` | `0` |
| **Total** | | **`19`** | **`19`** | **`0`** |

---

## 2. Detailed Test Case Results

### A. Data Cleaning & Dataset Integrity (`tests/test_clean_data.py`)

| Test Case | Type | What Was Verified | Result |
| :--- | :--- | :--- | :---: |
| `test_remove_exact_duplicates_and_keep_first` | Unit | Exact duplicate rows removed (`1` removed, first kept) and logged | **PASS** |
| `test_standardise_categories_and_missing_descriptions` | Unit | Whitespace/casing normalised (`" food "` $\rightarrow$ `"Food"`), missing/`"unknown"` $\rightarrow$ `"Uncategorised"`, empty descriptions $\rightarrow$ `"No description"` | **PASS** |
| `test_reject_invalid_rows_and_preserve_refunds` | Unit | Invalid dates, zero/negative/non-numeric amounts rejected with multi-reason strings; valid `Refund` kept positive; zero silent drops | **PASS** |
| `test_clean_monthly_budgets_validation_rules` | Unit | Valid budgets pass; non-first-of-month budget date raises `ValueError` | **PASS** |
| `test_cleaned_expenses_csv_quality` | Dataset Check | `expenses_clean.csv` has `560` rows, `7` columns, `0` nulls, `560` unique IDs, valid 2025 dates, `amount > 0`, `532` Expense & `28` Refund | **PASS** |
| `test_raw_clean_rejected_reconciliation` | Dataset Check | `600` raw = `18` duplicates + `560` clean + `22` rejected; all `22` rejected rows have non-empty `rejection_reason` | **PASS** |
| `test_cleaned_monthly_budgets_csv_quality` | Dataset Check | `monthly_budgets_clean.csv` has `12` rows, first-of-month 2025 dates, and `monthly_budget > 0` | **PASS** |

### B. Analysis, KPIs & Charts (`tests/test_analyze_data.py`)

| Test Case | Type | What Was Verified | Result |
| :--- | :--- | :--- | :---: |
| `test_refund_subtraction_and_no_budget_duplication` | Unit | Refunds subtract from gross expenses; monthly budgets are never multiplied across multiple transactions in the same month | **PASS** |
| `test_kpis_json_matches_live_clean_data_calculation` | Artifact Check | `reports/kpis.json` matches live `compute_breakdowns()` output (`₹819,034.80` gross, `₹22,296.35` refunds, `₹796,738.45` net, `₹66,394.87` avg, `₹237,500.00` budget, `12` exceeded months) | **PASS** |
| `test_four_chart_pngs_exist_and_valid` | Artifact Check | All 4 PNG charts in `reports/charts/` exist, are non-empty (`> 5 KB`), and start with a valid PNG header | **PASS** |

### C. SQL Static & In-Memory Consistency (`tests/test_sql_consistency.py`)

| Test Case | Type | What Was Verified | Result |
| :--- | :--- | :--- | :---: |
| `test_sql_files_exist` | Static | All 5 SQL scripts (`01` through `05`) exist and are non-empty | **PASS** |
| `test_schema_defines_six_star_schema_tables` | Static | `01_create_schema.sql` defines all 6 Star Schema tables | **PASS** |
| `test_load_facts_insert_counts` | Static | `03_load_facts.sql` contains `12` budget INSERTs and `560` transaction INSERTs | **PASS** |
| `test_all_seven_analysis_queries_parsed` | Static | All 7 analytical queries parse cleanly from `05_analysis_queries.sql` | **PASS** |
| `test_query1_totals_match_python_kpis` | In-Memory SQL | Query 1 counts, gross expenses, refunds, and net spending match `reports/kpis.json` | **PASS** |
| `test_query3_categories_match_python_kpis` | In-Memory SQL | Query 3 category net spending matches `category_breakdown` in `kpis.json` | **PASS** |
| `test_query4_payment_methods_match_python_kpis` | In-Memory SQL | Query 4 payment-method net spending matches `payment_method_breakdown` in `kpis.json` | **PASS** |
| `test_query5_monthly_budgets_not_duplicated_and_match_python` | In-Memory SQL | Query 5 sums to `₹237,500.00` (no budget duplication) and matches all 12 monthly variances & statuses | **PASS** |
| `test_query6_and_query7_top_categories_and_mom_lag` | In-Memory SQL | Query 6 top monthly categories and Query 7 `LAG()` MoM changes match `kpis.json` | **PASS** |

---

## 3. Files Verified Without Modification

- Raw & cleaned datasets in `data/raw/` and `data/clean/`
- Python scripts in `python/` (`generate_data.py`, `clean_data.py`, `analyze_data.py`)
- Oracle SQL scripts in `sql/` (`01` through `05`)
- Notebook (`notebooks/Personal_Expense_Tracker_Analysis.ipynb`), Power BI file (`powerbi/Personal_Expense_Tracker.pbix.pbix`), and dashboard screenshots (`reports/*.png.png`)
