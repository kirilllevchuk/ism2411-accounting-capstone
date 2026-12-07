"""
ISM2411 Capstone - Accounts Payable Ledger Analysis
Author: Kirill Levchuk
Date: December 6, 2026

Business Questions:
1. Which vendors account for the largest share of the company's recorded invoice amount?
2. Which vendors have the highest percentage of invoices paid after their payment terms?
3. How many exact duplicate invoice entries are present, and what dollar amount do they represent?
4. How does the company's recorded invoice amount change from month to month?

AI Disclosure:
AI assistance was used to help structure the analysis and prepare report wording.
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# Use paths relative to this script so the project runs from a fresh download.
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "capstone_accounting.csv"
CHART_DIR = BASE_DIR / "charts"
CLEAN_FILE = BASE_DIR / "data" / "clean_data.csv"
CHART_DIR.mkdir(parents=True, exist_ok=True)

# Consistent chart formatting.
plt.rcParams.update({
    "figure.figsize": (10, 6),
    "axes.titlesize": 14,
    "axes.labelsize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def currency_axis(value, _position):
    """Format chart tick labels as compact dollar values."""
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.0f}K"
    return f"${value:,.0f}"


def save_chart(fig, filename):
    """Save each chart before displaying it, as required by the assignment."""
    output_path = CHART_DIR / filename
    fig.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    # Show interactively when a GUI backend is available; skip display in headless runs.
    if "agg" not in plt.get_backend().lower():
        plt.show()
    plt.close(fig)
    print(f"Saved chart: {output_path.relative_to(BASE_DIR)}")


# ── 1. LOAD ────────────────────────────────────────────────────────────────
if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Could not find {DATA_FILE}. Keep capstone_accounting.csv inside the data folder."
    )

raw_df = pd.read_csv(DATA_FILE)
print("Raw shape:", raw_df.shape)
print(raw_df.head())
raw_df.info()
print("\nMissing values before cleaning:")
print(raw_df.isnull().sum())
print("\nRaw descriptive statistics:")
print(raw_df.describe(include="all"))

# Keep an untouched copy for documenting and measuring cleaning decisions.
df = raw_df.copy()

# ── 2. CLEAN ───────────────────────────────────────────────────────────────
# Standardize column names so they are easy to reference in Python.
df.columns = df.columns.str.strip().str.lower().str.replace(r"\s+", "_", regex=True)

# Parse mixed date formats (ISO, slash-formatted, and month-name dates).
# Invalid text, impossible dates, and blanks become NaT; these invoices remain
# in the ledger for non-date analyses and are excluded only from monthly charts.
df["invoice_date"] = pd.to_datetime(
    df["invoice_date"], errors="coerce", format="mixed"
)

# Remove dollar signs and commas, then convert the amount field to a number.
# Negative values are retained because they can represent credits or adjustments.
amount_text = (
    df["amount"].astype("string")
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .str.strip()
)
# Also handle accounting-style parentheses if they appear in a future copy.
amount_text = amount_text.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
df["amount"] = pd.to_numeric(amount_text, errors="coerce")
if df["amount"].isna().any():
    bad_amounts = raw_df.loc[df["amount"].isna(), "Amount"].astype(str).unique()
    raise ValueError(f"Some Amount values could not be converted: {bad_amounts[:10]}")

# Standardize category capitalization and surrounding whitespace first.
df["expense_category"] = df["expense_category"].astype("string").str.strip().str.title()
# Correct the two remaining misspellings found in value_counts().
df["expense_category"] = df["expense_category"].replace({
    "Sofware": "Software",
    "Office Suplies": "Office Supplies",
})

# Make missing departments visible without inventing a department assignment.
df["department"] = df["department"].fillna("Unknown")

# Convert Days To Pay to numeric. The value 9999 is an impossible placeholder,
# so it is treated as missing rather than as a real payment duration.
df["days_to_pay"] = pd.to_numeric(df["days_to_pay"], errors="coerce")
df.loc[df["days_to_pay"] == 9999, "days_to_pay"] = np.nan

# Keep invoice rows even when date or payment-duration fields are unavailable.
# Those rows can still contribute to vendor-spend and duplicate-entry analyses.
# Remove only exact duplicate records; 40 repeated copies were identified.
duplicate_mask = df.duplicated(keep="first")
duplicate_rows = df.loc[duplicate_mask].copy()
duplicate_invoice_ids = int(duplicate_rows["invoice_number"].nunique())
df = df.drop_duplicates().copy()

# Convert Net 15 / Net 30 / Net 60 into numeric payment deadlines.
df["payment_terms_days"] = pd.to_numeric(
    df["payment_terms"].astype("string").str.extract(r"(\d+)")[0],
    errors="coerce",
)

print("\nClean shape:", df.shape)
print("Exact duplicate rows removed:", len(duplicate_rows))
print("Distinct invoice numbers represented by duplicate copies:", duplicate_invoice_ids)
print("Unparsed or missing invoice dates after cleaning:", int(df["invoice_date"].isna().sum()))
print("Missing or invalid Days To Pay after cleaning:", int(df["days_to_pay"].isna().sum()))
print("Negative amount rows retained as credits/adjustments:", int((df["amount"] < 0).sum()))

# ── 3. DERIVED COLUMNS ─────────────────────────────────────────────────────
df["month"] = df["invoice_date"].dt.to_period("M").astype("string")

# An invoice is late only when Days To Pay is greater than its stated Net term.
# Missing/invalid payment durations are left out of late-payment calculations.
payment_df = df.dropna(subset=["days_to_pay", "payment_terms_days"]).copy()
payment_df["is_late"] = payment_df["days_to_pay"] > payment_df["payment_terms_days"]

# ── 4. DESCRIPTIVE SUMMARY ─────────────────────────────────────────────────
print("\nDescriptive statistics (clean amount and payment duration):")
print(df[["amount", "days_to_pay", "payment_terms_days"]].describe())
print("\nRecorded invoice amount by vendor:")
print(df.groupby("vendor")["amount"].sum().sort_values(ascending=False))
print("\nOverall late-payment rate:")
if not payment_df.empty:
    print(f"{payment_df['is_late'].mean():.1%} ({int(payment_df['is_late'].sum())} of {len(payment_df)})")

# ── 5. BUSINESS QUESTION 1 ─────────────────────────────────────────────────
# Which vendors account for the largest share of the company's recorded invoice amount?
# Signed amounts are summed so credit adjustments reduce the vendor's net total.
vendor_spend = (
    df.groupby("vendor", as_index=False)
    .agg(invoice_count=("invoice_number", "count"), total_amount=("amount", "sum"))
    .sort_values("total_amount", ascending=False)
)
net_total_amount = df["amount"].sum()
if net_total_amount == 0:
    vendor_spend["share_pct"] = np.nan
else:
    vendor_spend["share_pct"] = vendor_spend["total_amount"] / net_total_amount * 100

# Show the eight largest vendors so the reader can compare the main spend drivers.
top_vendors = vendor_spend.head(8).sort_values("total_amount", ascending=True)
fig, ax = plt.subplots(figsize=(10, 3.7))
bars = ax.barh(top_vendors["vendor"], top_vendors["total_amount"], color="#2F6690")
ax.set_title("Top 8 Vendors by Net Recorded Invoice Amount")
ax.set_xlabel("Net recorded invoice amount (USD)")
ax.set_ylabel("Vendor")
ax.xaxis.set_major_formatter(FuncFormatter(currency_axis))
for bar, amount in zip(bars, top_vendors["total_amount"]):
    ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2,
            f"  ${amount / 1_000_000:.2f}M", va="center", fontsize=8)
save_chart(fig, "q1_vendor_spend.png")

print("\nQ1 finding:")
print(vendor_spend[["vendor", "total_amount", "share_pct"]].head(4).to_string(index=False))

# ── 6. BUSINESS QUESTION 2 ─────────────────────────────────────────────────
# Which vendors have the highest percentage of invoices paid after their terms?
# Denominator includes only invoices with a usable Days To Pay value and a known term.
late_by_vendor = (
    payment_df.groupby("vendor", as_index=False)
    .agg(invoice_count=("invoice_number", "count"),
         late_count=("is_late", "sum"),
         late_rate=("is_late", "mean"))
    .sort_values("late_rate", ascending=False)
)
late_by_vendor["late_pct"] = late_by_vendor["late_rate"] * 100
late_plot = late_by_vendor.sort_values("late_pct", ascending=True)
fig, ax = plt.subplots(figsize=(10, 4.0))
bars = ax.barh(late_plot["vendor"], late_plot["late_pct"], color="#D97706")
ax.set_title("Late-Payment Rate by Vendor")
ax.set_xlabel("Invoices paid after stated terms (%)")
ax.set_ylabel("Vendor")
ax.set_xlim(0, max(75, late_plot["late_pct"].max() + 8))
ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _position: f"{value:.0f}%"))
for bar, pct in zip(bars, late_plot["late_pct"]):
    ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height() / 2,
            f"{pct:.1f}%", va="center", fontsize=8)
save_chart(fig, "q2_late_payment_rate.png")

print("\nQ2 finding:")
print(late_by_vendor.head(5).to_string(index=False))

# ── 7. BUSINESS QUESTION 3 ─────────────────────────────────────────────────
# How many exact duplicate invoice entries are present, and what dollar amount do they represent?
# The duplicate copy amount is a control-risk indicator, not proof that cash was paid twice.
duplicate_summary = (
    duplicate_rows.groupby("vendor", as_index=False)
    .agg(duplicate_rows=("invoice_number", "size"),
         duplicate_amount=("amount", "sum"))
    .sort_values("duplicate_amount", ascending=True)
)
fig, ax = plt.subplots(figsize=(10, 3.8))
if not duplicate_summary.empty:
    bars = ax.barh(duplicate_summary["vendor"], duplicate_summary["duplicate_amount"], color="#6B8E23")
    ax.set_title("Net Amount of Exact Duplicate Invoice Rows by Vendor")
    ax.set_xlabel("Recorded duplicate-row amount (USD)")
    ax.set_ylabel("Vendor")
    ax.xaxis.set_major_formatter(FuncFormatter(currency_axis))
    for bar, amount in zip(bars, duplicate_summary["duplicate_amount"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2,
                f"  ${amount:,.0f}", va="center", fontsize=8)
else:
    ax.text(0.5, 0.5, "No exact duplicate rows found", ha="center", va="center", transform=ax.transAxes)
    ax.set_axis_off()
fig.suptitle(
    f"{len(duplicate_rows)} duplicate rows across {duplicate_invoice_ids} invoice numbers; "
    f"net recorded amount ${duplicate_rows['amount'].sum():,.2f}",
    fontsize=10, y=0.98
)
save_chart(fig, "q3_duplicate_invoice_amount.png")

print("\nQ3 finding:")
print(f"{len(duplicate_rows)} repeated rows; {duplicate_invoice_ids} invoice numbers; "
      f"net repeated-row amount ${duplicate_rows['amount'].sum():,.2f}.")

# ── 8. BUSINESS QUESTION 4 ─────────────────────────────────────────────────
# How does the company's recorded invoice amount change from month to month?
# Rows with missing or invalid invoice dates are excluded only from this time analysis.
monthly_spend = (
    df.dropna(subset=["invoice_date"])
    .assign(month_period=lambda data: data["invoice_date"].dt.to_period("M"))
    .groupby("month_period")["amount"].sum()
    .sort_index()
)
monthly_spend.index = monthly_spend.index.astype(str)
fig, ax = plt.subplots(figsize=(10, 3.8))
ax.plot(monthly_spend.index, monthly_spend.values, marker="o", linewidth=2.2, color="#5B3F8C")
ax.set_title("Monthly Net Recorded Invoice Amount in 2025")
ax.set_xlabel("Invoice month")
ax.set_ylabel("Net recorded invoice amount (USD)")
ax.yaxis.set_major_formatter(FuncFormatter(currency_axis))
ax.tick_params(axis="x", rotation=45)
ax.grid(axis="y", linestyle="--", alpha=0.35)
save_chart(fig, "q4_monthly_spend.png")

print("\nQ4 finding:")
if not monthly_spend.empty:
    mean_monthly = monthly_spend.mean()
    print(f"Highest month: {monthly_spend.idxmax()} = ${monthly_spend.max():,.2f}")
    print(f"Lowest month: {monthly_spend.idxmin()} = ${monthly_spend.min():,.2f}")
    print(f"Average month: ${mean_monthly:,.2f}")

# ── 9. SAVE CLEAN DATA ─────────────────────────────────────────────────────
# Export one row per unique invoice record, retaining credit entries and missing
# dates/payment durations so another analyst can see and handle those exceptions.
df.to_csv(CLEAN_FILE, index=False)
print(f"\nClean data saved to: {CLEAN_FILE.relative_to(BASE_DIR)}")
print("Capstone analysis complete.")
