"""Unit and artifact verification tests for P9 Data Analysis (python/analyze_data.py)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "python"))

import analyze_data  # noqa: E402


class TestAnalyzeDataCalculations(unittest.TestCase):
    """Unit tests for refund subtraction and grain-safe budget aggregation."""

    def test_refund_subtraction_and_no_budget_duplication(self) -> None:
        expenses = pd.DataFrame(
            [
                {
                    "transaction_id": 1,
                    "transaction_date": "2025-01-05",
                    "category": "Food",
                    "description": "Dinner",
                    "amount": 1000.00,
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": 2,
                    "transaction_date": "2025-01-12",
                    "category": "Food",
                    "description": "Snacks",
                    "amount": 500.00,
                    "payment_method": "Card",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": 3,
                    "transaction_date": "2025-01-20",
                    "category": "Food",
                    "description": "Refund - Order cancel",
                    "amount": 200.00,
                    "payment_method": "Card",
                    "transaction_type": "Refund",
                },
                {
                    "transaction_id": 4,
                    "transaction_date": "2025-02-08",
                    "category": "Travel",
                    "description": "Ticket",
                    "amount": 3000.00,
                    "payment_method": "UPI",
                    "transaction_type": "Expense",
                },
                {
                    "transaction_id": 5,
                    "transaction_date": "2025-02-18",
                    "category": "Travel",
                    "description": "Cab",
                    "amount": 1500.00,
                    "payment_method": "Cash",
                    "transaction_type": "Expense",
                },
            ]
        )
        budgets = pd.DataFrame(
            [
                {"budget_id": 1, "budget_month": "2025-01-01", "monthly_budget": 2000.00},
                {"budget_id": 2, "budget_month": "2025-02-01", "monthly_budget": 4000.00},
            ]
        )

        # Mirror load_clean_data() enrichment on synthetic frames
        expenses["tx_date"] = pd.to_datetime(expenses["transaction_date"], format="%Y-%m-%d")
        expenses["month_number"] = expenses["tx_date"].dt.month
        expenses["month_year"] = expenses["tx_date"].dt.strftime("%Y-%m")
        expenses["month_name"] = expenses["tx_date"].dt.strftime("%b")
        expenses["amount_sign"] = expenses["transaction_type"].map(analyze_data.SIGN_MAP)
        expenses["signed_amount"] = expenses["amount"] * expenses["amount_sign"]
        expenses["expense_amount"] = expenses["amount"].where(expenses["transaction_type"] == "Expense", 0.0)
        expenses["refund_amount"] = expenses["amount"].where(expenses["transaction_type"] == "Refund", 0.0)

        budgets["budget_dt"] = pd.to_datetime(budgets["budget_month"], format="%Y-%m-%d")
        budgets["month_number"] = budgets["budget_dt"].dt.month
        budgets["month_year"] = budgets["budget_dt"].dt.strftime("%Y-%m")
        budgets["month_name"] = budgets["budget_dt"].dt.strftime("%b")
        budgets["month_full_name"] = budgets["budget_dt"].dt.strftime("%B")

        monthly_df, _, _, payload = analyze_data.compute_breakdowns(expenses, budgets)
        kpis = payload["summary_kpis"]

        # Gross: 6000.00, Refunds: 200.00, Net: 5800.00
        self.assertAlmostEqual(kpis["total_expenses_inr"], 6000.00)
        self.assertAlmostEqual(kpis["total_refunds_inr"], 200.00)
        self.assertAlmostEqual(kpis["net_spending_inr"], 5800.00)
        # Budget sum must be 2000 + 4000 = 6000 (not 3*2000 + 2*4000)
        self.assertAlmostEqual(kpis["total_annual_budget_inr"], 6000.00)
        # Jan (1300 <= 2000) Within Budget, Feb (4500 > 4000) Exceeded
        self.assertEqual(kpis["budget_exceeded_months_count"], 1)
        self.assertEqual(kpis["budget_exceeded_months"], ["2025-02"])
        self.assertEqual(list(monthly_df["budget_status"]), ["Within Budget", "Exceeded"])


class TestGeneratedReportArtifacts(unittest.TestCase):
    """Read-only verification of reports/kpis.json and the 4 PNG charts."""

    def test_kpis_json_matches_live_clean_data_calculation(self) -> None:
        kpis_path = PROJECT_ROOT / "reports" / "kpis.json"
        self.assertTrue(kpis_path.exists(), "reports/kpis.json is missing")
        saved = json.loads(kpis_path.read_text(encoding="utf-8"))

        expenses, budgets = analyze_data.load_clean_data(PROJECT_ROOT / "data" / "clean")
        _, _, _, computed = analyze_data.compute_breakdowns(expenses, budgets)

        self.assertEqual(saved["summary_kpis"], computed["summary_kpis"])
        self.assertEqual(saved["summary_kpis"]["total_transactions"], 560)
        self.assertAlmostEqual(saved["summary_kpis"]["total_expenses_inr"], 819034.80)
        self.assertAlmostEqual(saved["summary_kpis"]["total_refunds_inr"], 22296.35)
        self.assertAlmostEqual(saved["summary_kpis"]["net_spending_inr"], 796738.45)
        self.assertAlmostEqual(saved["summary_kpis"]["average_monthly_net_spending_inr"], 66394.87)
        self.assertAlmostEqual(saved["summary_kpis"]["total_annual_budget_inr"], 237500.00)
        self.assertEqual(saved["summary_kpis"]["budget_exceeded_months_count"], 12)

    def test_four_chart_pngs_exist_and_valid(self) -> None:
        charts_dir = PROJECT_ROOT / "reports" / "charts"
        expected_charts = [
            "01_monthly_spending_trend.png",
            "02_category_net_spending.png",
            "03_payment_method_spending.png",
            "04_monthly_budget_vs_spending.png",
        ]
        png_signature = b"\x89PNG\r\n\x1a\n"
        for filename in expected_charts:
            chart_path = charts_dir / filename
            self.assertTrue(chart_path.exists(), f"Missing chart: {filename}")
            data = chart_path.read_bytes()
            self.assertGreater(len(data), 5000, f"Chart appears too small/empty: {filename}")
            self.assertTrue(data.startswith(png_signature), f"Invalid PNG header: {filename}")


if __name__ == "__main__":
    unittest.main()
