"""Exploratory Data Analysis (EDA) module using Pandas, NumPy, and Matplotlib.

Computes statistical summaries and exports clean, publication-ready Matplotlib
figures into outputs/charts/ for reporting and documentation.
"""

from pathlib import Path
from typing import Dict, Any, List
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for reliable script & server export
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import CHARTS_DIR


def compute_eda_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute descriptive statistics and distributions using Pandas and NumPy."""
    numeric_cols = ["Quantity", "Unit_Price", "Discount", "Sales", "Cost", "Profit", "Profit_Margin_Pct"]
    desc_stats = df[numeric_cols].describe().round(2)

    sales_arr = df["Sales"].to_numpy(dtype=float)
    profit_arr = df["Profit"].to_numpy(dtype=float)

    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "unique_orders": int(df["Order_ID"].nunique()),
        "unique_customers": int(df["Customer_ID"].nunique()),
        "unique_products": int(df["Product_Name"].nunique()),
        "sales_mean": round(float(np.mean(sales_arr)), 2),
        "sales_median": round(float(np.median(sales_arr)), 2),
        "sales_std": round(float(np.std(sales_arr, ddof=1)), 2),
        "sales_p90": round(float(np.percentile(sales_arr, 90)), 2),
        "profit_mean": round(float(np.mean(profit_arr)), 2),
        "profit_median": round(float(np.median(profit_arr)), 2),
        "correlation_discount_margin": round(float(df["Discount"].corr(df["Profit_Margin_Pct"])), 3),
        "descriptive_stats": desc_stats,
    }


def generate_matplotlib_eda_charts(df: pd.DataFrame, output_dir: Path = CHARTS_DIR) -> List[Path]:
    """Generate and save Matplotlib EDA charts and return their file paths."""
    output_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-whitegrid")
    saved_paths: List[Path] = []

    # 1. Monthly Sales & Profit Trend
    monthly = (
        df.groupby("Year_Month", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Year_Month")
    )
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(monthly["Year_Month"], monthly["Sales"], marker="o", linewidth=2.2, color="#1f77b4", label="Sales ($)")
    ax.plot(monthly["Year_Month"], monthly["Profit"], marker="s", linewidth=2.0, color="#2ca02c", label="Profit ($)")
    ax.set_title("Monthly Sales & Profit Trend", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount ($)")
    ax.legend()
    plt.xticks(rotation=45, ha="right", fontsize=8)
    plt.tight_layout()
    p1 = output_dir / "01_monthly_sales_profit_trend.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved_paths.append(p1)

    # 2. Category Sales vs Profit Bar Chart
    cat_df = (
        df.groupby("Category", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    x = np.arange(len(cat_df))
    width = 0.36
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(x - width / 2, cat_df["Sales"], width, label="Sales ($)", color="#2563eb")
    ax.bar(x + width / 2, cat_df["Profit"], width, label="Profit ($)", color="#10b981")
    ax.set_xticks(x)
    ax.set_xticklabels(cat_df["Category"], fontsize=10)
    ax.set_title("Sales vs Profit by Category", fontsize=14, fontweight="bold", pad=12)
    ax.set_ylabel("Amount ($)")
    ax.legend()
    plt.tight_layout()
    p2 = output_dir / "02_category_sales_vs_profit.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved_paths.append(p2)

    # 3. Top 10 Products by Revenue
    top_prod = (
        df.groupby("Product_Name", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=True)
        .tail(10)
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top_prod["Product_Name"], top_prod["Sales"], color="#0ea5e9")
    ax.set_title("Top 10 Best-Selling Products by Revenue", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Total Sales ($)")
    plt.tight_layout()
    p3 = output_dir / "03_top_10_products.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved_paths.append(p3)

    # 4. Distribution of Order Line Sales & Discount vs Profit Margin
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].hist(df["Sales"], bins=30, color="#6366f1", edgecolor="white", alpha=0.85)
    axes[0].set_title("Distribution of Line-Item Sales", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Sales ($)")
    axes[0].set_ylabel("Frequency")

    discount_avg = df.groupby("Discount", as_index=False)["Profit_Margin_Pct"].mean()
    axes[1].plot(
        discount_avg["Discount"] * 100,
        discount_avg["Profit_Margin_Pct"],
        marker="o",
        color="#ef4444",
        linewidth=2.2,
    )
    axes[1].set_title("Average Profit Margin vs Discount (%)", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Discount (%)")
    axes[1].set_ylabel("Avg Profit Margin (%)")
    plt.tight_layout()
    p4 = output_dir / "04_sales_distribution_and_discount_impact.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved_paths.append(p4)

    return saved_paths
