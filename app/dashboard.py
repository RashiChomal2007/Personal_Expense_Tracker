
import streamlit as st
import pandas as pd
from pathlib import Path

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM DASHBOARD DESIGN
# ==========================================

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #f3f6fc;
}

/* Main title */
h1 {
    color: #14213d !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #1d3557 !important;
    font-weight: 700 !important;
}

/* KPI cards */
[data-testid="stMetric"] {
    background-color: #ffffff;
    padding: 22px;
    border-radius: 14px;
    border: 1px solid #d5deeb;
    box-shadow: 0 3px 10px rgba(0,0,0,0.06);
}

/* KPI labels */
[data-testid="stMetricLabel"] {
    color: #26364b !important;
    font-size: 15px !important;
    font-weight: 700 !important;
}

/* KPI values */
[data-testid="stMetricValue"] {
    color: #101d35 !important;
    font-size: 27px !important;
    font-weight: 900 !important;
}

/* KPI delta */
[data-testid="stMetricDelta"] {
    color: #166534 !important;
    font-weight: 700 !important;
}

/* Normal text */
.stMarkdown p, .stCaption {
    color: #344054;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #14213d;
}

[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

/* Data tables */
[data-testid="stDataFrame"] {
    background-color: #ffffff;
    border-radius: 10px;
}

/* Dividers */
hr {
    border-color: #d5deeb;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# LOAD PROJECT DATA
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent


@st.cache_data
def load_data():

    expenses = pd.read_csv(
        BASE_DIR / "data" / "clean" / "expenses_clean.csv"
    )

    budgets = pd.read_csv(
        BASE_DIR / "data" / "clean" / "monthly_budgets_clean.csv"
    )

    expenses["transaction_date"] = pd.to_datetime(
        expenses["transaction_date"]
    )

    budgets["budget_month"] = pd.to_datetime(
        budgets["budget_month"]
    )

    expenses["month"] = (
        expenses["transaction_date"]
        .dt.to_period("M").astype(str)
    )

    budgets["month"] = (
        budgets["budget_month"]
        .dt.to_period("M").astype(str)
    )

    return expenses, budgets


try:
    df, budgets = load_data()

except Exception as error:
    st.error(f"Unable to load project data: {error}")
    st.stop()


# ==========================================
# CALCULATE FINANCIAL KPIs
# ==========================================

expenses_only = df[
    df["transaction_type"] == "Expense"
]

refunds_only = df[
    df["transaction_type"] == "Refund"
]

total_expenses = expenses_only["amount"].sum()

total_refunds = refunds_only["amount"].sum()

net_spending = total_expenses - total_refunds

average_monthly = net_spending / 12

total_budget = budgets["monthly_budget"].sum()


# ==========================================
# MONTHLY SPENDING CALCULATION
# ==========================================

monthly = df.pivot_table(
    index="month",
    columns="transaction_type",
    values="amount",
    aggfunc="sum",
    fill_value=0
).reset_index()

if "Expense" not in monthly.columns:
    monthly["Expense"] = 0

if "Refund" not in monthly.columns:
    monthly["Refund"] = 0

monthly["Net Spending"] = (
    monthly["Expense"] - monthly["Refund"]
)

monthly = monthly.merge(
    budgets[["month", "monthly_budget"]],
    on="month",
    how="left"
)

monthly["monthly_budget"] = (
    monthly["monthly_budget"].fillna(0)
)

monthly["Budget Difference"] = (
    monthly["monthly_budget"] - monthly["Net Spending"]
)

monthly = monthly.sort_values("month")


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("💰 EXPENSE TRACKER")

st.sidebar.caption("Spend Smart, Live Better!")

st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Overview",
        "Category Analysis",
        "Payment Analysis",
        "Budget Monitoring",
        "Transactions"
    ]
)

st.sidebar.divider()

st.sidebar.write("📅 Financial Year: 2025")

st.sidebar.write(
    f"📊 Total Transactions: {len(df)}"
)

st.sidebar.write(
    f"💵 Annual Budget: ₹{total_budget:,.0f}"
)


# ==========================================
# DASHBOARD HEADER
# ==========================================

st.title("💰 Personal Expense Tracker")

st.markdown(
    "### Your Personal Finance & Budget Management Dashboard"
)

st.caption(
    "Analyze spending, monitor budgets and understand your financial habits."
)

st.divider()


# ==========================================
# PAGE 1: OVERVIEW
# ==========================================

