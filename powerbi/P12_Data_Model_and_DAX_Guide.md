# P12 – Power BI Data Model & DAX Implementation Guide

**Project:** Personal Expense Tracker and Budget Dashboard  
**Data Period:** January 2025 – December 2025  
**Currency:** Indian Rupees (`INR` / `₹`)  
**Scope:** Data import, Star Schema modelling, Date Table, Relationships, and Core DAX Measures *(report pages and dashboard visuals belong to **P13**)*

> **Note:** This guide documents the Power BI data model and DAX measures ready to be built in **Power BI Desktop**. No `.pbix` file has been generated or opened automatically in this environment.

---

## 1. Tables & Columns to Import into Power BI

You can build this model from either:
- **Option A (Recommended for local setup):** Import the cleaned CSV files directly ([expenses_clean.csv](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/data/clean/expenses_clean.csv) and [monthly_budgets_clean.csv](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/data/clean/monthly_budgets_clean.csv)), then create the lookup dimensions cleanly in Power Query / DAX.
- **Option B (If Oracle Database is running):** Import all 6 Star Schema tables directly from Oracle (`Dim_Date`, `Dim_Category`, `Dim_Payment_Method`, `Dim_Transaction_Type`, `Fact_Transactions`, `Fact_Monthly_Budgets`) created by [01_create_schema.sql](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/sql/01_create_schema.sql).

### Target 6-Table Star Schema Columns & Power BI Data Types

#### Fact Table 1: `Fact_Transactions` (560 rows — transaction grain)
| Column | Power BI Data Type | Source / Role |
| :--- | :--- | :--- |
| `transaction_id` | Whole Number | Unique transaction ID (Primary Key) |
| `transaction_date` | Date | Transaction date (`2025-01-02` to `2025-12-31`) — links to `Dim_Date[Date]` |
| `category` | Text | Links to `Dim_Category[category_name]` *(or `category_id` if from Oracle)* |
| `payment_method` | Text | Links to `Dim_Payment_Method[payment_method_name]` *(or `payment_method_id` if from Oracle)* |
| `transaction_type` | Text | Links to `Dim_Transaction_Type[transaction_type_name]` *(or `transaction_type_id` if from Oracle)* |
| `description` | Text | Transaction description (or `"No description"`) |
| `amount` | Fixed Decimal Number | Positive INR amount (`> 0`) for both `Expense` and `Refund` |

#### Fact Table 2: `Fact_Monthly_Budgets` (12 rows — monthly grain)
| Column | Power BI Data Type | Source / Role |
| :--- | :--- | :--- |
| `budget_id` | Whole Number | Unique budget ID (`1`–`12`) |
| `budget_month` | Date | First day of each month (`2025-01-01` to `2025-12-01`) — links to `Dim_Date[Date]` |
| `monthly_budget` | Fixed Decimal Number | Planned monthly budget in INR (`> 0`) |

#### Dimension Table 1: `Dim_Date` (365 rows — `2025-01-01` to `2025-12-31`)
| Column | Power BI Data Type | Description |
| :--- | :--- | :--- |
| `Date` | Date | Primary key (`2025-01-01` through `2025-12-31`), **Marked as Date Table** |
| `DateKey` | Whole Number | Integer key `YYYYMMDD` (e.g., `20250115`) |
| `Year` | Whole Number | `2025` |
| `QuarterNumber` | Whole Number | `1`–`4` |
| `Quarter` | Text | `"Q1"`–`"Q4"` |
| `MonthNumber` | Whole Number | `1`–`12` *(used to sort `MonthName` and `MonthShort`)* |
| `MonthName` | Text | `"January"`–`"December"` |
| `MonthShort` | Text | `"Jan"`–`"Dec"` |
| `MonthYear` | Text | `"2025-01"`–`"2025-12"` *(chronological month key/label)* |
| `MonthStartDate` | Date | First day of the month (`2025-01-01`, etc.) |
| `DayOfMonth` | Whole Number | `1`–`31` |
| `DayName` | Text | `"Monday"`–`"Sunday"` |
| `IsMonthEnd` | True/False | `TRUE` on the last day of each month |

#### Dimension Table 2: `Dim_Category` (7 rows)
| Column | Power BI Data Type | Values |
| :--- | :--- | :--- |
| `category_id` | Whole Number | `1`–`7` |
| `category_name` | Text | `Food`, `Travel`, `Shopping`, `Education`, `Bills`, `Others`, `Uncategorised` |
| `is_uncategorised` | True/False | `TRUE` for `Uncategorised`, `FALSE` otherwise |

#### Dimension Table 3: `Dim_Payment_Method` (4 rows)
| Column | Power BI Data Type | Values |
| :--- | :--- | :--- |
| `payment_method_id` | Whole Number | `1`–`4` |
| `payment_method_name` | Text | `UPI`, `Card`, `Cash`, `Net Banking` |

