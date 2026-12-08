-- =============================================================================
-- P8 SQL Analysis: Analytical Queries for Personal Expense Tracker (Oracle SQL)
-- Project: Personal Expense Tracker and Budget Dashboard
--
-- Queries included:
--   1. Total expenses, total refunds, and net spending
--   2. Monthly spending trend
--   3. Category-wise spending
--   4. Payment-method-wise spending
--   5. Monthly budget vs. net spending (remaining budget & status)
--   6. Highest spending category for each month
--   7. Month-over-month (MoM) spending change using LAG()
--
-- Rules followed:
--   - Positive amounts are preserved, and Dim_Transaction_Type.amount_sign (+1 / -1)
--     is used to compute Net Spending = Total Expenses - Total Refunds.
--   - Fact_Monthly_Budgets is never joined directly to daily Fact_Transactions
--     rows, preventing budget duplication.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Query 1: Total expenses, total refunds, and net spending
-- Computes overall transaction counts and INR totals across 2025.
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_transactions,
    SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN 1 ELSE 0 END) AS expense_count,
    SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN 1 ELSE 0 END) AS refund_count,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END), 2) AS total_refunds,
    ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending
FROM Fact_Transactions ft
JOIN Dim_Transaction_Type tt
  ON ft.transaction_type_id = tt.transaction_type_id;

-- -----------------------------------------------------------------------------
-- Query 2: Monthly spending trend
-- Aggregates transactions by calendar month in chronological order.
-- -----------------------------------------------------------------------------
SELECT
    dd.year AS budget_year,
    dd.month_number,
    dd.month_year,
    dd.month_name,
    COUNT(*) AS transaction_count,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END), 2) AS total_refunds,
    ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending
FROM Fact_Transactions ft
JOIN Dim_Date dd
  ON ft.date_key = dd.date_key
JOIN Dim_Transaction_Type tt
  ON ft.transaction_type_id = tt.transaction_type_id
GROUP BY
    dd.year,
    dd.month_number,
    dd.month_year,
    dd.month_name
ORDER BY
    dd.month_number;

-- -----------------------------------------------------------------------------
-- Query 3: Category-wise spending
-- Shows gross expenses, refunds, net spending, and share (%) per category.
-- -----------------------------------------------------------------------------
SELECT
    dc.category_name,
    COUNT(*) AS transaction_count,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END), 2) AS total_refunds,
    ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending,
    ROUND(
        SUM(ft.amount * tt.amount_sign) * 100.0
        / NULLIF(SUM(SUM(ft.amount * tt.amount_sign)) OVER (), 0),
        2
    ) AS net_spending_pct
FROM Fact_Transactions ft
JOIN Dim_Category dc
  ON ft.category_id = dc.category_id
JOIN Dim_Transaction_Type tt
  ON ft.transaction_type_id = tt.transaction_type_id
GROUP BY
    dc.category_name
ORDER BY
    net_spending DESC;

-- -----------------------------------------------------------------------------
-- Query 4: Payment-method-wise spending
-- Summarises spending and percentage share across UPI, Card, Cash, Net Banking.
-- -----------------------------------------------------------------------------
SELECT
    dpm.payment_method_name,
    COUNT(*) AS transaction_count,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END), 2) AS total_expenses,
    ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END), 2) AS total_refunds,
    ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending,
    ROUND(
        SUM(ft.amount * tt.amount_sign) * 100.0
        / NULLIF(SUM(SUM(ft.amount * tt.amount_sign)) OVER (), 0),
        2
    ) AS net_spending_pct
FROM Fact_Transactions ft
JOIN Dim_Payment_Method dpm
  ON ft.payment_method_id = dpm.payment_method_id
JOIN Dim_Transaction_Type tt
  ON ft.transaction_type_id = tt.transaction_type_id
GROUP BY
    dpm.payment_method_name
ORDER BY
    net_spending DESC;

