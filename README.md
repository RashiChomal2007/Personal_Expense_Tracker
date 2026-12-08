# Personal Expense Tracker and Budget Dashboard

An end-to-end personal finance analytics project built with **Python**, **Oracle SQL**, **Jupyter Notebook**, and **Power BI**. The project generates a synthetic 2025 personal expense dataset (in **INR / ₹**) with realistic data-quality flaws, cleans and logs all records, models the data in a 6-table Star Schema, computes net spending (`Total Expenses - Total Refunds`), and presents interactive KPIs and budget-monitoring dashboards.

---

## 1. Problem Statement

Managing personal expenses manually makes it difficult to track monthly spending patterns, understand which categories consume the most money, handle refunds accurately, and check whether actual spending stays within planned monthly budgets. Without automated data cleaning and structured reporting, duplicate entries, invalid dates, negative amounts, and inconsistent category names distort financial totals.

---

## 2. Project Objectives

1. **Generate & Validate Synthetic Data:** Create a reproducible 2025 INR expense and monthly budget dataset containing realistic data-quality test cases.
2. **Clean & Audit Data:** Clean the raw dataset with Python and Pandas while logging every transformation and moving invalid records to a rejection file without silent data loss.
3. **Model & Analyse in SQL:** Design a grain-safe 6-table **Star Schema** in Oracle SQL so positive refund amounts subtract cleanly via `amount_sign` and monthly budgets are never duplicated across daily transactions.
4. **Analyse & Visualise in Python & Power BI:** Compute core KPIs, save charts and an exploratory Jupyter Notebook, and build an interactive multi-page Power BI Desktop dashboard.
5. **Verify End-to-End Integrity:** Validate cleaning rules, KPI math, and Python/SQL consistency using Python's built-in `unittest` suite.

---

## 3. Tools and Technologies Used

| Category | Tools / Technologies |
| :--- | :--- |
| **Programming & Data Processing** | Python 3.13, Pandas |
| **Visualisation & Notebooks** | Matplotlib, Jupyter Notebook (`Personal_Expense_Tracker_Analysis.ipynb`) |
| **Database & Querying** | Oracle SQL (Star Schema DDL, DML, CTEs, `CASE`, and `LAG()` window queries) |
| **Business Intelligence** | Power BI Desktop, Power Query, DAX |
| **Testing** | Python built-in `unittest` (and `sqlite3` in-memory SQL dry-run checks) |
| **Documentation** | Microsoft Word (`.docx` project deliverables P1–P5), Markdown |

---

## 4. Project Folder Structure

