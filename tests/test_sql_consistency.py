"""Static and in-memory SQLite consistency tests for P7/P8 SQL scripts.

NOTE: Oracle Database / SQL*Plus is not installed in this environment, so live
Oracle execution is NOT tested here. Instead, these tests perform:
  1. Static checks on the 5 Oracle SQL scripts in sql/
  2. In-memory SQLite dry-run loading the dimension/fact INSERT statements and
     executing all 7 queries in sql/05_analysis_queries.sql to verify that SQL
     totals match reports/kpis.json.
"""

from __future__ import annotations

import json
import sqlite3
import unittest
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"
KPIS_PATH = PROJECT_ROOT / "reports" / "kpis.json"


def build_in_memory_star_schema() -> sqlite3.Connection:
    """Create an in-memory SQLite Star Schema loaded from sql/02 and sql/03."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE Dim_Date (
            date_key INTEGER PRIMARY KEY,
            full_date TEXT NOT NULL UNIQUE,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            month_number INTEGER NOT NULL,
            month_name TEXT NOT NULL,
            month_year TEXT NOT NULL,
            month_start_date TEXT NOT NULL,
            day_of_month INTEGER NOT NULL,
            day_name TEXT NOT NULL,
            is_month_end TEXT NOT NULL
        );
        CREATE TABLE Dim_Category (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE,
            is_uncategorised TEXT NOT NULL
        );
        CREATE TABLE Dim_Payment_Method (
            payment_method_id INTEGER PRIMARY KEY,
            payment_method_name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE Dim_Transaction_Type (
            transaction_type_id INTEGER PRIMARY KEY,
            transaction_type_name TEXT NOT NULL UNIQUE,
            amount_sign INTEGER NOT NULL
        );
        CREATE TABLE Fact_Transactions (
            transaction_id INTEGER PRIMARY KEY,
            date_key INTEGER NOT NULL REFERENCES Dim_Date(date_key),
            category_id INTEGER NOT NULL REFERENCES Dim_Category(category_id),
            payment_method_id INTEGER NOT NULL REFERENCES Dim_Payment_Method(payment_method_id),
            transaction_type_id INTEGER NOT NULL REFERENCES Dim_Transaction_Type(transaction_type_id),
            description TEXT NOT NULL,
            amount REAL NOT NULL CHECK (amount > 0)
        );
        CREATE TABLE Fact_Monthly_Budgets (
            budget_id INTEGER PRIMARY KEY,
            date_key INTEGER NOT NULL UNIQUE REFERENCES Dim_Date(date_key),
            monthly_budget REAL NOT NULL CHECK (monthly_budget > 0)
        );
        """
    )

    # Populate all 365 dates for 2025 matching Oracle CONNECT BY logic
    start = date(2025, 1, 1)
    for offset in range(365):
        d = start + timedelta(days=offset)
        is_me = "Y" if (d + timedelta(days=1)).month != d.month else "N"
        conn.execute(
            "INSERT INTO Dim_Date VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                int(d.strftime("%Y%m%d")),
                d.isoformat(),
                d.year,
                (d.month - 1) // 3 + 1,
                d.month,
                d.strftime("%B"),
                d.strftime("%Y-%m"),
                d.replace(day=1).isoformat(),
                d.day,
                d.strftime("%A"),
                is_me,
            ),
        )

    s02 = (SQL_DIR / "02_populate_dimensions.sql").read_text(encoding="utf-8")
    dim_sql = "\n".join(
        line
        for line in s02.splitlines()
        if line.startswith(
            (
                "INSERT INTO Dim_Category",
                "INSERT INTO Dim_Payment_Method",
                "INSERT INTO Dim_Transaction_Type",
                "VALUES (",
            )
        )
    )
    conn.executescript(dim_sql)

    s03 = (SQL_DIR / "03_load_facts.sql").read_text(encoding="utf-8")
    fact_sql = "\n".join(line for line in s03.splitlines() if line.startswith("INSERT INTO Fact_"))
    conn.executescript(fact_sql)
    return conn


def parse_sql_queries(sql_text: str) -> list[str]:
    """Strip SQL single-line comments and split statements cleanly on semicolons."""
    no_comments = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    return [stmt.strip() for stmt in no_comments.split(";") if stmt.strip()]