#### Dimension Table 4: `Dim_Transaction_Type` (2 rows)
| Column | Power BI Data Type | Values |
| :--- | :--- | :--- |
| `transaction_type_id` | Whole Number | `1`, `2` |
| `transaction_type_name` | Text | `Expense`, `Refund` |
| `amount_sign` | Whole Number | `+1` for `Expense`, `-1` for `Refund` |

---

## 2. Star Schema Diagram

```mermaid
erDiagram
    Dim_Date ||--o{ Fact_Transactions : "Date -> transaction_date (1:*)"
    Dim_Category ||--o{ Fact_Transactions : "category_name -> category (1:*)"
    Dim_Payment_Method ||--o{ Fact_Transactions : "payment_method_name -> payment_method (1:*)"
    Dim_Transaction_Type ||--o{ Fact_Transactions : "transaction_type_name -> transaction_type (1:*)"
    Dim_Date ||--o{ Fact_Monthly_Budgets : "Date -> budget_month (1:*)"

    Fact_Transactions {
        int transaction_id PK
        date transaction_date FK
        text category FK
        text payment_method FK
        text transaction_type FK
        text description
        decimal amount
    }

    Fact_Monthly_Budgets {
        int budget_id PK
        date budget_month FK
        decimal monthly_budget
    }

    Dim_Date {
        date Date PK
        int DateKey
        int Year
        int MonthNumber
        text MonthName
        text MonthYear
        date MonthStartDate
        boolean IsMonthEnd
    }

    Dim_Category {
        int category_id PK
        text category_name
        boolean is_uncategorised
    }

    Dim_Payment_Method {
        int payment_method_id PK
        text payment_method_name
    }

    Dim_Transaction_Type {
        int transaction_type_id PK
        text transaction_type_name
        int amount_sign
    }
```

---

## 3. Relationships, Cardinality & Why Budgets Are Never Duplicated

| From Table (One Side) | To Table (Many Side) | Cardinality | Cross-Filter Direction | Active |
| :--- | :--- | :---: | :---: | :---: |
| `Dim_Date[Date]` | `Fact_Transactions[transaction_date]` | **One-to-Many (`1:*`)** | Single (`Dim_Date` filters `Fact_Transactions`) | Yes |
| `Dim_Category[category_name]` | `Fact_Transactions[category]` | **One-to-Many (`1:*`)** | Single (`Dim_Category` filters `Fact_Transactions`) | Yes |
| `Dim_Payment_Method[payment_method_name]` | `Fact_Transactions[payment_method]` | **One-to-Many (`1:*`)** | Single (`Dim_Payment_Method` filters `Fact_Transactions`) | Yes |
| `Dim_Transaction_Type[transaction_type_name]` | `Fact_Transactions[transaction_type]` | **One-to-Many (`1:*`)** | Single (`Dim_Transaction_Type` filters `Fact_Transactions`) | Yes |
| `Dim_Date[Date]` | `Fact_Monthly_Budgets[budget_month]` | **One-to-Many (`1:*`)** | Single (`Dim_Date` filters `Fact_Monthly_Budgets`) | Yes |

*(If importing directly from Oracle tables instead of CSVs, link `date_key`, `category_id`, `payment_method_id`, and `transaction_type_id` respectively.)*

### Why This Design Prevents Budget Duplication
- `Fact_Transactions` sits at the **daily transaction grain** (560 rows), whereas `Fact_Monthly_Budgets` sits at the **monthly grain** (12 rows—one row on the 1st of each month).
- The two fact tables are **never joined directly** to each other. Instead, `Dim_Date` acts as a shared bridge: when you slice or group by `Dim_Date[MonthYear]` (e.g., `2025-01`), Power BI filters **all January transactions** in `Fact_Transactions` and **only the single January budget row** (`2025-01-01`) in `Fact_Monthly_Budgets`.
- Summing `Fact_Monthly_Budgets[monthly_budget]` therefore always equals `INR 18,500.00` for January and `INR 237,500.00` for the full year—never multiplied by transaction counts.
- **Note on Category/Payment slicers:** Because `Dim_Category` and `Dim_Payment_Method` filter `Fact_Transactions` (and **not** `Fact_Monthly_Budgets`), monthly budgets remain unaffected by category filters, which matches how monthly budgets are defined in `P5_Data_Dictionary.docx`.

---

## 4. Proper Date Table (DAX) Covering Jan–Dec 2025

In Power BI Desktop, go to **Modeling** $\rightarrow$ **New Table** and paste:

