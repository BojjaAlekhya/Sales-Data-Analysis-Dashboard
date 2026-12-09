"""KPI calculation, trend aggregation, and automated business insights engine."""

from typing import Dict, List, Any
import numpy as np
import pandas as pd


def calculate_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute executive KPIs from a filtered sales DataFrame."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_profit": 0.0,
            "total_orders": 0,
            "avg_order_value": 0.0,
            "profit_margin_pct": 0.0,
            "total_units": 0,
        }

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order_ID"].nunique())
    avg_order_value = total_sales / total_orders if total_orders > 0 else 0.0
    profit_margin_pct = (total_profit / total_sales * 100.0) if total_sales > 0 else 0.0
    total_units = int(df["Quantity"].sum())

    return {
        "total_sales": round(total_sales, 2),
        "total_profit": round(total_profit, 2),
        "total_orders": total_orders,
        "avg_order_value": round(avg_order_value, 2),
        "profit_margin_pct": round(profit_margin_pct, 2),
        "total_units": total_units,
    }


def get_top_products(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Return top N products ranked by total sales."""
    if df.empty:
        return pd.DataFrame()
    grouped = (
        df.groupby(["Product_Name", "Category", "Sub_Category"], as_index=False)
        .agg(
            Units_Sold=("Quantity", "sum"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Orders=("Order_ID", "nunique"),
        )
        .sort_values("Total_Sales", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )
    grouped["Profit_Margin_Pct"] = np.where(
        grouped["Total_Sales"] > 0,
        np.round((grouped["Total_Profit"] / grouped["Total_Sales"]) * 100.0, 2),
        0.0,
    )
    return grouped


def get_category_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate sales, profit, orders, and share by product Category."""
    if df.empty:
        return pd.DataFrame()
    cat_df = (
        df.groupby("Category", as_index=False)
        .agg(
            Total_Orders=("Order_ID", "nunique"),
            Units_Sold=("Quantity", "sum"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
        )
        .sort_values("Total_Sales", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = cat_df["Total_Sales"].sum()
    cat_df["Revenue_Share_Pct"] = np.where(total_rev > 0, np.round(cat_df["Total_Sales"] / total_rev * 100.0, 2), 0.0)
    cat_df["Profit_Margin_Pct"] = np.where(
        cat_df["Total_Sales"] > 0,
        np.round(cat_df["Total_Profit"] / cat_df["Total_Sales"] * 100.0, 2),
        0.0,
    )
    return cat_df


def get_time_trends(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """Compute monthly, quarterly, and yearly sales & profit trends."""
    if df.empty:
        empty = pd.DataFrame()
        return {"monthly": empty, "quarterly": empty, "yearly": empty}

    monthly = (
        df.groupby(["Order_Year", "Order_Month", "Year_Month"], as_index=False)
        .agg(
            Total_Orders=("Order_ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
        )
        .sort_values(["Order_Year", "Order_Month"])
        .reset_index(drop=True)
    )

    quarterly = (
        df.groupby(["Order_Year", "Order_Quarter", "Year_Quarter"], as_index=False)
        .agg(
            Total_Orders=("Order_ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
        )
        .sort_values(["Order_Year", "Order_Quarter"])
        .reset_index(drop=True)
    )
    quarterly["QoQ_Growth_Pct"] = np.round(quarterly["Total_Sales"].pct_change() * 100.0, 2)

    yearly = (
        df.groupby("Order_Year", as_index=False)
        .agg(
            Total_Orders=("Order_ID", "nunique"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
        )
        .sort_values("Order_Year")
        .reset_index(drop=True)
    )
    yearly["AOV"] = np.round(yearly["Total_Sales"] / yearly["Total_Orders"], 2)
    yearly["YoY_Growth_Pct"] = np.round(yearly["Total_Sales"].pct_change() * 100.0, 2)

    return {"monthly": monthly, "quarterly": quarterly, "yearly": yearly}


def generate_business_insights(df: pd.DataFrame) -> Dict[str, List[str]]:
    """Generate dynamic, data-backed business insights and recommendations."""
    if df.empty:
        return {
            "insights": ["No records match the current filters. Broaden the filters to view insights."],
            "recommendations": ["Reset dashboard filters to inspect overall portfolio performance."],
        }

    kpis = calculate_kpis(df)
    cat_df = get_category_performance(df)
    top_prods = get_top_products(df, top_n=5)
    trends = get_time_trends(df)
    reg_df = (
        df.groupby("Region", as_index=False)
        .agg(Total_Sales=("Sales", "sum"), Total_Profit=("Profit", "sum"))
        .sort_values("Total_Sales", ascending=False)
    )

    insights: List[str] = []
    recommendations: List[str] = []

    # 1. Category leader & margin comparison
    top_cat = cat_df.iloc[0]
    best_margin_cat = cat_df.sort_values("Profit_Margin_Pct", ascending=False).iloc[0]
    lowest_margin_cat = cat_df.sort_values("Profit_Margin_Pct", ascending=True).iloc[0]
    insights.append(
        f"**Top Revenue Category:** `{top_cat['Category']}` drives **${top_cat['Total_Sales']:,.2f}** "
        f"({top_cat['Revenue_Share_Pct']:.1f}% of total sales) with a **{top_cat['Profit_Margin_Pct']:.1f}%** profit margin."
    )
    if best_margin_cat["Category"] != lowest_margin_cat["Category"]:
        insights.append(
            f"**Margin Gap:** `{best_margin_cat['Category']}` achieves the highest margin "
            f"(**{best_margin_cat['Profit_Margin_Pct']:.1f}%**), whereas `{lowest_margin_cat['Category']}` "
            f"trails at **{lowest_margin_cat['Profit_Margin_Pct']:.1f}%**."
        )

    # 2. Top product spotlight
    if not top_prods.empty:
        star = top_prods.iloc[0]
        insights.append(
            f"**Hero Product:** `{star['Product_Name']}` leads all products with "
            f"**${star['Total_Sales']:,.2f}** in revenue across **{int(star['Units_Sold']):,}** units sold."
        )

    # 3. Regional performance
    if not reg_df.empty:
        top_reg = reg_df.iloc[0]
        lag_reg = reg_df.iloc[-1]
        insights.append(
            f"**Regional Leader:** `{top_reg['Region']}` leads with **${top_reg['Total_Sales']:,.2f}** in sales, "
            f"while `{lag_reg['Region']}` generates **${lag_reg['Total_Sales']:,.2f}**."
        )

    # 4. Seasonal & YoY growth insight
    monthly = trends["monthly"]
    if not monthly.empty:
        peak_month = monthly.sort_values("Total_Sales", ascending=False).iloc[0]
        insights.append(
            f"**Peak Sales Month:** `{peak_month['Year_Month']}` recorded the highest monthly revenue at "
            f"**${peak_month['Total_Sales']:,.2f}** ({int(peak_month['Total_Orders']):,} orders)."
        )

    yearly = trends["yearly"]
    if len(yearly) >= 2:
        latest_yr = yearly.iloc[-1]
        yoy = latest_yr["YoY_Growth_Pct"]
        if pd.notna(yoy):
            direction = "grew" if yoy >= 0 else "declined"
            insights.append(
                f"**Year-over-Year Trajectory:** Revenue in **{int(latest_yr['Order_Year'])}** {direction} by "
                f"**{yoy:+.1f}%** compared to {int(latest_yr['Order_Year']) - 1}."
            )

    # 5. Discount impact check
    high_disc = df[df["Discount"] >= 0.20]
    low_disc = df[df["Discount"] == 0.0]
    if not high_disc.empty and not low_disc.empty:
        high_m = (high_disc["Profit"].sum() / high_disc["Sales"].sum() * 100.0) if high_disc["Sales"].sum() > 0 else 0.0
        low_m = (low_disc["Profit"].sum() / low_disc["Sales"].sum() * 100.0) if low_disc["Sales"].sum() > 0 else 0.0
        insights.append(
            f"**Discount Sensitivity:** Orders with ≥20% discount average a **{high_m:.1f}%** margin vs "
            f"**{low_m:.1f}%** for full-price orders."
        )

    # Actionable recommendations
    recommendations.append(
        f"**Optimize Discount Caps in {lowest_margin_cat['Category']}:** Cap routine promotions at 10–15% "
        f"and bundle slow-moving items with high-margin accessories to protect the {kpis['profit_margin_pct']:.1f}% overall margin."
    )
    if not reg_df.empty and len(reg_df) > 1:
        recommendations.append(
            f"**Targeted Growth Campaign in {reg_df.iloc[-1]['Region']} Region:** Replicate `{reg_df.iloc[0]['Region']}`'s "
            f"corporate account outreach and digital-wallet checkout incentives in `{reg_df.iloc[-1]['Region']}`."
        )
    recommendations.append(
        "**Q4 Inventory & Staffing Readiness:** Pre-stock top-selling Technology & Office Supplies SKUs ahead of "
        "October–December seasonal demand peaks to prevent stockouts and maximize Average Order Value."
    )
    recommendations.append(
        "**Cross-Sell High-AOV Bundles:** Pair top-selling laptops/monitors with high-margin accessories "
        "(mice, keyboards, headsets) to lift Average Order Value above the current "
        f"**${kpis['avg_order_value']:,.2f}** benchmark."
    )

    return {"insights": insights, "recommendations": recommendations}