class TestSqlScriptsStatic(unittest.TestCase):
    """Static checks for SQL script presence, tables, and INSERT counts."""

    def test_sql_files_exist(self) -> None:
        expected = [
            "01_create_schema.sql",
            "02_populate_dimensions.sql",
            "03_load_facts.sql",
            "04_verify_star_schema.sql",
            "05_analysis_queries.sql",
        ]
        for fname in expected:
            path = SQL_DIR / fname
            self.assertTrue(path.exists(), f"Missing SQL file: {fname}")
            self.assertGreater(path.stat().st_size, 0, f"Empty SQL file: {fname}")

    def test_schema_defines_six_star_schema_tables(self) -> None:
        ddl = (SQL_DIR / "01_create_schema.sql").read_text(encoding="utf-8")
        for table in (
            "Dim_Date",
            "Dim_Category",
            "Dim_Payment_Method",
            "Dim_Transaction_Type",
            "Fact_Transactions",
            "Fact_Monthly_Budgets",
        ):
            self.assertIn(f"CREATE TABLE {table}", ddl)

    def test_load_facts_insert_counts(self) -> None:
        lines = (SQL_DIR / "03_load_facts.sql").read_text(encoding="utf-8").splitlines()
        budget_inserts = [ln for ln in lines if ln.startswith("INSERT INTO Fact_Monthly_Budgets")]
        tx_inserts = [ln for ln in lines if ln.startswith("INSERT INTO Fact_Transactions")]
        self.assertEqual(len(budget_inserts), 12)
        self.assertEqual(len(tx_inserts), 560)


class TestSqlPythonConsistencyInMemory(unittest.TestCase):
    """In-memory SQLite verification comparing SQL query results with reports/kpis.json."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.conn = build_in_memory_star_schema()
        cls.kpis = json.loads(KPIS_PATH.read_text(encoding="utf-8"))
        cls.queries = parse_sql_queries((SQL_DIR / "05_analysis_queries.sql").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_all_seven_analysis_queries_parsed(self) -> None:
        self.assertEqual(len(self.queries), 7)

    def test_query1_totals_match_python_kpis(self) -> None:
        row = self.conn.execute(self.queries[0]).fetchone()
        summary = self.kpis["summary_kpis"]
        self.assertEqual(row[0], summary["total_transactions"])
        self.assertEqual(row[1], summary["expense_transactions"])
        self.assertEqual(row[2], summary["refund_transactions"])
        self.assertAlmostEqual(row[3], summary["total_expenses_inr"], places=2)
        self.assertAlmostEqual(row[4], summary["total_refunds_inr"], places=2)
        self.assertAlmostEqual(row[5], summary["net_spending_inr"], places=2)

    def test_query3_categories_match_python_kpis(self) -> None:
        rows = self.conn.execute(self.queries[2]).fetchall()
        expected = {c["category"]: c["net_spending"] for c in self.kpis["category_breakdown"]}
        actual = {r[0]: r[4] for r in rows}
        self.assertEqual(actual, expected)

    def test_query4_payment_methods_match_python_kpis(self) -> None:
        rows = self.conn.execute(self.queries[3]).fetchall()
        expected = {p["payment_method"]: p["net_spending"] for p in self.kpis["payment_method_breakdown"]}
        actual = {r[0]: r[4] for r in rows}
        self.assertEqual(actual, expected)

    def test_query5_monthly_budgets_not_duplicated_and_match_python(self) -> None:
        rows = self.conn.execute(self.queries[4]).fetchall()
        self.assertEqual(len(rows), 12)
        total_budget_sql = round(sum(r[2] for r in rows), 2)
        self.assertAlmostEqual(total_budget_sql, self.kpis["summary_kpis"]["total_annual_budget_inr"], places=2)

        for sql_row, py_row in zip(rows, self.kpis["monthly_breakdown"]):
            self.assertEqual(sql_row[0], py_row["month_year"])
            self.assertAlmostEqual(sql_row[2], py_row["monthly_budget"], places=2)
            self.assertAlmostEqual(sql_row[5], py_row["net_spending"], places=2)
            self.assertAlmostEqual(sql_row[6], py_row["remaining_budget"], places=2)
            self.assertEqual(sql_row[7], py_row["budget_status"])

    def test_query6_and_query7_top_categories_and_mom_lag(self) -> None:
        q6_rows = self.conn.execute(self.queries[5]).fetchall()
        self.assertEqual(len(q6_rows), 12)
        for sql_row, py_row in zip(q6_rows, self.kpis["monthly_breakdown"]):
            self.assertEqual(sql_row[2], py_row["top_category"])
            self.assertAlmostEqual(sql_row[3], py_row["top_category_net_spending"], places=2)

        q7_rows = self.conn.execute(self.queries[6]).fetchall()
        self.assertEqual(len(q7_rows), 12)
        # January prior month is None
        self.assertIsNone(q7_rows[0][3])
        self.assertIsNone(q7_rows[0][4])
        for sql_row, py_row in zip(q7_rows[1:], self.kpis["monthly_breakdown"][1:]):
            self.assertAlmostEqual(sql_row[4], py_row["mom_change_inr"], places=2)
            self.assertAlmostEqual(sql_row[5], py_row["mom_change_pct"], places=2)


if __name__ == "__main__":
    unittest.main()
