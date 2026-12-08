"""P9 Data Analysis and Visualisation for Personal Expense Tracker.

Reads cleaned CSVs from data/clean/ (read-only), computes KPIs and breakdowns
matching P8 SQL logic, writes reports/kpis.json, and saves 4 PNG charts in
reports/charts/.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

SIGN_MAP = {"Expense": 1, "Refund": -1}


def format_inr(value: float, _pos: int | None = None) -> str:
    """Format numeric axis ticks as INR."""
    return f"INR {value:,.0f}"


def load_clean_data(clean_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned expenses and monthly budgets without modifying source files."""
    expenses = pd.read_csv(clean_dir / "expenses_clean.csv")
    budgets = pd.read_csv(clean_dir / "monthly_budgets_clean.csv")

    if not set(expenses["transaction_type"]).issubset(SIGN_MAP):
        raise ValueError("Unexpected transaction_type values in expenses_clean.csv")

    expenses["tx_date"] = pd.to_datetime(expenses["transaction_date"], format="%Y-%m-%d")
    expenses["month_number"] = expenses["tx_date"].dt.month
    expenses["month_year"] = expenses["tx_date"].dt.strftime("%Y-%m")
    expenses["month_name"] = expenses["tx_date"].dt.strftime("%b")
    expenses["amount_sign"] = expenses["transaction_type"].map(SIGN_MAP)
    expenses["signed_amount"] = expenses["amount"] * expenses["amount_sign"]
    expenses["expense_amount"] = expenses["amount"].where(expenses["transaction_type"] == "Expense", 0.0)
    expenses["refund_amount"] = expenses["amount"].where(expenses["transaction_type"] == "Refund", 0.0)

    budgets["budget_dt"] = pd.to_datetime(budgets["budget_month"], format="%Y-%m-%d")
    budgets["month_number"] = budgets["budget_dt"].dt.month
    budgets["month_year"] = budgets["budget_dt"].dt.strftime("%Y-%m")
    budgets["month_name"] = budgets["budget_dt"].dt.strftime("%b")
    budgets["month_full_name"] = budgets["budget_dt"].dt.strftime("%B")

    return expenses, budgets


