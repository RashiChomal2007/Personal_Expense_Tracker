-- =============================================================================
-- P7 Data Modelling: Star Schema Load & Integrity Verification (Oracle SQL)
-- Project: Personal Expense Tracker and Budget Dashboard
--
-- Verifies:
--   1. Expected row counts across all 6 Star Schema tables
--   2. Positive refund amounts and Net Spending using Dim_Transaction_Type.amount_sign
--   3. Monthly Budget vs. Net Spending without budget duplication (grain-safe join)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Verify row counts in all 6 tables
-- Expected: Dim_Date=365, Dim_Category=7, Dim_Payment_Method=4,
--           Dim_Transaction_Type=2, Fact_Transactions=560, Fact_Monthly_Budgets=12
-- -----------------------------------------------------------------------------
SELECT 'Dim_Date'             AS table_name, COUNT(*) AS row_count FROM Dim_Date
UNION ALL
SELECT 'Dim_Category'         AS table_name, COUNT(*) AS row_count FROM Dim_Category
UNION ALL
SELECT 'Dim_Payment_Method'   AS table_name, COUNT(*) AS row_count FROM Dim_Payment_Method
UNION ALL
SELECT 'Dim_Transaction_Type' AS table_name, COUNT(*) AS row_count FROM Dim_Transaction_Type
UNION ALL
SELECT 'Fact_Transactions'    AS table_name, COUNT(*) AS row_count FROM Fact_Transactions
UNION ALL
SELECT 'Fact_Monthly_Budgets' AS table_name, COUNT(*) AS row_count FROM Fact_Monthly_Budgets;

-- -----------------------------------------------------------------------------
-- 2. Verify refund preservation and Net Spending formula
-- Net Spending = SUM(amount * amount_sign) = Total Expenses - Total Refunds
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN 1 ELSE 0 END) AS expense_count,
    SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN 1 ELSE 0 END) AS refund_count,
    SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END) AS total_expenses_inr,
    SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END) AS total_refunds_inr,
    SUM(ft.amount * tt.amount_sign) AS net_spending_inr
FROM Fact_Transactions ft
JOIN Dim_Transaction_Type tt
  ON ft.transaction_type_id = tt.transaction_type_id;

-- -----------------------------------------------------------------------------
-- 3. Grain-safe Monthly Budget vs. Net Spending check (prevents budget duplication)
-- Aggregates daily Fact_Transactions to month grain FIRST inside a CTE,
-- then joins 1-to-1 by month_year to Fact_Monthly_Budgets.
-- -----------------------------------------------------------------------------
WITH monthly_spending AS (
    SELECT
        dd.month_year,
        dd.month_number,
        dd.month_name,
        SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END) AS total_expenses,
        SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END) AS total_refunds,
        SUM(ft.amount * tt.amount_sign) AS net_spending
    FROM Fact_Transactions ft
    JOIN Dim_Date dd
      ON ft.date_key = dd.date_key
    JOIN Dim_Transaction_Type tt
      ON ft.transaction_type_id = tt.transaction_type_id
    GROUP BY dd.month_year, dd.month_number, dd.month_name
),
monthly_budgets AS (
    SELECT
        dd.month_year,
        fmb.monthly_budget
    FROM Fact_Monthly_Budgets fmb
    JOIN Dim_Date dd
      ON fmb.date_key = dd.date_key
)
SELECT
    ms.month_year,
    ms.month_name,
    mb.monthly_budget,
    ms.total_expenses,
    ms.total_refunds,
    ms.net_spending,
    (mb.monthly_budget - ms.net_spending) AS budget_variance
FROM monthly_spending ms
JOIN monthly_budgets mb
  ON ms.month_year = mb.month_year
ORDER BY ms.month_number;
