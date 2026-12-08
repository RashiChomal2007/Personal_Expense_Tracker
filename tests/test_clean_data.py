"""Unit and data-integrity tests for P6 Data Cleaning (python/clean_data.py)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "python"))

import clean_data  # noqa: E402


class TestCleanDataFunctions(unittest.TestCase):
    """Unit tests exercising clean_expenses() and clean_monthly_budgets()."""

    def test_remove_exact_duplicates_and_keep_first(self) -> None:
        raw = pd.DataFrame(
            [
                {
                    "transaction_id": "1001",
                    "transaction_date": "2025-01-10",
                    "category": "Food",
                    "description": "Lunch",
                    "amount": "250.00",
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": "1001",
                    "transaction_date": "2025-01-10",
                    "category": "Food",
                    "description": "Lunch",
                    "amount": "250.00",
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
            ]
        )
        clean_df, rejected_df, logs, reasons = clean_data.clean_expenses(raw)
        self.assertEqual(len(clean_df), 1)
        self.assertEqual(len(rejected_df), 0)
        self.assertEqual(logs[1]["affected_records"], 1)
        self.assertEqual(sum(reasons.values()), 0)

    def test_standardise_categories_and_missing_descriptions(self) -> None:
        raw = pd.DataFrame(
            [
                {
                    "transaction_id": "2001",
                    "transaction_date": "2025-02-05",
                    "category": " food ",
                    "description": "",
                    "amount": "120.00",
                    "payment_method": "Cash",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": "2002",
                    "transaction_date": "2025-02-06",
                    "category": "unknown",
                    "description": "   ",
                    "amount": "300.00",
                    "payment_method": "Card",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": "2003",
                    "transaction_date": "2025-02-07",
                    "category": "",
                    "description": "Snack",
                    "amount": "80.00",
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
            ]
        )
        clean_df, rejected_df, _, _ = clean_data.clean_expenses(raw)
        self.assertEqual(len(rejected_df), 0)
        self.assertEqual(clean_df.loc[0, "category"], "Food")
        self.assertEqual(clean_df.loc[0, "description"], "No description")
        self.assertEqual(clean_df.loc[1, "category"], "Uncategorised")
        self.assertEqual(clean_df.loc[1, "description"], "No description")
        self.assertEqual(clean_df.loc[2, "category"], "Uncategorised")

    def test_reject_invalid_rows_and_preserve_refunds(self) -> None:
        raw = pd.DataFrame(
            [
                # Valid refund (must remain positive with transaction_type = Refund)
                {
                    "transaction_id": "3001",
                    "transaction_date": "2025-03-10",
                    "category": "Shopping",
                    "description": "Refund - Returned shirt",
                    "amount": "450.50",
                    "payment_method": "Card",
                    "transaction_type": "Refund",
                },
                # Multi-issue row: invalid date AND negative amount
                {
                    "transaction_id": "3002",
                    "transaction_date": "2025-02-30",
                    "category": "Food",
                    "description": "Bad entry",
                    "amount": "-50.00",
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
                # Zero amount
                {
                    "transaction_id": "3003",
                    "transaction_date": "2025-03-11",
                    "category": "Travel",
                    "description": "Zero fare",
                    "amount": "0.00",
                    "payment_method": "Cash",
                    "transaction_type": "Expense",
                },
                # Non-numeric amount + missing date
                {
                    "transaction_id": "3004",
                    "transaction_date": "",
                    "category": "Bills",
                    "description": "Internet",
                    "amount": "N/A",
                    "payment_method": "Net Banking",
                    "transaction_type": "Expense",
                },
            ]
        )
        clean_df, rejected_df, _, reason_counts = clean_data.clean_expenses(raw)
        self.assertEqual(len(clean_df), 1)
        self.assertEqual(clean_df.loc[0, "transaction_type"], "Refund")
        self.assertAlmostEqual(float(clean_df.loc[0, "amount"]), 450.50)

        # 3 rejected rows, with 5 total individual validation issues across them
        self.assertEqual(len(rejected_df), 3)
        self.assertEqual(sum(reason_counts.values()), 5)
        self.assertIn("Invalid transaction_date", rejected_df.loc[0, "rejection_reason"])
        self.assertIn("Non-positive amount (<= 0)", rejected_df.loc[0, "rejection_reason"])
        self.assertEqual(len(raw), len(clean_df) + len(rejected_df))

    def test_clean_monthly_budgets_validation_rules(self) -> None:
        valid_budgets = pd.DataFrame(
            [
                {"budget_id": "1", "budget_month": "2025-01-01", "monthly_budget": "15000.00"},
                {"budget_id": "2", "budget_month": "2025-02-01", "monthly_budget": "16000.00"},
            ]
        )
        cleaned, log_entry = clean_data.clean_monthly_budgets(valid_budgets)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(log_entry["affected_records"], 2)

        bad_day = pd.DataFrame(
            [{"budget_id": "1", "budget_month": "2025-01-15", "monthly_budget": "15000.00"}]
        )
        with self.assertRaises(ValueError):
            clean_data.clean_monthly_budgets(bad_day)


class TestCleanDatasetOutputs(unittest.TestCase):
    """Read-only verification of existing raw and cleaned CSV files."""

    def test_cleaned_expenses_csv_quality(self) -> None:
        clean_path = PROJECT_ROOT / "data" / "clean" / "expenses_clean.csv"
        self.assertTrue(clean_path.exists(), "expenses_clean.csv is missing")
        df = pd.read_csv(clean_path)

        self.assertEqual(len(df), 560)
        self.assertEqual(
            list(df.columns),
            [
                "transaction_id",
                "transaction_date",
                "category",
                "description",
                "amount",
                "payment_method",
                "transaction_type",
            ],
        )
        self.assertEqual(int(df.isna().sum().sum()), 0)
        self.assertEqual(df["transaction_id"].nunique(), 560)
        self.assertTrue((df["amount"] > 0).all())

        parsed_dates = pd.to_datetime(df["transaction_date"], format="%Y-%m-%d", errors="raise")
        self.assertTrue((parsed_dates.dt.year == 2025).all())

        allowed_cats = clean_data.VALID_CATEGORIES | {"Uncategorised"}
        self.assertTrue(set(df["category"]).issubset(allowed_cats))
        self.assertTrue(set(df["payment_method"]).issubset(clean_data.VALID_PAYMENT_METHODS))
        self.assertTrue(set(df["transaction_type"]).issubset(clean_data.VALID_TRANSACTION_TYPES))
        self.assertEqual(int((df["transaction_type"] == "Expense").sum()), 532)
        self.assertEqual(int((df["transaction_type"] == "Refund").sum()), 28)

    def test_raw_clean_rejected_reconciliation(self) -> None:
        raw_df = pd.read_csv(PROJECT_ROOT / "data" / "raw" / "expenses.csv", dtype=str, keep_default_na=False)
        clean_df = pd.read_csv(PROJECT_ROOT / "data" / "clean" / "expenses_clean.csv")
        rejected_df = pd.read_csv(
            PROJECT_ROOT / "data" / "clean" / "expenses_rejected.csv", dtype=str, keep_default_na=False
        )
        log_df = pd.read_csv(PROJECT_ROOT / "data" / "clean" / "cleaning_log.csv")

        dups_removed = int(
            log_df.loc[log_df["operation"] == "Remove exact duplicate rows", "affected_records"].iloc[0]
        )
        self.assertEqual(len(raw_df), 600)
        self.assertEqual(dups_removed, 18)
        self.assertEqual(len(rejected_df), 22)
        self.assertEqual(len(raw_df), dups_removed + len(clean_df) + len(rejected_df))
        self.assertIn("rejection_reason", rejected_df.columns)
        self.assertTrue((rejected_df["rejection_reason"].str.strip() != "").all())

    def test_cleaned_monthly_budgets_csv_quality(self) -> None:
        budgets_path = PROJECT_ROOT / "data" / "clean" / "monthly_budgets_clean.csv"
        self.assertTrue(budgets_path.exists(), "monthly_budgets_clean.csv is missing")
        df = pd.read_csv(budgets_path)

        self.assertEqual(len(df), 12)
        self.assertEqual(list(df.columns), ["budget_id", "budget_month", "monthly_budget"])
        self.assertEqual(df["budget_id"].nunique(), 12)
        self.assertTrue((df["monthly_budget"] > 0).all())
        parsed = pd.to_datetime(df["budget_month"], format="%Y-%m-%d", errors="raise")
        self.assertTrue((parsed.dt.year == 2025).all())
        self.assertTrue((parsed.dt.day == 1).all())


if __name__ == "__main__":
    unittest.main()
