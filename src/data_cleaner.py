"""Data cleaning module for raw sales datasets.

Handles:
1. Standardizing column names and string formatting (whitespace/casing).
2. Removing exact duplicate rows.
3. Fixing incorrect data types (currency strings like '$1,250.00', 'N/A', mixed dates).
4. Handling missing values (smart imputation where recoverable, dropping unusable rows).
5. Recomputing/validating numeric business fields and extracting date dimensions.
"""

from datetime import datetime
from typing import Dict, Tuple, Any
import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "Order_ID",
    "Order_Date",
    "Customer_ID",
    "Customer_Name",
    "Segment",
    "Region",
    "State",
    "City",
    "Category",
    "Sub_Category",
    "Product_Name",
    "Quantity",
    "Unit_Price",
    "Discount",
    "Sales",
    "Cost",
    "Profit",
    "Payment_Mode",
]


def _parse_mixed_date(val: Any) -> pd.Timestamp:
    """Parse dates across ISO, DD/MM/YYYY, and Month DD, YYYY formats."""
    if pd.isna(val):
        return pd.NaT
    if isinstance(val, (pd.Timestamp, datetime)):
        return pd.Timestamp(val)

    text = str(val).strip()
    if not text or text.lower() in {"nan", "nat", "none", "n/a", "null"}:
        return pd.NaT

    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%b %d, %Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return pd.Timestamp(datetime.strptime(text, fmt))
        except ValueError:
            continue

    return pd.to_datetime(text, errors="coerce")


def _clean_numeric_series(series: pd.Series) -> pd.Series:
    """Convert strings with '$', commas, or invalid tokens into float64."""
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .replace({"": np.nan, "nan": np.nan, "None": np.nan, "N/A": np.nan, "n/a": np.nan, "null": np.nan})
    )
    return pd.to_numeric(cleaned, errors="coerce")


def clean_sales_data(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Clean raw sales DataFrame and return (cleaned_df, cleaning_report)."""
    df = raw_df.copy()

    # Validate expected columns exist
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in dataset: {missing_cols}")

    initial_rows = len(df)
    initial_missing = int(df.isna().sum().sum())

    # 1. Strip whitespace & standardize text columns
    text_cols = [
        "Order_ID", "Customer_ID", "Customer_Name", "Segment",
        "Region", "State", "City", "Category", "Sub_Category",
        "Product_Name", "Payment_Mode",
    ]
    for col in text_cols:
        df[col] = df[col].where(df[col].isna(), df[col].astype(str).str.strip())

    title_case_cols = ["Segment", "Region", "State", "City", "Category", "Sub_Category", "Payment_Mode"]
    for col in title_case_cols:
        df[col] = df[col].where(df[col].isna(), df[col].astype(str).str.title())

    # Preserve 'Home Office' casing cleanly (str.title() produces 'Home Office' correctly)
    # Fix 'Cash On Delivery' -> 'Cash on Delivery' for consistency
    df["Payment_Mode"] = df["Payment_Mode"].replace({"Cash On Delivery": "Cash on Delivery"})

    # 2. Remove exact duplicates (after normalizing text whitespace/casing)
    rows_before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = rows_before_dedup - len(df)

    # 3. Fix data types: dates and numeric columns
    df["Order_Date"] = df["Order_Date"].apply(_parse_mixed_date)

    for num_col in ["Quantity", "Unit_Price", "Discount", "Sales", "Cost", "Profit"]:
        df[num_col] = _clean_numeric_series(df[num_col])

    # 4. Handle missing values
    # Drop rows with missing Order_ID, Product_Name, or Order_Date (cannot be reliably imputed)
    rows_before_drop_critical = len(df)
    df = df.dropna(subset=["Order_ID", "Product_Name", "Order_Date"]).reset_index(drop=True)
    critical_missing_dropped = rows_before_drop_critical - len(df)

    # Impute categorical missing values
    df["Customer_Name"] = df["Customer_Name"].fillna("Unknown Customer")
    df["Payment_Mode"] = df["Payment_Mode"].fillna(df["Payment_Mode"].mode().iloc[0])

    # Recover Region from State mapping if possible, else mode
    state_to_region = (
        df.dropna(subset=["Region", "State"])
        .drop_duplicates(subset=["State"])
        .set_index("State")["Region"]
        .to_dict()
    )
    df["Region"] = df.apply(
        lambda row: state_to_region.get(row["State"], row["Region"]) if pd.isna(row["Region"]) else row["Region"],
        axis=1,
    )
    df["Region"] = df["Region"].fillna(df["Region"].mode().iloc[0])

    # Impute Discount missing values with 0.0 (no discount)
    df["Discount"] = df["Discount"].fillna(0.0).clip(lower=0.0, upper=0.8)

    # Recover Unit_Price using median Unit_Price per Product_Name
    product_median_price = df.groupby("Product_Name")["Unit_Price"].transform("median")
    df["Unit_Price"] = df["Unit_Price"].fillna(product_median_price)
    df["Unit_Price"] = df["Unit_Price"].fillna(df["Unit_Price"].median())

    # Recover Quantity where Sales and Unit_Price exist, else fill with median quantity (1 or 2)
    mask_missing_qty = df["Quantity"].isna() & df["Sales"].notna() & (df["Unit_Price"] > 0)
    estimated_qty = np.round(
        df.loc[mask_missing_qty, "Sales"]
        / (df.loc[mask_missing_qty, "Unit_Price"] * (1.0 - df.loc[mask_missing_qty, "Discount"]))
    )
    df.loc[mask_missing_qty, "Quantity"] = np.maximum(1, estimated_qty)
    df["Quantity"] = df["Quantity"].fillna(df["Quantity"].median()).round().astype(int)

    # Filter out non-positive quantities or unit prices
    df = df[(df["Quantity"] > 0) & (df["Unit_Price"] > 0)].reset_index(drop=True)

    # 5. Recompute Sales & Profit consistently using NumPy where missing or to guarantee accuracy
    computed_sales = np.round(df["Quantity"] * df["Unit_Price"] * (1.0 - df["Discount"]), 2)
    df["Sales"] = df["Sales"].fillna(computed_sales)
    df["Cost"] = df["Cost"].fillna(np.round(df["Sales"] * 0.70, 2))
    df["Profit"] = np.round(df["Sales"] - df["Cost"], 2)

    # Add Profit Margin (%) and time-dimension helper columns
    df["Profit_Margin_Pct"] = np.where(
        df["Sales"] > 0, np.round((df["Profit"] / df["Sales"]) * 100.0, 2), 0.0
    )
    df["Order_Year"] = df["Order_Date"].dt.year.astype(int)
    df["Order_Quarter"] = df["Order_Date"].dt.quarter.astype(int)
    df["Order_Month"] = df["Order_Date"].dt.month.astype(int)
    df["Year_Month"] = df["Order_Date"].dt.strftime("%Y-%m")
    df["Year_Quarter"] = df["Order_Year"].astype(str) + "-Q" + df["Order_Quarter"].astype(str)

    # Sort chronologically by Order_Date and Order_ID
    df = df.sort_values(["Order_Date", "Order_ID"]).reset_index(drop=True)

    final_missing = int(df.isna().sum().sum())
    report = {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "critical_missing_dropped": critical_missing_dropped,
        "initial_missing_cells": initial_missing,
        "final_missing_cells": final_missing,
        "date_range_start": df["Order_Date"].min().strftime("%Y-%m-%d"),
        "date_range_end": df["Order_Date"].max().strftime("%Y-%m-%d"),
    }
    return df, report
