"""Interactive Plotly charts and Matplotlib visualization helpers for Streamlit."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


COLOR_PRIMARY = "#2563EB"
COLOR_PROFIT = "#10B981"
COLOR_ACCENT = "#F59E0B"
COLOR_PALETTE = ["#2563EB", "#10B981", "#F59E0B", "#8B5CF6", "#EC4899", "#06B6D4"]


def plot_trend_chart(trend_df: pd.DataFrame, x_col: str, title: str) -> go.Figure:
    """Create an interactive dual-series Sales & Profit trend chart."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=trend_df[x_col].astype(str),
            y=trend_df["Total_Sales"],
            mode="lines+markers",
            name="Total Sales ($)",
            line=dict(color=COLOR_PRIMARY, width=3),
            marker=dict(size=7),
            hovertemplate="%{x}<br>Sales: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=trend_df[x_col].astype(str),
            y=trend_df["Total_Profit"],
            mode="lines+markers",
            name="Total Profit ($)",
            line=dict(color=COLOR_PROFIT, width=3),
            marker=dict(size=7),
            hovertemplate="%{x}<br>Profit: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=title,
        xaxis_title=x_col.replace("_", " "),
        yaxis_title="Amount ($)",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=55, b=30),
        template="plotly_white",
    )
    return fig


def plot_category_bar(cat_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing Sales and Profit across Categories."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=cat_df["Category"],
            y=cat_df["Total_Sales"],
            name="Sales ($)",
            marker_color=COLOR_PRIMARY,
            text=cat_df["Total_Sales"].apply(lambda v: f"${v:,.0f}"),
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            x=cat_df["Category"],
            y=cat_df["Total_Profit"],
            name="Profit ($)",
            marker_color=COLOR_PROFIT,
            text=cat_df["Total_Profit"].apply(lambda v: f"${v:,.0f}"),
            textposition="outside",
        )
    )
    fig.update_layout(
        title="Category Performance: Sales vs Profit",
        barmode="group",
        yaxis_title="Amount ($)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=60, b=30),
        template="plotly_white",
    )
    return fig


def plot_top_products_bar(top_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of top-selling products colored by category."""
    ordered = top_df.sort_values("Total_Sales", ascending=True)
    fig = px.bar(
        ordered,
        x="Total_Sales",
        y="Product_Name",
        color="Category",
        orientation="h",
        title="Top-Selling Products by Revenue",
        labels={"Total_Sales": "Total Sales ($)", "Product_Name": "Product"},
        color_discrete_sequence=COLOR_PALETTE,
        hover_data={"Total_Profit": ":,.2f", "Units_Sold": ":,", "Profit_Margin_Pct": ":.2f"},
    )
    fig.update_layout(
        margin=dict(l=20, r=20, t=55, b=30),
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_region_donut(df: pd.DataFrame) -> go.Figure:
    """Donut chart showing regional sales share."""
    reg_df = df.groupby("Region", as_index=False)[["Sales", "Profit"]].sum()
    fig = px.pie(
        reg_df,
        names="Region",
        values="Sales",
        hole=0.48,
        title="Sales Share by Region",
        color_discrete_sequence=COLOR_PALETTE,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(margin=dict(l=15, r=15, t=50, b=15), template="plotly_white")
    return fig


def plot_segment_payment_heatmap(df: pd.DataFrame) -> go.Figure:
    """Heatmap of Sales across Customer Segment and Payment Mode."""
    pivot = df.pivot_table(
        index="Segment",
        columns="Payment_Mode",
        values="Sales",
        aggfunc="sum",
        fill_value=0.0,
    )
    fig = px.imshow(
        pivot.round(0),
        text_auto="$,.0f",
        aspect="auto",
        color_continuous_scale="Blues",
        title="Sales Heatmap: Segment vs Payment Mode",
    )
    fig.update_layout(margin=dict(l=20, r=20, t=55, b=30), template="plotly_white")
    return fig


def plot_discount_profit_scatter(df: pd.DataFrame) -> go.Figure:
    """Scatter plot showing how Discount impacts Profit Margin across Categories."""
    sample_df = df.sample(n=min(len(df), 800), random_state=42)
    fig = px.scatter(
        sample_df,
        x="Discount",
        y="Profit_Margin_Pct",
        color="Category",
        size="Sales",
        hover_data=["Product_Name", "Sales", "Profit"],
        title="Discount Rate vs Profit Margin (%)",
        labels={"Discount": "Discount Rate", "Profit_Margin_Pct": "Profit Margin (%)"},
        color_discrete_sequence=COLOR_PALETTE,
        opacity=0.72,
    )
    fig.update_xaxes(tickformat=".0%")
    fig.update_layout(margin=dict(l=20, r=20, t=55, b=30), template="plotly_white")
    return fig


def plot_matplotlib_eda_figure(df: pd.DataFrame) -> plt.Figure:
    """Return a clean Matplotlib 2-panel EDA figure for display inside Streamlit."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    fig.patch.set_facecolor("white")

    # Left: Profit distribution histogram
    axes[0].hist(df["Profit"], bins=28, color="#2563EB", edgecolor="white", alpha=0.85)
    axes[0].axvline(np.mean(df["Profit"]), color="#EF4444", linestyle="--", linewidth=1.6, label=f"Mean: ${df['Profit'].mean():.1f}")
    axes[0].set_title("Line-Item Profit Distribution", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Profit ($)")
    axes[0].set_ylabel("Order Lines")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    # Right: Sub-category average margin horizontal bar
    sub_margin = (
        df.groupby("Sub_Category")["Profit_Margin_Pct"]
        .mean()
        .sort_values(ascending=True)
    )
    colors = ["#10B981" if v >= 20 else "#F59E0B" for v in sub_margin.values]
    axes[1].barh(sub_margin.index, sub_margin.values, color=colors)
    axes[1].set_title("Average Profit Margin (%) by Sub-Category", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Profit Margin (%)")
    axes[1].grid(axis="x", alpha=0.25)

    plt.tight_layout()
    return fig