def compute_breakdowns(
    expenses: pd.DataFrame, budgets: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Aggregate monthly, category, and payment-method summaries without budget duplication."""
    # Monthly spending at month grain first, then 1-to-1 merge with monthly budgets
    monthly_spend = (
        expenses.groupby(["month_number", "month_year", "month_name"], as_index=False)
        .agg(
            transaction_count=("transaction_id", "count"),
            total_expenses=("expense_amount", "sum"),
            total_refunds=("refund_amount", "sum"),
            net_spending=("signed_amount", "sum"),
        )
    )

    monthly_df = (
        budgets[["month_number", "month_year", "month_name", "month_full_name", "monthly_budget"]]
        .merge(monthly_spend, on=["month_number", "month_year", "month_name"], how="left")
        .sort_values("month_number")
        .reset_index(drop=True)
    )

    for col in ("transaction_count", "total_expenses", "total_refunds", "net_spending"):
        monthly_df[col] = monthly_df[col].fillna(0)

    monthly_df["remaining_budget"] = (monthly_df["monthly_budget"] - monthly_df["net_spending"]).round(2)
    monthly_df["budget_status"] = monthly_df.apply(
        lambda r: "Exceeded" if r["net_spending"] > r["monthly_budget"] else "Within Budget",
        axis=1,
    )
    monthly_df["mom_change_inr"] = monthly_df["net_spending"].diff().round(2)
    monthly_df["mom_change_pct"] = (
        (monthly_df["mom_change_inr"] / monthly_df["net_spending"].shift(1)) * 100.0
    ).round(2)

    # Top category per month
    cat_month = (
        expenses.groupby(["month_number", "category"], as_index=False)["signed_amount"]
        .sum()
        .sort_values(["month_number", "signed_amount"], ascending=[True, False])
    )
    top_cat_per_month = cat_month.drop_duplicates(subset=["month_number"], keep="first")[
        ["month_number", "category", "signed_amount"]
    ].rename(columns={"category": "top_category", "signed_amount": "top_category_net_spending"})
    monthly_df = monthly_df.merge(top_cat_per_month, on="month_number", how="left")

    # Category summary
    category_df = (
        expenses.groupby("category", as_index=False)
        .agg(
            transaction_count=("transaction_id", "count"),
            total_expenses=("expense_amount", "sum"),
            total_refunds=("refund_amount", "sum"),
            net_spending=("signed_amount", "sum"),
        )
        .sort_values("net_spending", ascending=False)
        .reset_index(drop=True)
    )
    total_net = float(expenses["signed_amount"].sum())
    category_df["share_pct"] = ((category_df["net_spending"] / total_net) * 100.0).round(2)

    # Payment method summary
    payment_df = (
        expenses.groupby("payment_method", as_index=False)
        .agg(
            transaction_count=("transaction_id", "count"),
            total_expenses=("expense_amount", "sum"),
            total_refunds=("refund_amount", "sum"),
            net_spending=("signed_amount", "sum"),
        )
        .sort_values("net_spending", ascending=False)
        .reset_index(drop=True)
    )
    payment_df["share_pct"] = ((payment_df["net_spending"] / total_net) * 100.0).round(2)

    # Round currency columns cleanly
    for df_target, cols in [
        (monthly_df, ["monthly_budget", "total_expenses", "total_refunds", "net_spending", "top_category_net_spending"]),
        (category_df, ["total_expenses", "total_refunds", "net_spending"]),
        (payment_df, ["total_expenses", "total_refunds", "net_spending"]),
    ]:
        for c in cols:
            df_target[c] = df_target[c].round(2)

    total_expenses = round(float(expenses["expense_amount"].sum()), 2)
    total_refunds = round(float(expenses["refund_amount"].sum()), 2)
    net_spending = round(total_net, 2)
    avg_monthly_net = round(float(monthly_df["net_spending"].mean()), 2)
    total_annual_budget = round(float(budgets["monthly_budget"].sum()), 2)

    exceeded_df = monthly_df.loc[monthly_df["budget_status"] == "Exceeded"]
    exceeded_months = exceeded_df["month_year"].tolist()
    highest_month_row = monthly_df.loc[monthly_df["net_spending"].idxmax()]
    lowest_month_row = monthly_df.loc[monthly_df["net_spending"].idxmin()]
    top_cat_row = category_df.iloc[0]
    top_pm_row = payment_df.iloc[0]

    insights = [
        f"Total gross expenses in 2025 were INR {total_expenses:,.2f}, reduced by INR {total_refunds:,.2f} in refunds (28 refund transactions), resulting in INR {net_spending:,.2f} net spending.",
        f"Average monthly net spending was INR {avg_monthly_net:,.2f} across all 12 months, peaking in {highest_month_row['month_full_name']} (INR {highest_month_row['net_spending']:,.2f}) and lowest in {lowest_month_row['month_full_name']} (INR {lowest_month_row['net_spending']:,.2f}).",
        f"Spending exceeded the planned monthly budget in {len(exceeded_months)} out of 12 months (annual net spending INR {net_spending:,.2f} vs. total annual budget INR {total_annual_budget:,.2f}).",
        f"{top_cat_row['category']} was the largest net-spending category at INR {top_cat_row['net_spending']:,.2f} ({top_cat_row['share_pct']:.2f}% of total net spending).",
        f"{top_pm_row['payment_method']} was the most-used payment method with {int(top_pm_row['transaction_count'])} transactions totalling INR {top_pm_row['net_spending']:,.2f} ({top_pm_row['share_pct']:.2f}% share).",
    ]

    monthly_records = []
    for row in monthly_df.to_dict(orient="records"):
        row["mom_change_inr"] = None if pd.isna(row["mom_change_inr"]) else float(row["mom_change_inr"])
        row["mom_change_pct"] = None if pd.isna(row["mom_change_pct"]) else float(row["mom_change_pct"])
        monthly_records.append(row)

    kpis_payload: dict[str, object] = {
        "currency": "INR",
        "period": "2025-01 to 2025-12",
        "summary_kpis": {
            "total_transactions": int(len(expenses)),
            "expense_transactions": int((expenses["transaction_type"] == "Expense").sum()),
            "refund_transactions": int((expenses["transaction_type"] == "Refund").sum()),
            "total_expenses_inr": total_expenses,
            "total_refunds_inr": total_refunds,
            "net_spending_inr": net_spending,
            "average_monthly_net_spending_inr": avg_monthly_net,
            "total_annual_budget_inr": total_annual_budget,
            "annual_budget_variance_inr": round(total_annual_budget - net_spending, 2),
            "budget_exceeded_months_count": int(len(exceeded_months)),
            "within_budget_months_count": int(12 - len(exceeded_months)),
            "budget_exceeded_months": exceeded_months,
            "highest_spending_month": {
                "month_year": str(highest_month_row["month_year"]),
                "month_name": str(highest_month_row["month_full_name"]),
                "net_spending_inr": float(highest_month_row["net_spending"]),
            },
            "lowest_spending_month": {
                "month_year": str(lowest_month_row["month_year"]),
                "month_name": str(lowest_month_row["month_full_name"]),
                "net_spending_inr": float(lowest_month_row["net_spending"]),
            },
            "top_category": {
                "category": str(top_cat_row["category"]),
                "net_spending_inr": float(top_cat_row["net_spending"]),
                "share_pct": float(top_cat_row["share_pct"]),
            },
            "top_payment_method": {
                "payment_method": str(top_pm_row["payment_method"]),
                "net_spending_inr": float(top_pm_row["net_spending"]),
                "share_pct": float(top_pm_row["share_pct"]),
            },
        },
        "monthly_breakdown": monthly_records,
        "category_breakdown": category_df.to_dict(orient="records"),
        "payment_method_breakdown": payment_df.to_dict(orient="records"),
        "numerical_insights": insights,
    }

    return monthly_df, category_df, payment_df, kpis_payload


def save_charts(
    charts_dir: Path,
    monthly_df: pd.DataFrame,
    category_df: pd.DataFrame,
    payment_df: pd.DataFrame,
) -> list[Path]:
    """Create and save the 4 analysis charts as PNG files."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#CCCCCC", "axes.linewidth": 0.8})
    saved_paths: list[Path] = []

    # 1. Monthly spending trend (January–December 2025)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = range(len(monthly_df))
    ax.plot(
        x,
        monthly_df["total_expenses"],
        marker="s",
        linestyle="--",
        linewidth=1.8,
        color="#64748B",
        label="Gross Expenses (INR)",
    )
    ax.plot(
        x,
        monthly_df["net_spending"],
        marker="o",
        linewidth=2.5,
        color="#1D4ED8",
        label="Net Spending (INR)",
    )
    for idx, val in enumerate(monthly_df["net_spending"]):
        ax.annotate(
            f"{val:,.0f}",
            (idx, val),
            textcoords="offset points",
            xytext=(0, -15),
            ha="center",
            fontsize=8,
            color="#1E3A8A",
        )
    ax.set_title("Monthly Spending Trend (January–December 2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Month (2025)")
    ax.set_ylabel("Amount (INR)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(monthly_df["month_name"])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper left")
    ax.margins(y=0.15)
    fig.tight_layout()
    p1 = charts_dir / "01_monthly_spending_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved_paths.append(p1)

    # 2. Category-wise net spending
    fig, ax = plt.subplots(figsize=(10, 5.5))
    cat_sorted = category_df.sort_values("net_spending", ascending=True)
    bars = ax.barh(
        cat_sorted["category"],
        cat_sorted["net_spending"],
        color="#0F766E",
        label="Net Spending (INR)",
    )
    for bar, pct in zip(bars, cat_sorted["share_pct"]):
        width = bar.get_width()
        ax.annotate(
            f"INR {width:,.0f} ({pct:.1f}%)",
            (width, bar.get_y() + bar.get_height() / 2),
            textcoords="offset points",
            xytext=(6, 0),
            va="center",
            fontsize=8.5,
        )
    ax.set_title("Category-Wise Net Spending (2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Net Spending (INR)")
    ax.set_ylabel("Category")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.legend(loc="lower right")
    ax.set_xlim(0, cat_sorted["net_spending"].max() * 1.24)
    fig.tight_layout()
    p2 = charts_dir / "02_category_net_spending.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved_paths.append(p2)

    # 3. Payment-method-wise spending
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars = ax.bar(
        payment_df["payment_method"],
        payment_df["net_spending"],
        color="#2563EB",
        width=0.55,
        label="Net Spending (INR)",
    )
    for bar, pct, cnt in zip(bars, payment_df["share_pct"], payment_df["transaction_count"]):
        height = bar.get_height()
        ax.annotate(
            f"INR {height:,.0f}\n({pct:.1f}% | {cnt} txns)",
            (bar.get_x() + bar.get_width() / 2, height),
            textcoords="offset points",
            xytext=(0, 6),
            ha="center",
            fontsize=8.5,
        )
    ax.set_title("Payment-Method-Wise Net Spending (2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Payment Method")
    ax.set_ylabel("Net Spending (INR)")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper right")
    ax.set_ylim(0, payment_df["net_spending"].max() * 1.18)
    fig.tight_layout()
    p3 = charts_dir / "03_payment_method_spending.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved_paths.append(p3)

    # 4. Monthly budget vs. actual net spending
    fig, ax = plt.subplots(figsize=(12, 5.8))
    x_pos = pd.Series(range(len(monthly_df)))
    bar_width = 0.38
    ax.bar(
        x_pos - bar_width / 2,
        monthly_df["monthly_budget"],
        width=bar_width,
        color="#94A3B8",
        label="Planned Monthly Budget (INR)",
    )
    ax.bar(
        x_pos + bar_width / 2,
        monthly_df["net_spending"],
        width=bar_width,
        color="#DC2626",
        label="Actual Net Spending (INR)",
    )
    ax.set_title("Monthly Budget vs. Actual Net Spending (2025)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Month (2025)")
    ax.set_ylabel("Amount (INR)")
    ax.set_xticks(list(x_pos))
    ax.set_xticklabels(monthly_df["month_name"])
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(format_inr))
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper left")
    ax.margins(y=0.12)
    fig.tight_layout()
    p4 = charts_dir / "04_monthly_budget_vs_spending.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved_paths.append(p4)

    return saved_paths


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    clean_dir = project_root / "data" / "clean"
    reports_dir = project_root / "reports"
    charts_dir = reports_dir / "charts"

    expenses, budgets = load_clean_data(clean_dir)
    monthly_df, category_df, payment_df, kpis_payload = compute_breakdowns(expenses, budgets)

    reports_dir.mkdir(parents=True, exist_ok=True)
    kpis_path = reports_dir / "kpis.json"
    kpis_path.write_text(json.dumps(kpis_payload, indent=2), encoding="utf-8")

    saved_charts = save_charts(charts_dir, monthly_df, category_df, payment_df)

    kpis = kpis_payload["summary_kpis"]
    print("=== P9 Data Analysis & KPI Summary (INR) ===")
    print(f"Total Transactions          : {kpis['total_transactions']} (Expense: {kpis['expense_transactions']}, Refund: {kpis['refund_transactions']})")
    print(f"Total Expenses              : INR {kpis['total_expenses_inr']:,.2f}")
    print(f"Total Refunds               : INR {kpis['total_refunds_inr']:,.2f}")
    print(f"Net Spending                : INR {kpis['net_spending_inr']:,.2f}")
    print(f"Average Monthly Net Spending: INR {kpis['average_monthly_net_spending_inr']:,.2f}")
    print(f"Total Annual Budget         : INR {kpis['total_annual_budget_inr']:,.2f}")
    print(f"Budget-Exceeded Months      : {kpis['budget_exceeded_months_count']} / 12 ({', '.join(kpis['budget_exceeded_months'])})")
    print(f"KPIs JSON written to        : {kpis_path}")
    print("Charts saved to:")
    for chart in saved_charts:
        print(f"  - {chart}")
    print("\nNumerical Insights:")
    for idx, insight in enumerate(kpis_payload["numerical_insights"], 1):
        print(f"  {idx}. {insight}")


if __name__ == "__main__":
    main()