```text
Personal_Expense_Tracker/
├── data/
│   ├── raw/
│   │   ├── expenses.csv                         # 600 raw synthetic transactions (Jan–Dec 2025)
│   │   └── monthly_budgets.csv                  # 12 planned monthly budgets (2025)
│   └── clean/
│       ├── expenses_clean.csv                   # 560 validated Expense & Refund rows
│       ├── expenses_rejected.csv                # 22 rejected rows with rejection_reason
│       ├── monthly_budgets_clean.csv            # 12 validated monthly budget rows
│       └── cleaning_log.csv                     # Step-by-step audit log (10 operations)
├── docs/
│   ├── P1_Choose_and_Define.docx                # Project definition & objectives
│   ├── P2_Synopsis.docx                         # Project synopsis
│   ├── P3_SRS.docx                              # Software Requirements Specification
│   ├── P4_Dataset_Selection.docx                # Dataset design & data-quality plan
│   └── P5_Data_Dictionary.docx                  # Schema rules & Net Spending formula
├── notebooks/
│   └── Personal_Expense_Tracker_Analysis.ipynb  # Interactive EDA notebook (2025)
├── powerbi/
│   ├── P12_Data_Model_and_DAX_Guide.md          # Power BI Star Schema & DAX setup guide
│   └── Personal_Expense_Tracker.pbix            # Power BI Desktop dashboard file
├── python/
│   ├── generate_data.py                         # Synthetic raw dataset generator (seed=42)
│   ├── clean_data.py                            # P6 Pandas data-cleaning pipeline
│   └── analyze_data.py                          # P9 KPI calculator & Matplotlib chart generator
├── reports/
│   ├── charts/
│   │   ├── 01_monthly_spending_trend.png        # Monthly gross vs. net spending chart
│   │   ├── 02_category_net_spending.png         # Category-wise net spending chart
│   │   ├── 03_payment_method_spending.png       # Payment-method-wise net spending chart
│   │   └── 04_monthly_budget_vs_spending.png    # Planned monthly budget vs. actual chart
│   ├── Budget_Monitoring.png                    # Power BI Page 2 screenshot
│   ├── Category_Payment_Analysis.png            # Power BI Page 3 screenshot
│   ├── Overview.png                             # Power BI Page 1 screenshot
│   ├── P15_Testing_Report.md                    # Automated test pass/fail report
│   └── kpis.json                                # Saved KPIs, monthly/category/payment breakdowns
├── sql/
│   ├── 01_create_schema.sql                     # Oracle Star Schema DDL (6 tables + constraints)
│   ├── 02_populate_dimensions.sql               # Loads 365 dates, 7 categories, 4 methods, 2 types
│   ├── 03_load_facts.sql                        # Loads 12 monthly budgets & 560 transactions
│   ├── 04_verify_star_schema.sql                # Row count, refund, and grain-safe budget checks
│   └── 05_analysis_queries.sql                  # 7 Oracle SQL analysis queries
├── tests/
│   ├── test_clean_data.py                       # Unit & CSV integrity tests for cleaning
│   ├── test_analyze_data.py                     # Unit & artifact tests for KPIs & charts
│   └── test_sql_consistency.py                  # Static SQL & in-memory Python/SQL parity tests
└── README.md
```

---

## 5. Dataset Description & Data-Quality Issues Handled

### Tables & Schema (`P5_Data_Dictionary.docx`)
- **`expenses.csv` (`600` raw rows $\rightarrow$ `560` clean rows):**
  - `transaction_id` (Integer, unique ID)
  - `transaction_date` (Date, Jan–Dec 2025)
  - `category` (`Food`, `Travel`, `Shopping`, `Education`, `Bills`, `Others`, `Uncategorised`)
  - `description` (Short transaction note)
  - `amount` (Positive INR amount for both expenses and refunds)
  - `payment_method` (`UPI`, `Card`, `Cash`, `Net Banking`)
  - `transaction_type` (`Expense` or `Refund`)
- **`monthly_budgets.csv` (`12` clean rows):**
  - `budget_id` (`1`–`12`), `budget_month` (`2025-01-01` to `2025-12-01`), `monthly_budget` (INR `17,000.00`–`24,500.00`).

### Data-Quality Issues Injected & Handled in `clean_data.py`
1. **Exact Duplicates (`18` rows removed):** Deduplicated while keeping the first occurrence.
2. **Inconsistent Category Text (`16` rows fixed):** Trimmed whitespace and standardised casing (e.g., `" food "`, `"BILLS"` $\rightarrow$ `"Food"`, `"Bills"`).
3. **Missing & Uncategorised Categories (`14` rows normalised; `18` total `"Uncategorised"`):** Converted `8` blank categories and `6` `"Uncategorized"` / `"Unknown"` entries to `"Uncategorised"`.
4. **Missing Descriptions (`8` rows fixed):** Replaced empty descriptions with `"No description"`.
5. **Invalid or Missing Dates (`10` rows rejected):** Moved rows with impossible/malformed/blank dates (e.g., `2025-02-30`, `15/06/2025`) to `data/clean/expenses_rejected.csv`.
6. **Invalid or Non-Positive Amounts (`12` rows rejected):** Moved negative, zero, and non-numeric/blank amounts (`-150.00`, `0.00`, `N/A`, `free`) to `expenses_rejected.csv` with explicit `rejection_reason` tags.
7. **Refunds & Month-End Dates:** Preserved `28` valid `Refund` rows as positive amounts and verified `600 raw = 18 duplicates + 560 clean + 22 rejected` with zero silent drops.

---

## 6. How to Run the Python Scripts & Tests

Run all commands from the project root directory (`Personal_Expense_Tracker/`):