if page == "Overview":

    st.subheader("📊 Financial Overview")

    # KPI cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Expenses",
        f"₹{total_expenses:,.2f}"
    )

    col2.metric(
        "Total Refunds",
        f"₹{total_refunds:,.2f}"
    )

    col3.metric(
        "Net Spending",
        f"₹{net_spending:,.2f}"
    )

    col4.metric(
        "Average Monthly Spending",
        f"₹{average_monthly:,.2f}"
    )

    st.divider()

    # Monthly trend and category analysis

    left, right = st.columns(2)

    with left:

        st.subheader("📈 Monthly Spending Trend")

        st.line_chart(
            monthly.set_index("month")[
                ["Net Spending"]
            ]
        )

    with right:

        st.subheader("🛒 Category-wise Spending")

        category_data = (
            expenses_only.groupby("category")["amount"]
            .sum()
            .sort_values(ascending=False)
        )

        st.bar_chart(category_data)

    st.divider()

    # Payment method analysis

    st.subheader("💳 Payment Method Analysis")

    payment_data = (
        expenses_only.groupby("payment_method")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(payment_data)

    st.divider()

    # Insights

    st.subheader("💡 Key Financial Insights")

    top_category = category_data.idxmax()

    top_payment = payment_data.idxmax()

    insight1, insight2 = st.columns(2)

    with insight1:
        st.info(
            f"🏆 Highest spending category: {top_category}"
        )

    with insight2:
        st.info(
            f"💳 Most-used payment method by spending: {top_payment}"
        )

    st.success(
        f"Total net spending for 2025: ₹{net_spending:,.2f}"
    )


# ==========================================
# PAGE 2: CATEGORY ANALYSIS
# ==========================================

elif page == "Category Analysis":

    st.subheader("🛒 Category-wise Expense Analysis")

    category_data = (
        expenses_only.groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(category_data)

    st.subheader("Category Summary")

    category_table = category_data.reset_index()

    category_table.columns = [
        "Category",
        "Total Spending"
    ]

    category_table["Percentage"] = (
        category_table["Total Spending"]
        / total_expenses * 100
    ).round(2)

    st.dataframe(
        category_table,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# PAGE 3: PAYMENT ANALYSIS
# ==========================================

elif page == "Payment Analysis":

    st.subheader("💳 Payment Method Analysis")

    payment_data = (
        expenses_only.groupby("payment_method")["amount"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(payment_data)

    payment_table = payment_data.reset_index()

    payment_table.columns = [
        "Payment Method",
        "Total Spending"
    ]

    payment_table["Percentage"] = (
        payment_table["Total Spending"]
        / total_expenses * 100
    ).round(2)

    st.subheader("Payment Summary")

    st.dataframe(
        payment_table,
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# PAGE 4: BUDGET MONITORING
# ==========================================

elif page == "Budget Monitoring":

    st.subheader("📅 Monthly Budget Monitoring")

    budget_col, spending_col = st.columns(2)

    budget_col.metric(
        "Total Annual Budget",
        f"₹{total_budget:,.2f}"
    )

    spending_col.metric(
        "Total Net Spending",
        f"₹{net_spending:,.2f}"
    )

    st.divider()

    st.subheader("Budget vs Actual Spending")

    st.bar_chart(
        monthly.set_index("month")[
            ["monthly_budget", "Net Spending"]
        ]
    )

    st.subheader("Monthly Budget Details")

    budget_table = monthly[
        [
            "month",
            "monthly_budget",
            "Net Spending",
            "Budget Difference"
        ]
    ].copy()

    budget_table.columns = [
        "Month",
        "Monthly Budget",
        "Net Spending",
        "Remaining Budget"
    ]

    st.dataframe(
        budget_table,
        use_container_width=True,
        hide_index=True
    )

    exceeded = (
        monthly["Budget Difference"] < 0
    ).sum()

    st.warning(
        f"Budget exceeded in {exceeded} out of 12 months."
    )


# ==========================================
# PAGE 5: TRANSACTION RECORDS
# ==========================================

elif page == "Transactions":

    st.subheader("📋 Transaction Records")

    # Category filter

    categories = (
        ["All"]
        + sorted(df["category"].dropna().unique().tolist())
    )

    selected_category = st.selectbox(
        "Filter by Category",
        categories
    )

    # Transaction type filter

    types = ["All"] + sorted(
        df["transaction_type"].dropna().unique().tolist()
    )

    selected_type = st.selectbox(
        "Filter by Transaction Type",
        types
    )

    filtered = df.copy()

    if selected_category != "All":

        filtered = filtered[
            filtered["category"] == selected_category
        ]

    if selected_type != "All":

        filtered = filtered[
            filtered["transaction_type"] == selected_type
        ]

    st.write(
        f"Showing {len(filtered)} transactions"
    )

    st.dataframe(
        filtered.sort_values(
            "transaction_date",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.markdown(
    "<center>Personal Expense Tracker | Data Analytics Project | 2025</center>",
    unsafe_allow_html=True
)
