-- =============================================================================
-- P7 Data Modelling: Star Schema DDL (Oracle SQL Compatible)
-- Project: Personal Expense Tracker and Budget Dashboard
--
-- Creates 4 Dimension tables and 2 Fact tables:
--   Dimensions: Dim_Date, Dim_Category, Dim_Payment_Method, Dim_Transaction_Type
--   Facts:      Fact_Transactions (daily grain), Fact_Monthly_Budgets (monthly grain)
--
-- Separating Fact_Monthly_Budgets at the monthly grain prevents budget values
-- from being multiplied across daily transactions when summed.
-- =============================================================================

-- Drop existing tables in reverse dependency order (safe if tables do not exist)
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Fact_Transactions CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Fact_Monthly_Budgets CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Dim_Transaction_Type CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Dim_Payment_Method CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Dim_Category CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE Dim_Date CASCADE CONSTRAINTS';
EXCEPTION
    WHEN OTHERS THEN
        IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

-- -----------------------------------------------------------------------------
-- 1. Dimension Table: Dim_Date
-- Shared calendar table linking daily transactions and monthly budgets.
-- -----------------------------------------------------------------------------
CREATE TABLE Dim_Date (
    date_key         NUMBER(8)    CONSTRAINT pk_dim_date PRIMARY KEY,
    full_date        DATE         NOT NULL CONSTRAINT uq_dim_date_full UNIQUE,
    year             NUMBER(4)    NOT NULL,
    quarter          NUMBER(1)    NOT NULL CONSTRAINT chk_dim_date_quarter CHECK (quarter BETWEEN 1 AND 4),
    month_number     NUMBER(2)    NOT NULL CONSTRAINT chk_dim_date_month CHECK (month_number BETWEEN 1 AND 12),
    month_name       VARCHAR2(15) NOT NULL,
    month_year       VARCHAR2(7)  NOT NULL,
    month_start_date DATE         NOT NULL,
    day_of_month     NUMBER(2)    NOT NULL CONSTRAINT chk_dim_date_day CHECK (day_of_month BETWEEN 1 AND 31),
    day_name         VARCHAR2(15) NOT NULL,
    is_month_end     CHAR(1)      NOT NULL CONSTRAINT chk_dim_date_month_end CHECK (is_month_end IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 2. Dimension Table: Dim_Category
-- Standardised spending categories (including 'Uncategorised').
-- -----------------------------------------------------------------------------
CREATE TABLE Dim_Category (
    category_id      NUMBER(5)    CONSTRAINT pk_dim_category PRIMARY KEY,
    category_name    VARCHAR2(50) NOT NULL CONSTRAINT uq_dim_category_name UNIQUE,
    is_uncategorised CHAR(1)      NOT NULL CONSTRAINT chk_dim_cat_uncat CHECK (is_uncategorised IN ('Y', 'N'))
);

-- -----------------------------------------------------------------------------
-- 3. Dimension Table: Dim_Payment_Method
-- Allowed payment channels: UPI, Card, Cash, Net Banking.
-- -----------------------------------------------------------------------------
CREATE TABLE Dim_Payment_Method (
    payment_method_id   NUMBER(5)    CONSTRAINT pk_dim_payment_method PRIMARY KEY,
    payment_method_name VARCHAR2(30) NOT NULL CONSTRAINT uq_dim_pm_name UNIQUE
);

-- -----------------------------------------------------------------------------
-- 4. Dimension Table: Dim_Transaction_Type
-- Classifies each record as Expense (+1) or Refund (-1) for net spending.
-- -----------------------------------------------------------------------------
CREATE TABLE Dim_Transaction_Type (
    transaction_type_id   NUMBER(5)    CONSTRAINT pk_dim_tx_type PRIMARY KEY,
    transaction_type_name VARCHAR2(20) NOT NULL CONSTRAINT uq_dim_tt_name UNIQUE,
    amount_sign           NUMBER(2)    NOT NULL CONSTRAINT chk_dim_tt_sign CHECK (amount_sign IN (1, -1))
);

-- -----------------------------------------------------------------------------
-- 5. Fact Table: Fact_Transactions
-- Stores 560 cleaned expense/refund records at transaction grain.
-- Amounts are always stored as positive values per P5 Data Dictionary rules.
-- -----------------------------------------------------------------------------
CREATE TABLE Fact_Transactions (
    transaction_id      NUMBER(10)    CONSTRAINT pk_fact_transactions PRIMARY KEY,
    date_key            NUMBER(8)     NOT NULL CONSTRAINT fk_ft_date REFERENCES Dim_Date(date_key),
    category_id         NUMBER(5)     NOT NULL CONSTRAINT fk_ft_category REFERENCES Dim_Category(category_id),
    payment_method_id   NUMBER(5)     NOT NULL CONSTRAINT fk_ft_payment_method REFERENCES Dim_Payment_Method(payment_method_id),
    transaction_type_id NUMBER(5)     NOT NULL CONSTRAINT fk_ft_tx_type REFERENCES Dim_Transaction_Type(transaction_type_id),
    description         VARCHAR2(255) NOT NULL,
    amount              NUMBER(10, 2) NOT NULL CONSTRAINT chk_ft_amount_positive CHECK (amount > 0)
);

-- Indexes on foreign keys to optimize analytical joins and group-by queries
CREATE INDEX idx_ft_date_key          ON Fact_Transactions(date_key);
CREATE INDEX idx_ft_category_id       ON Fact_Transactions(category_id);
CREATE INDEX idx_ft_payment_method_id ON Fact_Transactions(payment_method_id);
CREATE INDEX idx_ft_tx_type_id        ON Fact_Transactions(transaction_type_id);

-- -----------------------------------------------------------------------------
-- 6. Fact Table: Fact_Monthly_Budgets
-- Stores 12 planned monthly budget limits linked to the 1st of each month.
-- -----------------------------------------------------------------------------
CREATE TABLE Fact_Monthly_Budgets (
    budget_id      NUMBER(5)     CONSTRAINT pk_fact_monthly_budgets PRIMARY KEY,
    date_key       NUMBER(8)     NOT NULL
                                 CONSTRAINT uq_fmb_date_key UNIQUE
                                 CONSTRAINT fk_fmb_date REFERENCES Dim_Date(date_key),
    monthly_budget NUMBER(12, 2) NOT NULL CONSTRAINT chk_fmb_budget_positive CHECK (monthly_budget > 0)
);