1. **Install Python dependencies** (if not already installed):
   ```powershell
   pip install pandas matplotlib
   ```

2. **(Optional) Regenerate the raw synthetic dataset** (`RANDOM_SEED = 42`):
   ```powershell
   python python/generate_data.py
   ```

3. **Run the P6 data-cleaning pipeline** (creates `data/clean/` outputs):
   ```powershell
   python python/clean_data.py
   ```

4. **Run the P9 analysis & chart generator** (creates `reports/kpis.json` and 4 PNGs in `reports/charts/`):
   ```powershell
   python python/analyze_data.py
   ```

5. **Run the P15 automated test suite**:
   ```powershell
   python -m unittest discover -s tests -v
   ```
   - **Latest verified test result:** `19` passed, `0` failed (`0.426s`). See [reports/P15_Testing_Report.md](reports/P15_Testing_Report.md) for the full breakdown.

---

## 7. SQL Scripts Execution Order (Oracle SQL)

The SQL scripts in `sql/` implement a 6-table **Star Schema** (`Dim_Date`, `Dim_Category`, `Dim_Payment_Method`, `Dim_Transaction_Type`, `Fact_Transactions`, `Fact_Monthly_Budgets`) using Oracle-compatible SQL.

Execute them in the following exact order in **Oracle SQL Developer**, **Oracle SQL*Plus / SQLcl**, or **Oracle Live SQL**:

1. `sql/01_create_schema.sql` — Drops old tables safely and creates all 6 tables with primary keys, foreign keys, check constraints, and indexes.
2. `sql/02_populate_dimensions.sql` — Generates all 365 calendar dates for 2025 (`CONNECT BY LEVEL <= 365`) and inserts 7 categories, 4 payment methods, and 2 transaction types (`Expense` with `amount_sign = 1`, `Refund` with `amount_sign = -1`).
3. `sql/03_load_facts.sql` — Inserts 12 monthly budgets into `Fact_Monthly_Budgets` and 560 cleaned transactions into `Fact_Transactions`.
4. `sql/04_verify_star_schema.sql` — Checks row counts across all 6 tables, net spending math, and grain-safe monthly budget joins.
5. `sql/05_analysis_queries.sql` — Runs 7 analytical queries (overall totals, monthly trend, category spending, payment methods, monthly budget status `Within Budget` / `Exceeded`, top category per month via `DENSE_RANK()`, and month-over-month change via `LAG()`).

> **Important Note on Oracle Verification:** Live execution against an **Oracle Database** has **not yet been verified** because Oracle Database / SQL*Plus is not installed in the local development environment. So far, all SQL scripts have been verified via static inspection and an in-memory SQLite dry-run in `tests/test_sql_consistency.py`.

---

## 8. Power BI Dashboard Pages and Features

The Power BI Desktop model (`powerbi/Personal_Expense_Tracker.pbix`, documented in [powerbi/P12_Data_Model_and_DAX_Guide.md](powerbi/P12_Data_Model_and_DAX_Guide.md)) connects `Dim_Date` to both `Fact_Transactions` and `Fact_Monthly_Budgets` (`1:*` single-direction relationships) so budgets are never duplicated across daily rows, and subtracts refunds via DAX (`Net Spending = [Total Expenses] - [Total Refunds]`).

It contains **3 report pages**:

1. **Overview (`reports/Overview.png`):**
   - 4 KPI cards: `Total Expenses`, `Total Refunds`, `Net Spending`, and `Average Monthly Net Spending`.
   - `Net Spending by category_name` horizontal bar chart.
   - `MonthYear` checkbox slicer (`2025-01`–`2025-12`) and `Net Spending by MonthYear` line chart.
2. **Monthly Budget Monitoring (`reports/Budget_Monitoring.png`):**
   - 3 KPI cards: `Total Monthly Budget` (`237500`), `Remaining Budget` (`-559.24K`), and `Budget Exceeded Months` (`12`).
   - Monthly breakdown table comparing `Net Spending` vs. `Total Monthly Budget` across all 12 months.
   - Clustered column chart comparing `Net Spending` and `Total Monthly Budget` by `MonthYear`.