```dax
Dim_Date =
ADDCOLUMNS(
    CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31)),
    "DateKey", VALUE(FORMAT([Date], "YYYYMMDD")),
    "Year", YEAR([Date]),
    "QuarterNumber", QUARTER([Date]),
    "Quarter", "Q" & QUARTER([Date]),
    "MonthNumber", MONTH([Date]),
    "MonthName", FORMAT([Date], "MMMM"),
    "MonthShort", FORMAT([Date], "MMM"),
    "MonthYear", FORMAT([Date], "YYYY-MM"),
    "MonthStartDate", DATE(YEAR([Date]), MONTH([Date]), 1),
    "DayOfMonth", DAY([Date]),
    "DayName", FORMAT([Date], "DDDD"),
    "IsMonthEnd", [Date] = EOMONTH([Date], 0)
)
```

After creating `Dim_Date`:
1. Right-click `Dim_Date` $\rightarrow$ **Mark as date table** $\rightarrow$ select `[Date]`.
2. In **Data View**, select `Dim_Date[MonthName]` $\rightarrow$ **Column tools** $\rightarrow$ **Sort by column** $\rightarrow$ choose `MonthNumber`.
3. Repeat **Sort by column** for `Dim_Date[MonthShort]` $\rightarrow$ `MonthNumber`.

---

## 5. Dimension Tables (DAX Calculated Tables for CSV Import)

If you imported the two cleaned CSV files (`expenses_clean.csv` renamed to `Fact_Transactions` and `monthly_budgets_clean.csv` renamed to `Fact_Monthly_Budgets`), create the remaining 3 small dimension tables via **Modeling** $\rightarrow$ **New Table** so they match the Oracle schema:

```dax
Dim_Category =
DATATABLE(
    "category_id", INTEGER,
    "category_name", STRING,
    "is_uncategorised", BOOLEAN,
    {
        {1, "Food", FALSE},
        {2, "Travel", FALSE},
        {3, "Shopping", FALSE},
        {4, "Education", FALSE},
        {5, "Bills", FALSE},
        {6, "Others", FALSE},
        {7, "Uncategorised", TRUE}
    }
)
```

```dax
Dim_Payment_Method =
DATATABLE(
    "payment_method_id", INTEGER,
    "payment_method_name", STRING,
    {
        {1, "UPI"},
        {2, "Card"},
        {3, "Cash"},
        {4, "Net Banking"}
    }
)
```

```dax
Dim_Transaction_Type =
DATATABLE(
    "transaction_type_id", INTEGER,
    "transaction_type_name", STRING,
    "amount_sign", INTEGER,
    {
        {1, "Expense", 1},
        {2, "Refund", -1}
    }
)
```

---

## 6. Core DAX Measures (with Refund Subtraction & Unduplicated Budgets)

Create a dedicated measures table (**Home** $\rightarrow$ **Enter Data** $\rightarrow$ name it `_Measures` $\rightarrow$ **Load**) and add each measure below (**Modeling** $\rightarrow$ **New Measure**). Format all currency measures as **`₹` English (India)** or **`INR #,##0.00`** with **2 decimal places**.

```dax
// 1. Gross Expenses (Expense transactions only)
Total Expenses =
CALCULATE(
    SUM(Fact_Transactions[amount]),
    Dim_Transaction_Type[transaction_type_name] = "Expense"
)
```

```dax
// 2. Total Refunds (Refund transactions only, stored as positive amounts)
Total Refunds =
CALCULATE(
    SUM(Fact_Transactions[amount]),
    Dim_Transaction_Type[transaction_type_name] = "Refund"
)
```

```dax
// 3. Net Spending (Subtracts refunds from gross expenses)
Net Spending =
COALESCE([Total Expenses], 0) - COALESCE([Total Refunds], 0)
```

*(Equivalent sign-based formula using `Dim_Transaction_Type[amount_sign]`:
`SUMX(Fact_Transactions, Fact_Transactions[amount] * RELATED(Dim_Transaction_Type[amount_sign]))`. Both produce the exact same result.)*

```dax
// 4. Average Monthly Net Spending (averages across months in filter context)
Average Monthly Net Spending =
AVERAGEX(
    VALUES(Dim_Date[MonthYear]),
    [Net Spending]
)
```

```dax
// 5. Total Monthly Budget (grain-safe: sums Fact_Monthly_Budgets directly)
Total Monthly Budget =
SUM(Fact_Monthly_Budgets[monthly_budget])
```

```dax
// 6. Remaining Budget (positive = under budget, negative = exceeded)
Remaining Budget =
[Total Monthly Budget] - [Net Spending]
```

```dax
// 7. Budget Exceeded Months (counts months where Net Spending > Monthly Budget)
Budget Exceeded Months =
COUNTROWS(
    FILTER(
        VALUES(Dim_Date[MonthYear]),
        NOT ISBLANK([Total Monthly Budget])
            && [Net Spending] > [Total Monthly Budget]
    )
)
```

