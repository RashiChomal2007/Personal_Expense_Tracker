"""Generate synthetic raw datasets for the Personal Expense Tracker project.

Creates:
- data/raw/expenses.csv (~600 rows covering Jan–Dec 2025, 7-column P5 schema,
  with intentional data-quality issues for the cleaning stage)
- data/raw/monthly_budgets.csv (12 clean monthly budget records for 2025)
"""

from __future__ import annotations

import calendar
import csv
import random
from datetime import date, timedelta
from pathlib import Path

RANDOM_SEED = 42
YEAR = 2025
BASE_TRANSACTIONS = 582
DUPLICATE_COUNT = 18  # 582 + 18 = 600 total rows in expenses.csv

EXPENSE_HEADERS = [
    "transaction_id",
    "transaction_date",
    "category",
    "description",
    "amount",
    "payment_method",
    "transaction_type",
]

BUDGET_HEADERS = [
    "budget_id",
    "budget_month",
    "monthly_budget",
]

CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Bills", "Others"]
PAYMENT_METHODS = ["UPI", "Cash", "Card", "Net Banking"]
PAYMENT_WEIGHTS = [0.50, 0.15, 0.25, 0.10]

CATEGORY_TEMPLATES: dict[str, tuple[list[str], tuple[float, float]]] = {
    "Food": (
        [
            "Grocery shopping",
            "Lunch at cafe",
            "Dinner order",
            "Morning coffee and snacks",
            "Vegetables and fruits",
            "Bakery items",
        ],
        (60.0, 1800.0),
    ),
    "Travel": (
        [
            "Metro card recharge",
            "Auto rickshaw fare",
            "Cab ride to office",
            "Bus ticket",
            "Fuel refill",
            "Train ticket booking",
        ],
        (40.0, 2500.0),
    ),
    "Shopping": (
        [
            "Clothing purchase",
            "Online electronics accessory",
            "Household essentials",
            "Footwear purchase",
            "Personal care items",
            "Gift item",
        ],
        (200.0, 4500.0),
    ),
    "Education": (
        [
            "Course subscription",
            "Reference textbook",
            "Exam registration fee",
            "Stationery supplies",
            "Workshop pass",
            "Online tutorial bundle",
        ],
        (150.0, 3500.0),
    ),
    "Bills": (
        [
            "Electricity bill",
            "Mobile recharge",
            "Broadband internet bill",
            "Water utility bill",
            "Cooking gas cylinder",
            "Streaming subscription",
        ],
        (199.0, 3200.0),
    ),
    "Others": (
        [
            "Pharmacy purchase",
            "Laundry service",
            "Haircut and grooming",
            "Courier charges",
            "Repair service",
            "Charity donation",
        ],
        (80.0, 1500.0),
    ),
}

REFUND_TEMPLATES: dict[str, list[str]] = {
    "Food": ["Refund - Cancelled food order", "Refund - Missing item credit"],
    "Travel": ["Refund - Cancelled train ticket", "Refund - Cab overcharge adjustment"],
    "Shopping": ["Refund - Returned clothing item", "Refund - Damaged item return"],
    "Education": ["Refund - Cancelled workshop ticket", "Refund - Duplicate course fee"],
    "Bills": ["Refund - Failed bill payment reversal"],
    "Others": ["Refund - Service cancellation credit"],
}


def random_date_in_month(rng: random.Random, year: int, month: int, month_end_only: bool = False) -> date:
    """Return a random date in the given month, optionally restricted to month-end days."""
    last_day = calendar.monthrange(year, month)[1]
    if month_end_only:
        day = rng.randint(max(28, last_day - 2), last_day)
    else:
        day = rng.randint(1, last_day)
    return date(year, month, day)