3. **Category & Payment Analysis (`reports/Category_Payment_Analysis.png`):**
   - `Net Spending by category_name` horizontal bar chart.
   - `MonthYear` checkbox slicer (`2025-01`–`2025-12`).
   - `Net Spending by payment_method` donut chart showing total `796.74K` and percentage shares across `UPI`, `Card`, `Cash`, and `Net Banking`.

---

## 9. Key Project Results & KPIs (2025, INR)

All figures below match [reports/kpis.json](reports/kpis.json), `sql/05_analysis_queries.sql` (in-memory check), and the Power BI dashboard:

| Metric / KPI | Value |
| :--- | :--- |
| **Total Cleaned Transactions** | `560` (`532` Expense, `28` Refund) |
| **Total Gross Expenses** | `INR 819,034.80` |
| **Total Refunds** | `INR 22,296.35` |
| **Net Spending (`Expenses - Refunds`)** | `INR 796,738.45` |
| **Average Monthly Net Spending** | `INR 66,394.87` |
| **Total Annual Planned Budget** | `INR 237,500.00` |
| **Annual Budget Variance (`Budget - Net`)** | `-INR 559,238.45` |
| **Budget-Exceeded Months** | `12 / 12` (`2025-01` through `2025-12`) |
| **Highest Spending Month** | **August 2025** (`INR 88,173.88`) |
| **Lowest Spending Month** | **April 2025** (`INR 43,190.61`) |
| **Top Spending Category** | **Shopping** (`INR 219,428.13` / `27.54%` share) |
| **Top Payment Method** | **UPI** (`283` txns, `INR 415,358.60` / `52.13%` share) |

---

## 10. Screenshots & Generated Charts

### Power BI Dashboard Pages
- **Page 1 – Overview**  
  ![Power BI Overview Page](reports/Overview.png)
- **Page 2 – Monthly Budget Monitoring**  
  ![Power BI Budget Monitoring Page](reports/Budget_Monitoring.png)
- **Page 3 – Category & Payment Analysis**  
  ![Power BI Category and Payment Analysis Page](reports/Category_Payment_Analysis.png)

### Python Matplotlib Charts (`reports/charts/`)
- **Monthly Spending Trend:** ![Monthly Spending Trend](reports/charts/01_monthly_spending_trend.png)
- **Category-Wise Net Spending:** ![Category Net Spending](reports/charts/02_category_net_spending.png)
- **Payment-Method-Wise Net Spending:** ![Payment Method Spending](reports/charts/03_payment_method_spending.png)
- **Monthly Budget vs. Actual Net Spending:** ![Monthly Budget vs Actual Spending](reports/charts/04_monthly_budget_vs_spending.png)

---

## 11. Limitations & Future Improvements

### Current Limitations
- **Synthetic Data:** Transactions and budgets are artificially generated (`seed = 42`) rather than real bank statements, and all 12 months intentionally exceed the low baseline monthly budget (`INR 17,000–24,500`) to test budget-breach alerts.
- **Oracle Live Execution Pending:** Oracle Database / SQL*Plus is not installed locally, so `sql/` scripts have been verified via static checks and an in-memory SQLite dry-run rather than live Oracle execution.
- **PL/SQL Stored Procedure Not Added Yet:** Budget-status checking (`Within Budget` / `Exceeded`) is currently implemented via SQL `CASE` and DAX measures rather than a standalone PL/SQL procedure/trigger.
- **Static CSV Refresh:** Power BI reads local CSV exports (`data/clean/`) rather than a live database connection.

### Future Improvements
1. Execute and verify all 5 scripts in a live **Oracle Database** environment (Oracle XE / SQL Developer / Live SQL) and add a **PL/SQL budget-alert procedure** to log monthly budget breaches.
2. Connect Power BI directly to the Oracle Star Schema or automate scheduled refreshes via Python + database ingestion.
3. Expand category rules or add an interactive merchant/keyword classifier to reduce `Uncategorised` entries (`4.41%` of net spending).
4. Add multi-year support and category-level budget targets in addition to overall monthly budgets.