*(Optional helper measure for P13 conditional formatting & status tables:)*
```dax
Budget Status =
IF(
    ISBLANK([Total Monthly Budget]),
    BLANK(),
    IF([Net Spending] > [Total Monthly Budget], "Exceeded", "Within Budget")
)
```

---

## 7. Beginner-Friendly Step-by-Step Power BI Desktop Setup Guide

### Step 1: Load the Cleaned CSV Data
1. Open **Power BI Desktop**.
2. Click **Home** $\rightarrow$ **Get Data** $\rightarrow$ **Text/CSV**.
3. Select `data/clean/expenses_clean.csv` and click **Transform Data** (opens Power Query Editor).
4. Rename the query from `expenses_clean` to **`Fact_Transactions`**.
5. Verify column types in Power Query:
   - `transaction_id` $\rightarrow$ **Whole Number**
   - `transaction_date` $\rightarrow$ **Date**
   - `category`, `description`, `payment_method`, `transaction_type` $\rightarrow$ **Text**
   - `amount` $\rightarrow$ **Fixed Decimal Number** (Currency)
6. Inside Power Query Editor, click **New Source** $\rightarrow$ **Text/CSV** $\rightarrow$ select `data/clean/monthly_budgets_clean.csv`.
7. Rename the query to **`Fact_Monthly_Budgets`** and verify column types:
   - `budget_id` $\rightarrow$ **Whole Number**
   - `budget_month` $\rightarrow$ **Date**
   - `monthly_budget` $\rightarrow$ **Fixed Decimal Number**
8. Click **Close & Apply**.

### Step 2: Create the Dimension Tables & Date Table
1. Switch to **Data View** (table icon on the left bar).
2. Click **Modeling** $\rightarrow$ **New Table** and create `Dim_Date` using the DAX code in Section 4.
3. Mark `Dim_Date` as the Date Table (`[Date]`) and set **Sort by column** (`MonthName` and `MonthShort` sorted by `MonthNumber`).
4. Click **Modeling** $\rightarrow$ **New Table** three more times to create `Dim_Category`, `Dim_Payment_Method`, and `Dim_Transaction_Type` using the DAX code in Section 5.
5. *(Recommended)* Disable **Auto date/time** under **File** $\rightarrow$ **Options and settings** $\rightarrow$ **Options** $\rightarrow$ **Current File** $\rightarrow$ **Data Load** $\rightarrow$ uncheck *Auto date/time* so only `Dim_Date` drives date intelligence.

### Step 3: Build Star Schema Relationships
1. Switch to **Model View** (diagram icon on the left bar).
2. Drag and drop fields to create these 5 **One-to-Many (`1:*`)** single-direction relationships:
   - `Dim_Date[Date]` $\rightarrow$ `Fact_Transactions[transaction_date]`
   - `Dim_Date[Date]` $\rightarrow$ `Fact_Monthly_Budgets[budget_month]`
   - `Dim_Category[category_name]` $\rightarrow$ `Fact_Transactions[category]`
   - `Dim_Payment_Method[payment_method_name]` $\rightarrow$ `Fact_Transactions[payment_method]`
   - `Dim_Transaction_Type[transaction_type_name]` $\rightarrow$ `Fact_Transactions[transaction_type]`
3. Confirm **no relationship** exists directly between `Fact_Transactions` and `Fact_Monthly_Budgets`.
4. Hide foreign-key/raw columns on the fact tables (`transaction_date`, `category`, `payment_method`, `transaction_type`, `budget_month`) in Report View if desired so report builders filter cleanly from the Dimension tables.

### Step 4: Create the `_Measures` Table & DAX Measures
1. Click **Home** $\rightarrow$ **Enter Data**, name the table **`_Measures`**, and click **Load**.
2. Create all 7 required DAX measures from Section 6 inside `_Measures`.
3. Optionally delete the blank `Column1` in `_Measures` once at least one measure exists so `_Measures` shows with a calculator icon at the top of the Data pane.

### Step 5: Verify Numbers Against Python & SQL Benchmarks (`reports/kpis.json`)
Before building any P13 visuals, test your measures in a temporary scratch table/card and verify they match [reports/kpis.json](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/reports/kpis.json) and [05_analysis_queries.sql](file:///c:/Users/hp/Desktop/Personal_Expense_Tracker/sql/05_analysis_queries.sql) exactly:

| Measure | Expected Full-Year 2025 Result |
| :--- | :--- |
| **Total Expenses** | `₹ 819,034.80` |
| **Total Refunds** | `₹ 22,296.35` |
| **Net Spending** | `₹ 796,738.45` |
| **Average Monthly Net Spending** | `₹ 66,394.87` |
| **Total Monthly Budget** | `₹ 237,500.00` *(never duplicated)* |
| **Remaining Budget** | `-₹ 559,238.45` |
| **Budget Exceeded Months** | `12` |
