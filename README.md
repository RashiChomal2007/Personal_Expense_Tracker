# Personal Expense Tracker and Budget Dashboard

An end-to-end personal finance analytics project built using **Python, Pandas, Oracle SQL, PL/SQL, Jupyter Notebook, and Power BI**.

This project analyses synthetic personal expense data for 2025 (INR), handles data-quality issues, calculates spending and refunds, compares monthly budgets, and presents insights through interactive dashboards.

---

## 1. Problem Statement

Managing personal expenses manually makes it difficult to track monthly spending patterns, identify high-spending categories, handle refunds, and monitor budgets. This project provides a structured data analytics solution to clean, process, analyse, and visualise personal financial transactions.

## 2. Project Objectives

1. Generate a reproducible synthetic personal expense dataset.
2. Clean and validate data using Python and Pandas.
3. Design a six-table Star Schema using Oracle SQL.
4. Calculate financial KPIs and analyse spending patterns.
5. Develop interactive Power BI dashboards.
6. Test data quality and verify analytical calculations.

## 3. Technologies Used

| Category | Tools |
|---|---|
| Programming | Python |
| Data Processing | Pandas |
| Visualisation | Matplotlib |
| Database | Oracle SQL |
| Procedural SQL | PL/SQL |
| Business Intelligence | Power BI Desktop |
| Data Analysis | Jupyter Notebook |
| Testing | Python unittest |
| Version Control | Git and GitHub |

## 4. Project Folder Structure

```text
Personal_Expense_Tracker/
│
├── data/
│   ├── raw/
│   │   ├── expenses.csv
│   │   └── monthly_budgets.csv
│   └── clean/
│       ├── expenses_clean.csv
│       ├── expenses_rejected.csv
│       ├── monthly_budgets_clean.csv
│       └── cleaning_log.csv
│
├── docs/
│   ├── P1_Choose_and_Define.docx
│   ├── P2_Synopsis.docx
│   ├── P3_SRS.docx
│   ├── P4_Dataset_Selection.docx
│   └── P5_Data_Dictionary.docx
│
├── notebooks/
│   └── Personal_Expense_Tracker_Analysis.ipynb
│
├── powerbi/
│   ├── P12_Data_Model_and_DAX_Guide.md
│   └── Personal_Expense_Tracker.pbix
│
├── python/
│   ├── generate_data.py
│   ├── clean_data.py
│   └── analyze_data.py
│
├── reports/
│   ├── charts/
│   ├── Overview.png
│   ├── Category_Payment_Analysis.png
│   ├── Budget_Monitoring.png
│   ├── P15_Testing_Report.md
│   └── kpis.json
│
├── sql/
│   ├── 01_create_schema.sql
│   ├── 02_populate_dimensions.sql
│   ├── 03_load_facts.sql
│   ├── 04_verify_star_schema.sql
│   ├── 05_analysis_queries.sql
│   └── 06_plsql_budget_check.sql
│
├── tests/
│   ├── test_clean_data.py
│   ├── test_analyze_data.py
│   └── test_sql_consistency.py
│
├── README.md
└── .gitignore
```

## 5. Dataset Description

The project uses a synthetic dataset containing personal expense transactions and monthly budgets for 2025.

- Raw transactions: 600
- Clean transactions: 560
- Rejected transactions: 22
- Duplicate records removed: 18
- Monthly budget records: 12
- Transaction types: Expense and Refund

### Data Quality Issues Handled

- Duplicate records
- Missing categories
- Missing descriptions
- Invalid dates
- Negative and zero amounts
- Inconsistent category names
- Invalid numerical values

Python and Pandas are used to clean the data and maintain a cleaning log.

## 6. Python Implementation

The Python scripts perform three main tasks:

**Data Generation**
- Generates synthetic expense and budget datasets.
- Uses a fixed random seed for reproducibility.

**Data Cleaning**
- Removes duplicate records.
- Standardises category names.
- Handles missing values.
- Separates invalid records.
- Generates cleaned CSV files and a cleaning log.

**Data Analysis**
- Calculates financial KPIs.
- Analyses monthly spending.
- Performs category-wise and payment-method-wise analysis.
- Generates Matplotlib charts.

### How to Run

Run commands from the project root directory.

Install dependencies:

