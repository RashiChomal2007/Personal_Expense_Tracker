-- =============================================================================
-- P7 Data Modelling: Populate Dimension Tables (Oracle SQL Compatible)
-- Project: Personal Expense Tracker and Budget Dashboard
--
-- Populates:
--   - Dim_Date:             All 365 calendar dates for 2025
--   - Dim_Category:         7 standard categories
--   - Dim_Payment_Method:   4 payment methods
--   - Dim_Transaction_Type: 2 types (Expense = +1, Refund = -1)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Populate Dim_Date (365 dates for 2025-01-01 through 2025-12-31)
-- Uses Oracle CONNECT BY hierarchical generation with explicit English date names.
-- -----------------------------------------------------------------------------
INSERT INTO Dim_Date (
    date_key,
    full_date,
    year,
    quarter,
    month_number,
    month_name,
    month_year,
    month_start_date,
    day_of_month,
    day_name,
    is_month_end
)
SELECT
    TO_NUMBER(TO_CHAR(cal_date, 'YYYYMMDD'))                         AS date_key,
    cal_date                                                         AS full_date,
    EXTRACT(YEAR FROM cal_date)                                      AS year,
    TO_NUMBER(TO_CHAR(cal_date, 'Q'))                                AS quarter,
    EXTRACT(MONTH FROM cal_date)                                     AS month_number,
    RTRIM(TO_CHAR(cal_date, 'Month', 'NLS_DATE_LANGUAGE=ENGLISH'))   AS month_name,
    TO_CHAR(cal_date, 'YYYY-MM')                                     AS month_year,
    TRUNC(cal_date, 'MM')                                            AS month_start_date,
    EXTRACT(DAY FROM cal_date)                                       AS day_of_month,
    RTRIM(TO_CHAR(cal_date, 'Day', 'NLS_DATE_LANGUAGE=ENGLISH'))     AS day_name,
    CASE WHEN cal_date = LAST_DAY(cal_date) THEN 'Y' ELSE 'N' END    AS is_month_end
FROM (
    SELECT DATE '2025-01-01' + (LEVEL - 1) AS cal_date
    FROM DUAL
    CONNECT BY LEVEL <= 365
);

-- -----------------------------------------------------------------------------
-- 2. Populate Dim_Category (7 rows)
-- -----------------------------------------------------------------------------
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (1, 'Food', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (2, 'Travel', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (3, 'Shopping', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (4, 'Education', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (5, 'Bills', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (6, 'Others', 'N');
INSERT INTO Dim_Category (category_id, category_name, is_uncategorised) VALUES (7, 'Uncategorised', 'Y');

-- -----------------------------------------------------------------------------
-- 3. Populate Dim_Payment_Method (4 rows)
-- -----------------------------------------------------------------------------
INSERT INTO Dim_Payment_Method (payment_method_id, payment_method_name) VALUES (1, 'UPI');
INSERT INTO Dim_Payment_Method (payment_method_id, payment_method_name) VALUES (2, 'Card');
INSERT INTO Dim_Payment_Method (payment_method_id, payment_method_name) VALUES (3, 'Cash');
INSERT INTO Dim_Payment_Method (payment_method_id, payment_method_name) VALUES (4, 'Net Banking');

-- -----------------------------------------------------------------------------
-- 4. Populate Dim_Transaction_Type (2 rows)
-- amount_sign ensures positive refund amounts subtract when computing Net Spending.
-- -----------------------------------------------------------------------------
INSERT INTO Dim_Transaction_Type (transaction_type_id, transaction_type_name, amount_sign)
VALUES (1, 'Expense', 1);

INSERT INTO Dim_Transaction_Type (transaction_type_id, transaction_type_name, amount_sign)
VALUES (2, 'Refund', -1);

COMMIT;