-- -----------------------------------------------------------------------------
-- Query 5: Monthly budget vs. net spending (remaining budget & status)
-- Aggregates daily transactions to month grain in a CTE BEFORE joining
-- Fact_Monthly_Budgets so planned budgets are never duplicated.
-- -----------------------------------------------------------------------------
WITH monthly_spending AS (
    SELECT
        dd.month_number,
        dd.month_year,
        dd.month_name,
        ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Expense' THEN ft.amount ELSE 0 END), 2) AS total_expenses,
        ROUND(SUM(CASE WHEN tt.transaction_type_name = 'Refund'  THEN ft.amount ELSE 0 END), 2) AS total_refunds,
        ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending
    FROM Fact_Transactions ft
    JOIN Dim_Date dd
      ON ft.date_key = dd.date_key
    JOIN Dim_Transaction_Type tt
      ON ft.transaction_type_id = tt.transaction_type_id
    GROUP BY
        dd.month_number,
        dd.month_year,
        dd.month_name
),
monthly_budgets AS (
    SELECT
        dd.month_number,
        dd.month_year,
        dd.month_name,
        fmb.monthly_budget
    FROM Fact_Monthly_Budgets fmb
    JOIN Dim_Date dd
      ON fmb.date_key = dd.date_key
)
SELECT
    mb.month_year,
    mb.month_name,
    mb.monthly_budget,
    COALESCE(ms.total_expenses, 0) AS total_expenses,
    COALESCE(ms.total_refunds, 0) AS total_refunds,
    COALESCE(ms.net_spending, 0) AS net_spending,
    ROUND(mb.monthly_budget - COALESCE(ms.net_spending, 0), 2) AS remaining_budget,
    CASE
        WHEN COALESCE(ms.net_spending, 0) > mb.monthly_budget THEN 'Exceeded'
        ELSE 'Within Budget'
    END AS budget_status
FROM monthly_budgets mb
LEFT JOIN monthly_spending ms
  ON mb.month_year = ms.month_year
ORDER BY
    mb.month_number;

-- -----------------------------------------------------------------------------
-- Query 6: Highest spending category for each month
-- Uses DENSE_RANK() partitioned by month to find top net-spending category/month.
-- -----------------------------------------------------------------------------
WITH monthly_category_spending AS (
    SELECT
        dd.month_number,
        dd.month_year,
        dd.month_name,
        dc.category_name,
        ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending
    FROM Fact_Transactions ft
    JOIN Dim_Date dd
      ON ft.date_key = dd.date_key
    JOIN Dim_Category dc
      ON ft.category_id = dc.category_id
    JOIN Dim_Transaction_Type tt
      ON ft.transaction_type_id = tt.transaction_type_id
    GROUP BY
        dd.month_number,
        dd.month_year,
        dd.month_name,
        dc.category_name
),
ranked_categories AS (
    SELECT
        month_number,
        month_year,
        month_name,
        category_name,
        net_spending,
        DENSE_RANK() OVER (
            PARTITION BY month_number
            ORDER BY net_spending DESC
        ) AS category_rank
    FROM monthly_category_spending
)
SELECT
    month_year,
    month_name,
    category_name AS top_category,
    net_spending AS top_category_net_spending
FROM ranked_categories
WHERE
    category_rank = 1
ORDER BY
    month_number;

-- -----------------------------------------------------------------------------
-- Query 7: Month-over-month (MoM) spending change using LAG()
-- Compares each month's net spending against the prior month.
-- -----------------------------------------------------------------------------
WITH monthly_totals AS (
    SELECT
        dd.month_number,
        dd.month_year,
        dd.month_name,
        ROUND(SUM(ft.amount * tt.amount_sign), 2) AS net_spending
    FROM Fact_Transactions ft
    JOIN Dim_Date dd
      ON ft.date_key = dd.date_key
    JOIN Dim_Transaction_Type tt
      ON ft.transaction_type_id = tt.transaction_type_id
    GROUP BY
        dd.month_number,
        dd.month_year,
        dd.month_name
)
SELECT
    month_year,
    month_name,
    net_spending,
    LAG(net_spending) OVER (ORDER BY month_number) AS previous_month_spending,
    ROUND(
        net_spending - LAG(net_spending) OVER (ORDER BY month_number),
        2
    ) AS mom_change_amount,
    ROUND(
        (net_spending - LAG(net_spending) OVER (ORDER BY month_number)) * 100.0
        / NULLIF(LAG(net_spending) OVER (ORDER BY month_number), 0),
        2
    ) AS mom_change_pct
FROM monthly_totals
ORDER BY
    month_number;
