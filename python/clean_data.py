"""P6 Data Cleaning pipeline for Personal Expense Tracker using Pandas.

Reads raw CSVs from data/raw/, cleans and validates Expenses and Monthly Budgets,
and writes outputs to data/clean/:
- expenses_clean.csv
- expenses_rejected.csv (with rejection_reason column)
- monthly_budgets_clean.csv
- cleaning_log.csv
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pandas as pd

VALID_CATEGORIES = {"Food", "Travel", "Shopping", "Education", "Bills", "Others"}
UNCATEGORISED_ALIASES = {"uncategorised", "uncategorized", "unknown"}
VALID_PAYMENT_METHODS = {"UPI", "Cash", "Card", "Net Banking"}
VALID_TRANSACTION_TYPES = {"Expense", "Refund"}
VALID_YEAR = 2025


def is_missing(series: pd.Series) -> pd.Series:
    """Return boolean mask for NaN or empty/whitespace-only string values."""
    return series.isna() | (series.astype(str).str.strip() == "")


def clean_expenses(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, object]], Counter[str]]:
    """Clean and validate raw expense records without silently discarding rows."""
    log_entries: list[dict[str, object]] = []
    raw_count = len(raw_df)

    log_entries.append(
        {
            "step_order": 1,
            "operation": "Load raw expenses",
            "affected_records": raw_count,
            "action_taken": "Loaded raw records from data/raw/expenses.csv",
        }
    )

    # Work on string-trimmed copies while keeping an untouched copy of raw rows for rejected output
    df = raw_df.copy()

    # Step 2: Remove exact duplicate rows
    exact_dup_mask = df.duplicated(keep="first")
    duplicates_removed = int(exact_dup_mask.sum())
    df = df.loc[~exact_dup_mask].copy()
    raw_preserved = df.copy()

    log_entries.append(
        {
            "step_order": 2,
            "operation": "Remove exact duplicate rows",
            "affected_records": duplicates_removed,
            "action_taken": f"Removed {duplicates_removed} exact duplicate rows (kept first occurrence)",
        }
    )

    # Step 3 & 4: Standardise category text and handle missing / uncategorised / unknown values
    orig_cat = df["category"].fillna("").astype(str)
    cat_missing_mask = orig_cat.str.strip() == ""
    cat_trimmed_lower = orig_cat.str.strip().str.lower()
    cat_uncat_alias_mask = (~cat_missing_mask) & cat_trimmed_lower.isin(UNCATEGORISED_ALIASES)

    # Apply title-casing after trimming whitespace, then normalize uncategorised aliases & missing
    standardised_cat = orig_cat.str.strip().str.title()
    standardised_cat = standardised_cat.where(~(cat_missing_mask | cat_uncat_alias_mask), "Uncategorised")

    missing_cat_count = int(cat_missing_mask.sum())
    uncat_alias_count = int((cat_uncat_alias_mask & (orig_cat != "Uncategorised")).sum())
    total_uncat_values = int((standardised_cat == "Uncategorised").sum())
    # Count rows whose casing/whitespace changed into a standard category
    inconsistent_cat_fixed = int(
        ((~cat_missing_mask) & (~cat_uncat_alias_mask) & (orig_cat != standardised_cat)).sum()
    )

    df["category"] = standardised_cat

    log_entries.append(
        {
            "step_order": 3,
            "operation": "Standardise category casing and whitespace",
            "affected_records": inconsistent_cat_fixed,
            "action_taken": "Trimmed whitespace and applied Title Case to category values",
        }
    )
    log_entries.append(
        {
            "step_order": 4,
            "operation": "Standardise missing and uncategorised values",
            "affected_records": missing_cat_count + uncat_alias_count,
            "action_taken": (
                f"Converted {missing_cat_count} missing and {uncat_alias_count} uncategorised/unknown "
                f"entries to 'Uncategorised' ({total_uncat_values} total 'Uncategorised' rows)"
            ),
        }
    )

    # Step 5: Replace missing descriptions with "No description"
    desc_missing_mask = is_missing(df["description"])
    missing_desc_count = int(desc_missing_mask.sum())
    df["description"] = df["description"].fillna("").astype(str).str.strip()
    df.loc[desc_missing_mask, "description"] = "No description"

    log_entries.append(
        {
            "step_order": 5,
            "operation": "Fill missing descriptions",
            "affected_records": missing_desc_count,
            "action_taken": "Replaced missing descriptions with 'No description'",
        }
    )

    # Step 6: Validate transaction_date (strict YYYY-MM-DD and within 2025)
    date_str = df["transaction_date"].fillna("").astype(str).str.strip()
    date_missing_mask = date_str == ""
    parsed_dates = pd.to_datetime(date_str, format="%Y-%m-%d", errors="coerce")
    date_invalid_mask = (~date_missing_mask) & (parsed_dates.isna() | (parsed_dates.dt.year != VALID_YEAR))

    # Step 7: Validate amount (numeric and > 0)
    amt_str = df["amount"].fillna("").astype(str).str.strip()
    amt_missing_mask = amt_str == ""
    parsed_amounts = pd.to_numeric(amt_str, errors="coerce")
    amt_non_numeric_mask = (~amt_missing_mask) & parsed_amounts.isna()
    amt_non_positive_mask = (~amt_missing_mask) & (~amt_non_numeric_mask) & (parsed_amounts <= 0)

    # Step 8 & 9: Validate payment_method and transaction_type
    pm_clean = df["payment_method"].fillna("").astype(str).str.strip()
    invalid_pm_mask = ~pm_clean.isin(VALID_PAYMENT_METHODS)

    tt_clean = df["transaction_type"].fillna("").astype(str).str.strip()
    invalid_tt_mask = ~tt_clean.isin(VALID_TRANSACTION_TYPES)

    # Also guard against non-exact duplicate transaction_ids after exact dedup
    tx_id_clean = df["transaction_id"].fillna("").astype(str).str.strip()
    dup_id_mask = tx_id_clean.duplicated(keep="first")

    # Collect per-row rejection reasons so multi-issue rows are counted once as rows
    # while every validation reason is tracked separately.
    reason_columns: list[tuple[pd.Series, str]] = [
        (date_missing_mask, "Missing transaction_date"),
        (date_invalid_mask, "Invalid transaction_date"),
        (amt_missing_mask | amt_non_numeric_mask, "Non-numeric or missing amount"),
        (amt_non_positive_mask, "Non-positive amount (<= 0)"),
        (invalid_pm_mask, "Invalid payment_method"),
        (invalid_tt_mask, "Invalid transaction_type"),
        (dup_id_mask, "Duplicate transaction_id"),
    ]

    row_reasons: list[list[str]] = [[] for _ in range(len(df))]
    reason_counts: Counter[str] = Counter()

    for mask, label in reason_columns:
        flagged = mask.to_numpy()
        count = int(flagged.sum())
        if count > 0:
            reason_counts[label] = count
        for pos, is_bad in enumerate(flagged):
            if is_bad:
                row_reasons[pos].append(label)

    rejected_mask = pd.Series([len(r) > 0 for r in row_reasons], index=df.index)
    valid_mask = ~rejected_mask

    # Build rejected DataFrame using preserved raw values + rejection_reason
    rejected_df = raw_preserved.loc[rejected_mask].copy()
    rejected_df["rejection_reason"] = ["; ".join(r) for r, bad in zip(row_reasons, rejected_mask) if bad]

    # Build clean DataFrame with standardised types/values
    clean_df = df.loc[valid_mask].copy()
    clean_df["transaction_id"] = pd.to_numeric(clean_df["transaction_id"], errors="raise").astype(int)
    clean_df["transaction_date"] = parsed_dates.loc[valid_mask].dt.strftime("%Y-%m-%d")
    clean_df["amount"] = parsed_amounts.loc[valid_mask].round(2)
    clean_df["payment_method"] = pm_clean.loc[valid_mask]
    clean_df["transaction_type"] = tt_clean.loc[valid_mask]

    # Sort clean rows chronologically by transaction_date then transaction_id
    clean_df = clean_df.sort_values(by=["transaction_date", "transaction_id"]).reset_index(drop=True)
    rejected_df = rejected_df.reset_index(drop=True)

    valid_refunds = int((clean_df["transaction_type"] == "Refund").sum())
    valid_expenses = int((clean_df["transaction_type"] == "Expense").sum())

    log_entries.append(
        {
            "step_order": 6,
            "operation": "Validate transaction_date",
            "affected_records": int((date_missing_mask | date_invalid_mask).sum()),
            "action_taken": "Moved rows with missing or invalid dates to expenses_rejected.csv",
        }
    )
    log_entries.append(
        {
            "step_order": 7,
            "operation": "Validate amount",
            "affected_records": int((amt_missing_mask | amt_non_numeric_mask | amt_non_positive_mask).sum()),
            "action_taken": "Moved rows with non-numeric, missing, zero, or negative amounts to expenses_rejected.csv",
        }
    )
    log_entries.append(
        {
            "step_order": 8,
            "operation": "Validate payment_method and transaction_type",
            "affected_records": int((invalid_pm_mask | invalid_tt_mask).sum()),
            "action_taken": (
                f"Checked against allowed payment methods and types; preserved {valid_refunds} valid Refund "
                f"and {valid_expenses} valid Expense records"
            ),
        }
    )
    log_entries.append(
        {
            "step_order": 9,
            "operation": "Separate valid and rejected records",
            "affected_records": len(rejected_df),
            "action_taken": (
                f"Saved {len(clean_df)} valid rows to expenses_clean.csv and "
                f"{len(rejected_df)} rejected rows to expenses_rejected.csv"
            ),
        }
    )

    return clean_df, rejected_df, log_entries, reason_counts


def clean_monthly_budgets(raw_budgets: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Validate monthly budgets and return a clean copy plus a log entry."""
    budgets = raw_budgets.copy()
    budgets["budget_id"] = pd.to_numeric(budgets["budget_id"], errors="raise").astype(int)
    parsed_months = pd.to_datetime(budgets["budget_month"], format="%Y-%m-%d", errors="raise")
    budgets["budget_month"] = parsed_months.dt.strftime("%Y-%m-%d")
    budgets["monthly_budget"] = pd.to_numeric(budgets["monthly_budget"], errors="raise").round(2)

    if budgets["budget_id"].duplicated().any():
        raise ValueError("Duplicate budget_id found in monthly_budgets.csv")
    if (budgets["monthly_budget"] <= 0).any():
        raise ValueError("Non-positive monthly_budget found in monthly_budgets.csv")
    if not (parsed_months.dt.day == 1).all():
        raise ValueError("budget_month must be the first day of the month")

    budgets = budgets.sort_values(by="budget_month").reset_index(drop=True)
    log_entry = {
        "step_order": 10,
        "operation": "Validate and copy monthly budgets",
        "affected_records": len(budgets),
        "action_taken": "Validated 12 clean budget records and saved to monthly_budgets_clean.csv",
    }
    return budgets, log_entry


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"
    clean_dir = project_root / "data" / "clean"
    clean_dir.mkdir(parents=True, exist_ok=True)

    # Read raw CSVs as strings first so malformed values are preserved verbatim for rejection logging
    raw_expenses = pd.read_csv(raw_dir / "expenses.csv", dtype=str, keep_default_na=False)
    raw_budgets = pd.read_csv(raw_dir / "monthly_budgets.csv", dtype=str, keep_default_na=False)

    clean_exp_df, rejected_exp_df, log_entries, reason_counts = clean_expenses(raw_expenses)
    clean_bud_df, budget_log_entry = clean_monthly_budgets(raw_budgets)
    log_entries.append(budget_log_entry)

    log_df = pd.DataFrame(log_entries)

    expenses_clean_path = clean_dir / "expenses_clean.csv"
    expenses_rejected_path = clean_dir / "expenses_rejected.csv"
    budgets_clean_path = clean_dir / "monthly_budgets_clean.csv"
    cleaning_log_path = clean_dir / "cleaning_log.csv"

    clean_exp_df.to_csv(expenses_clean_path, index=False, float_format="%.2f")
    rejected_exp_df.to_csv(expenses_rejected_path, index=False)
    clean_bud_df.to_csv(budgets_clean_path, index=False, float_format="%.2f")
    log_df.to_csv(cleaning_log_path, index=False)

    duplicates_removed = int(log_entries[1]["affected_records"])
    expense_rows = int((clean_exp_df["transaction_type"] == "Expense").sum())
    refund_rows = int((clean_exp_df["transaction_type"] == "Refund").sum())
    total_expenses_inr = float(clean_exp_df.loc[clean_exp_df["transaction_type"] == "Expense", "amount"].sum())
    total_refunds_inr = float(clean_exp_df.loc[clean_exp_df["transaction_type"] == "Refund", "amount"].sum())
    net_spending_inr = total_expenses_inr - total_refunds_inr

    print("=== P6 Data Cleaning Before-and-After Summary ===")
    print(f"Raw expense rows            : {len(raw_expenses)}")
    print(f"Exact duplicates removed    : {duplicates_removed}")
    print(f"Rows after deduplication    : {len(raw_expenses) - duplicates_removed}")
    print(f"Cleaned valid expense rows  : {len(clean_exp_df)} (Expense: {expense_rows}, Refund: {refund_rows})")
    print(f"Rejected expense rows       : {len(rejected_exp_df)}")
    print(f"Clean monthly budget rows   : {len(clean_bud_df)}")
    print("Rejection reason counts (non-exclusive; a row may have multiple issues):")
    for reason, count in reason_counts.items():
        print(f"  - {reason}: {count}")
    print("Cleaned financial totals (INR):")
    print(f"  - Total Expenses          : {total_expenses_inr:,.2f}")
    print(f"  - Total Refunds           : {total_refunds_inr:,.2f}")
    print(f"  - Net Spending            : {net_spending_inr:,.2f}")
    print("Outputs written to:")
    print(f"  - {expenses_clean_path}")
    print(f"  - {expenses_rejected_path}")
    print(f"  - {budgets_clean_path}")
    print(f"  - {cleaning_log_path}")


if __name__ == "__main__":
    main()