def build_monthly_budgets(rng: random.Random) -> list[dict[str, str]]:
    """Generate 12 clean monthly budget records for Jan–Dec 2025."""
    rows: list[dict[str, str]] = []
    base_budgets = [
        18000.00, 17500.00, 18500.00, 18000.00, 19000.00, 18500.00,
        20000.00, 19500.00, 20000.00, 23000.00, 24000.00, 22000.00,
    ]
    for month in range(1, 13):
        # Small deterministic variation kept rounded to nearest 500 INR
        jitter = rng.choice([-500.0, 0.0, 500.0])
        budget_value = max(10000.0, base_budgets[month - 1] + jitter)
        rows.append(
            {
                "budget_id": str(month),
                "budget_month": date(YEAR, month, 1).isoformat(),
                "monthly_budget": f"{budget_value:.2f}",
            }
        )
    return rows


def build_expenses(rng: random.Random) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Generate synthetic expense records and inject documented data-quality issues."""
    records: list[dict[str, str]] = []
    month_end_indices: set[int] = set()

    # Create 36 explicit month-end transactions (3 per month) so boundary behavior is well tested
    tx_id = 1001
    for month in range(1, 13):
        for _ in range(3):
            cat = rng.choice(CATEGORIES)
            descriptions, (low, high) = CATEGORY_TEMPLATES[cat]
            tx_date = random_date_in_month(rng, YEAR, month, month_end_only=True)
            records.append(
                {
                    "transaction_id": str(tx_id),
                    "transaction_date": tx_date.isoformat(),
                    "category": cat,
                    "description": rng.choice(descriptions),
                    "amount": f"{rng.uniform(low, high):.2f}",
                    "payment_method": rng.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS, k=1)[0],
                    "transaction_type": "Expense",
                }
            )
            month_end_indices.add(len(records) - 1)
            tx_id += 1

    # Fill the remaining base transactions evenly across 2025
    start_date = date(YEAR, 1, 1)
    days_in_year = (date(YEAR, 12, 31) - start_date).days
    while len(records) < BASE_TRANSACTIONS:
        cat = rng.choice(CATEGORIES)
        descriptions, (low, high) = CATEGORY_TEMPLATES[cat]
        tx_date = start_date + timedelta(days=rng.randint(0, days_in_year))
        if tx_date.day >= 28:
            month_end_indices.add(len(records))
        records.append(
            {
                "transaction_id": str(tx_id),
                "transaction_date": tx_date.isoformat(),
                "category": cat,
                "description": rng.choice(descriptions),
                "amount": f"{rng.uniform(low, high):.2f}",
                "payment_method": rng.choices(PAYMENT_METHODS, weights=PAYMENT_WEIGHTS, k=1)[0],
                "transaction_type": "Expense",
            }
        )
        tx_id += 1

    # Select non-overlapping pools from non-month-end records for fault injection
    clean_pool = [i for i in range(len(records)) if i not in month_end_indices]
    rng.shuffle(clean_pool)

    def take_slice(count: int) -> list[int]:
        selected = clean_pool[:count]
        del clean_pool[:count]
        return selected

    refund_indices = take_slice(28)
    missing_cat_indices = take_slice(8)
    missing_desc_indices = take_slice(8)
    invalid_date_indices = take_slice(10)
    invalid_amount_indices = take_slice(12)
    inconsistent_cat_indices = take_slice(16)
    uncategorised_indices = take_slice(10)

    # 1. Refund entries (valid positive amounts with transaction_type = Refund)
    for idx in refund_indices:
        cat = records[idx]["category"]
        _, (low, high) = CATEGORY_TEMPLATES[cat]
        refund_amt = min(high * 0.6, max(50.0, rng.uniform(low, high * 0.6)))
        records[idx]["transaction_type"] = "Refund"
        records[idx]["description"] = rng.choice(REFUND_TEMPLATES[cat])
        records[idx]["amount"] = f"{refund_amt:.2f}"

    # 2. Missing category values
    for idx in missing_cat_indices:
        records[idx]["category"] = ""

    # 3. Missing description values
    for idx in missing_desc_indices:
        records[idx]["description"] = ""

    # 4. Invalid dates
    invalid_dates = [
        "2025-02-30",
        "2025-13-05",
        "2025-04-31",
        "2025-00-12",
        "15/06/2025",
        "2025/07/40",
        "not-a-date",
        "2025-09-31",
        "",
        "32-01-2025",
    ]
    for idx, bad_date in zip(invalid_date_indices, invalid_dates):
        records[idx]["transaction_date"] = bad_date

    # 5. Invalid or non-positive amounts (negative, zero, and non-numeric)
    invalid_amounts = [
        "-150.00",
        "-420.50",
        "-85.00",
        "-1200.00",
        "-45.25",
        "0.00",
        "0",
        "0.00",
        "N/A",
        "abc",
        "free",
        "",
    ]
    for idx, bad_amt in zip(invalid_amount_indices, invalid_amounts):
        records[idx]["amount"] = bad_amt

    # 6. Inconsistent category text (casing and extra whitespace)
    inconsistent_variants = [
        "food",
        "FOOD",
        " food ",
        "Food ",
        "travel",
        "TRAVEL",
        " shopping",
        "SHOPPING",
        "education",
        "Education ",
        "bills",
        "BILLS",
        "others",
        " OTHERS ",
        "Travel ",
        "shopping ",
    ]
    for idx, variant in zip(inconsistent_cat_indices, inconsistent_variants):
        records[idx]["category"] = variant

    # 7. Uncategorised expenses
    uncategorised_labels = ["Uncategorised", "Uncategorized", "Unknown"]
    for i, idx in enumerate(uncategorised_indices):
        records[idx]["category"] = uncategorised_labels[i % len(uncategorised_labels)]

    # 8. Duplicate transaction records (exact copies of clean Expense rows)
    duplicate_candidates = [
        i for i in clean_pool if records[i]["transaction_type"] == "Expense"
    ][:DUPLICATE_COUNT]
    for idx in duplicate_candidates:
        records.append(dict(records[idx]))

    rng.shuffle(records)

    summary = {
        "total_expense_rows": len(records),
        "unique_base_rows": BASE_TRANSACTIONS,
        "duplicate_rows": len(duplicate_candidates),
        "missing_category": len(missing_cat_indices),
        "missing_description": len(missing_desc_indices),
        "invalid_dates": len(invalid_date_indices),
        "invalid_or_non_positive_amounts": len(invalid_amount_indices),
        "inconsistent_category_text": len(inconsistent_cat_indices),
        "uncategorised_entries": len(uncategorised_indices),
        "refund_entries": len(refund_indices),
        "month_end_transactions": len(month_end_indices),
    }
    return records, summary


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    """Write rows to a UTF-8 CSV file with standard headers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(RANDOM_SEED)
    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"

    expenses_path = raw_dir / "expenses.csv"
    budgets_path = raw_dir / "monthly_budgets.csv"

    budget_rows = build_monthly_budgets(rng)
    expense_rows, summary = build_expenses(rng)

    write_csv(expenses_path, EXPENSE_HEADERS, expense_rows)
    write_csv(budgets_path, BUDGET_HEADERS, budget_rows)

    print("=== Synthetic Dataset Generation Summary ===")
    print(f"Random seed                 : {RANDOM_SEED}")
    print(f"Expenses CSV                : {expenses_path}")
    print(f"Monthly Budgets CSV         : {budgets_path}")
    print(f"Monthly budgets generated   : {len(budget_rows)} rows (clean, Jan-Dec {YEAR})")
    print(f"Total expense rows generated: {summary['total_expense_rows']} rows")
    print(f"  - Unique base records     : {summary['unique_base_rows']}")
    print("Data-quality issues & test cases injected into expenses.csv:")
    print(f"  - Duplicate records       : {summary['duplicate_rows']}")
    print(f"  - Missing category        : {summary['missing_category']}")
    print(f"  - Missing description     : {summary['missing_description']}")
    print(f"  - Invalid dates           : {summary['invalid_dates']}")
    print(f"  - Invalid/non-pos amounts : {summary['invalid_or_non_positive_amounts']}")
    print(f"  - Inconsistent categories : {summary['inconsistent_category_text']}")
    print(f"  - Uncategorised entries   : {summary['uncategorised_entries']}")
    print(f"  - Refund entries          : {summary['refund_entries']}")
    print(f"  - Month-end transactions  : {summary['month_end_transactions']}")


if __name__ == "__main__":
    main()