```bash
pip install pandas matplotlib
```

Generate the dataset:

```bash
python python/generate_data.py
```

Clean the dataset:

```bash
python python/clean_data.py
```

Run data analysis:

```bash
python python/analyze_data.py
```

Run automated tests:

```bash
python -m unittest discover -s tests -v
```


### Run the Streamlit Dashboard

Install Streamlit:

```bash
pip install streamlit
```

Launch the website:

```bash
python -m streamlit run app/dashboard.py
```

The dashboard will open in your browser at:

```text
http://localhost:8501
```


## 7. Oracle SQL and Database Design

The project uses a six-table Star Schema.

**Dimension Tables**
- Dim_Date
- Dim_Category
- Dim_Payment_Method
- Dim_Transaction_Type

**Fact Tables**
- Fact_Transactions
- Fact_Monthly_Budgets

### SQL Scripts Execution Order

1. `01_create_schema.sql` – Creates database tables.
2. `02_populate_dimensions.sql` – Populates dimension tables.
3. `03_load_facts.sql` – Loads transactions and monthly budgets.
4. `04_verify_star_schema.sql` – Verifies database records.
5. `05_analysis_queries.sql` – Performs analytical queries.
6. `06_plsql_budget_check.sql` – Contains the PL/SQL monthly budget-check procedure.

**Important:** Live Oracle execution has not yet been verified. SQL scripts have been checked through static inspection and SQLite-based dry-run tests. The PL/SQL procedure has been created but not yet verified in an Oracle environment.

## 8. Power BI Dashboard

The Power BI dashboard contains three pages.

### Page 1: Overview
- Total Expenses
- Total Refunds
- Net Spending
- Average Monthly Net Spending
- Category-wise spending
- Monthly spending trend

### Page 2: Monthly Budget Monitoring
- Total Monthly Budget
- Remaining Budget
- Budget Exceeded Months
- Monthly budget versus actual spending

### Page 3: Category and Payment Analysis
- Category-wise net spending
- Payment-method-wise spending
- Spending distribution
- Month filter

The Power BI file is available at:

`powerbi/Personal_Expense_Tracker.pbix`

## 9. Key Project Results

| Metric | Result |
|---|---:|
| Total Clean Transactions | 560 |
| Expense Transactions | 532 |
| Refund Transactions | 28 |
| Gross Expenses | ₹819,034.80 |
| Total Refunds | ₹22,296.35 |
| Net Spending | ₹796,738.45 |
| Average Monthly Net Spending | ₹66,394.87 |
| Annual Planned Budget | ₹237,500.00 |
| Budget-Exceeded Months | 12/12 |
| Highest Spending Month | August 2025 |
| Lowest Spending Month | April 2025 |
| Top Spending Category | Shopping |
| Top Payment Method | UPI |

**Net Spending Formula:**

Net Spending = Total Expenses − Total Refunds

## 10. Testing

Automated testing was performed using Python's built-in `unittest` framework.

| Test Category | Tests |
|---|---:|
| Data Cleaning | 7 |
| Data Analysis | 3 |
| SQL Consistency | 9 |
| **Total** | **19** |

**Testing Result:** 19 tests passed, 0 failed.

The SQL consistency tests use static checks and an in-memory SQLite dry run, not a live Oracle database.

Detailed results are available in `reports/P15_Testing_Report.md`.

## 11. Limitations and Future Improvements

### Current Limitations
- The dataset is synthetic rather than actual bank transaction data.
- Live Oracle database execution is pending.
- The PL/SQL procedure has not yet been executed in Oracle.
- Power BI uses cleaned CSV files rather than a live database connection.

### Future Improvements
- Verify SQL and PL/SQL scripts in Oracle.
- Connect Power BI directly to a database.
- Add automated budget alerts.
- Support multiple years of financial data.
- Improve transaction categorisation.

## 12. Project Deliverables

- Project documentation
- Raw and cleaned datasets
- Python scripts
- Jupyter Notebook
- Oracle SQL and PL/SQL scripts
- Power BI dashboard
- Dashboard screenshots
- Automated testing files
- Final project report

---

## Author

**Personal Expense Tracker and Budget Dashboard**

Developed as a Data Analytics academic project using Python, Oracle SQL, and Power BI.

