"""Interactive Streamlit Sales Data Analysis Dashboard."""

from pathlib import Path
import sys
import pandas as pd
import streamlit as st

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.charts import (
    plot_category_bar,
    plot_discount_profit_scatter,
    plot_matplotlib_eda_figure,
    plot_region_donut,
    plot_segment_payment_heatmap,
    plot_top_products_bar,
    plot_trend_chart,
)
from src.config import CLEANED_CSV_PATH, RAW_CSV_PATH, RAW_EXCEL_PATH, get_mysql_config
from src.data_cleaner import clean_sales_data
from src.data_generator import generate_sales_dataset
from src.data_loader import load_sales_data
from src.database import (
    fetch_sales_data_from_sql,
    get_mysql_engine,
    get_sqlite_engine,
    init_mysql_schema,
    load_dataframe_to_sql,
    run_analytical_sql_suite,
    test_mysql_connection,
)
from src.eda_analysis import compute_eda_summary
from src.kpi_and_insights import (
    calculate_kpis,
    generate_business_insights,
    get_category_performance,
    get_time_trends,
    get_top_products,
)


st.set_page_config(
    page_title="Sales Data Analysis Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for clean professional look
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.1rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #475569;
        margin-bottom: 1.2rem;
    }
    div[data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 14px 16px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .insight-box {
        background-color: #EFF6FF;
        border-left: 4px solid #2563EB;
        padding: 12px 16px;
        border-radius: 6px;
        margin-bottom: 10px;
    }
    .rec-box {
        background-color: #ECFDF5;
        border-left: 4px solid #10B981;
        padding: 12px 16px;
        border-radius: 6px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def prepare_bundled_dataset(use_excel: bool = False):
    """Load bundled raw dataset (CSV or Excel), clean it, and persist cleaned CSV."""
    if not RAW_CSV_PATH.exists() or not RAW_EXCEL_PATH.exists():
        generate_sales_dataset()
    src_path = RAW_EXCEL_PATH if use_excel else RAW_CSV_PATH
    raw_df = load_sales_data(src_path)
    cleaned_df, report = clean_sales_data(raw_df)
    cleaned_df.to_csv(CLEANED_CSV_PATH, index=False)
    return raw_df, cleaned_df, report


def load_active_dataset():
    """Sidebar data source manager: MySQL, Uploaded File, or Bundled Sample."""
    st.sidebar.title("⚙️ Data & Filters")
    source_mode = st.sidebar.radio(
        "Data Source",
        options=[
            "Bundled Dataset + SQL Engine",
            "MySQL Database (Live)",
            "Upload Custom CSV / Excel",
        ],
        index=0,
    )

    mysql_defaults = get_mysql_config()
    active_engine = None
    backend_label = "SQLite (Local Demo)"
    raw_df = None
    cleaning_report = None

    if source_mode == "MySQL Database (Live)":
        with st.sidebar.expander("MySQL Connection Settings", expanded=True):
            host = st.text_input("Host", value=mysql_defaults["host"])
            port = st.number_input("Port", value=int(mysql_defaults["port"]), step=1)
            user = st.text_input("User", value=mysql_defaults["user"])
            password = st.text_input("Password", value=mysql_defaults["password"], type="password")
            database = st.text_input("Database", value=mysql_defaults["database"])
            sync_btn = st.button("Sync Bundled Data to MySQL")

        cfg = {"host": host, "port": int(port), "user": user, "password": password, "database": database}
        ok, msg = test_mysql_connection(cfg)

        if sync_btn:
            if ok:
                raw_df, cleaned_df, cleaning_report = prepare_bundled_dataset(use_excel=False)
                engine = init_mysql_schema(cfg)
                rows_written = load_dataframe_to_sql(cleaned_df, engine)
                st.sidebar.success(f"Synced {rows_written:,} cleaned rows into MySQL `{database}`.")
            else:
                st.sidebar.error(msg)

        if ok:
            try:
                engine = get_mysql_engine(cfg)
                df = fetch_sales_data_from_sql(engine)
                if df.empty:
                    st.sidebar.warning("MySQL `sales_orders` table is empty. Click 'Sync Bundled Data to MySQL'.")
                else:
                    active_engine = engine
                    backend_label = f"MySQL (`{database}`)"
                    return df, active_engine, backend_label, raw_df, cleaning_report
            except Exception as exc:
                st.sidebar.warning(f"Table not initialized yet or query error: {exc}")
                st.sidebar.info("Click 'Sync Bundled Data to MySQL' above, or switch to 'Bundled Dataset + SQL Engine'.")
        else:
            st.sidebar.error(msg)
            st.sidebar.info("Showing Bundled SQLite fallback until MySQL credentials are configured.")

    elif source_mode == "Upload Custom CSV / Excel":
        uploaded = st.sidebar.file_uploader("Upload Sales CSV or Excel", type=["csv", "xlsx", "xls"])
        if uploaded is not None:
            raw_df = load_sales_data(uploaded, filename=uploaded.name)
            cleaned_df, cleaning_report = clean_sales_data(raw_df)
            active_engine = get_sqlite_engine()
            load_dataframe_to_sql(cleaned_df, active_engine)
            backend_label = f"Uploaded File ({uploaded.name}) → SQL"
            return cleaned_df, active_engine, backend_label, raw_df, cleaning_report
        st.sidebar.info("Upload a CSV/Excel file with sales columns, or previewing bundled sample below.")

    # Default / Fallback: Bundled CSV/Excel + SQLite SQL Engine
    file_fmt = st.sidebar.selectbox("Sample Raw Format", ["CSV (raw_sales_data.csv)", "Excel (raw_sales_data.xlsx)"])
    raw_df, cleaned_df, cleaning_report = prepare_bundled_dataset(use_excel=("Excel" in file_fmt))
    active_engine = get_sqlite_engine()
    # Load into SQLite only if missing or row count differs
    try:
        existing_df = fetch_sales_data_from_sql(active_engine)
        if len(existing_df) != len(cleaned_df):
            load_dataframe_to_sql(cleaned_df, active_engine)
    except Exception:
        load_dataframe_to_sql(cleaned_df, active_engine)

    return cleaned_df, active_engine, backend_label, raw_df, cleaning_report


def apply_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render Date, Region, Category, Product, and Segment filters and return filtered DataFrame."""
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔍 Filter Data")

    min_date = df["Order_Date"].min().date()
    max_date = df["Order_Date"].max().date()
    date_range = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    else:
        start_dt = end_dt = pd.to_datetime(date_range[0] if isinstance(date_range, tuple) else date_range)

    all_regions = sorted(df["Region"].dropna().unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", options=all_regions, default=all_regions)

    all_categories = sorted(df["Category"].dropna().unique().tolist())
    sel_categories = st.sidebar.multiselect("Category", options=all_categories, default=all_categories)

    # Scope product choices to selected categories for cleaner UX
    avail_products = sorted(
        df[df["Category"].isin(sel_categories)]["Product_Name"].dropna().unique().tolist()
        if sel_categories
        else df["Product_Name"].dropna().unique().tolist()
    )
    sel_products = st.sidebar.multiselect(
        "Product (leave empty for all)",
        options=avail_products,
        default=[],
    )

    all_segments = sorted(df["Segment"].dropna().unique().tolist())
    sel_segments = st.sidebar.multiselect("Customer Segment", options=all_segments, default=all_segments)

    filtered = df[
        (df["Order_Date"] >= start_dt)
        & (df["Order_Date"] <= end_dt)
        & (df["Region"].isin(sel_regions))
        & (df["Category"].isin(sel_categories))
        & (df["Segment"].isin(sel_segments))
    ]
    if sel_products:
        filtered = filtered[filtered["Product_Name"].isin(sel_products)]

    return filtered.reset_index(drop=True)


def main():
    df, engine, backend_label, raw_df, cleaning_report = load_active_dataset()
    filtered_df = apply_sidebar_filters(df)

    # Header
    st.markdown('<div class="main-header">📊 Sales Data Analysis & Executive Dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sub-header">Active Engine: <b>{backend_label}</b> &nbsp;|&nbsp; '
        f'Showing <b>{len(filtered_df):,}</b> of <b>{len(df):,}</b> cleaned order line items</div>',
        unsafe_allow_html=True,
    )

    # KPI Cards
    kpis = calculate_kpis(filtered_df)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Sales", f"${kpis['total_sales']:,.2f}")
    c2.metric("Total Profit", f"${kpis['total_profit']:,.2f}", delta=f"{kpis['profit_margin_pct']:.1f}% Margin")
    c3.metric("Total Orders", f"{kpis['total_orders']:,}")
    c4.metric("Avg Order Value (AOV)", f"${kpis['avg_order_value']:,.2f}")
    c5.metric("Units Sold", f"{kpis['total_units']:,}")

    if filtered_df.empty:
        st.warning("No records match your selected filters. Please adjust the sidebar filters.")
        return

    st.markdown("---")

    tab_overview, tab_eda, tab_sql, tab_insights = st.tabs([
        "📈 Trends & Performance",
        "🔬 EDA & Deep Dive",
        "🗄️ SQL & Data Cleaning",
        "💡 Business Insights & Export",
    ])

    # ------------------------------------------------------------------
    # TAB 1: Trends, Categories, Top Products, Regions
    # ------------------------------------------------------------------
    with tab_overview:
        trends = get_time_trends(filtered_df)
        granularity = st.radio(
            "Select Time Granularity",
            options=["Monthly", "Quarterly", "Yearly"],
            horizontal=True,
        )
        if granularity == "Monthly":
            st.plotly_chart(
                plot_trend_chart(trends["monthly"], "Year_Month", "Monthly Sales & Profit Trend"),
                use_container_width=True,
            )
        elif granularity == "Quarterly":
            st.plotly_chart(
                plot_trend_chart(trends["quarterly"], "Year_Quarter", "Quarterly Sales & Profit Trend"),
                use_container_width=True,
            )
            st.dataframe(trends["quarterly"], use_container_width=True)
        else:
            st.plotly_chart(
                plot_trend_chart(trends["yearly"], "Order_Year", "Yearly Sales & Profit Trend"),
                use_container_width=True,
            )
            st.dataframe(trends["yearly"], use_container_width=True)

        col_left, col_right = st.columns([3, 2])
        cat_df = get_category_performance(filtered_df)
        with col_left:
            st.plotly_chart(plot_category_bar(cat_df), use_container_width=True)
        with col_right:
            st.plotly_chart(plot_region_donut(filtered_df), use_container_width=True)

        top_n = st.slider("Number of Top Products to Display", min_value=5, max_value=20, value=10)
        top_products_df = get_top_products(filtered_df, top_n=top_n)
        st.plotly_chart(plot_top_products_bar(top_products_df), use_container_width=True)
        with st.expander("View Top Products & Category Breakdown Tables"):
            st.subheader("Top Products")
            st.dataframe(top_products_df, use_container_width=True)
            st.subheader("Category Performance")
            st.dataframe(cat_df, use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 2: EDA (Pandas, NumPy, Matplotlib, Plotly)
    # ------------------------------------------------------------------
    with tab_eda:
        eda = compute_eda_summary(filtered_df)
        e1, e2, e3, e4 = st.columns(4)
        e1.metric("Mean Line-Item Sales", f"${eda['sales_mean']:,.2f}")
        e2.metric("Median Line-Item Sales", f"${eda['sales_median']:,.2f}")
        e3.metric("90th Percentile Sales", f"${eda['sales_p90']:,.2f}")
        e4.metric("Discount vs Margin Corr.", f"{eda['correlation_discount_margin']:.3f}")

        col_a, col_b = st.columns(2)
        with col_a:
            st.plotly_chart(plot_segment_payment_heatmap(filtered_df), use_container_width=True)
        with col_b:
            st.plotly_chart(plot_discount_profit_scatter(filtered_df), use_container_width=True)

        st.subheader("Matplotlib Statistical EDA Plots")
        mpl_fig = plot_matplotlib_eda_figure(filtered_df)
        st.pyplot(mpl_fig)

        st.subheader("Descriptive Statistics (Pandas + NumPy)")
        st.dataframe(eda["descriptive_stats"], use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 3: SQL Analytics & Data Cleaning Audit
    # ------------------------------------------------------------------
    with tab_sql:
        st.subheader("🧹 Data Cleaning Audit Report")
        if cleaning_report is not None:
            q1, q2, q3, q4 = st.columns(4)
            q1.metric("Raw Rows Loaded", f"{cleaning_report['initial_rows']:,}")
            q2.metric("Cleaned Rows Kept", f"{cleaning_report['final_rows']:,}")
            q3.metric("Duplicates Removed", f"{cleaning_report['duplicates_removed']:,}")
            q4.metric("Missing Cells Remaining", f"{cleaning_report['final_missing_cells']:,}")

            if raw_df is not None:
                with st.expander("Preview Raw vs Cleaned Dataset (First 15 Rows)"):
                    st.write("**Raw Dataset Sample (contains missing values, '$' strings, mixed dates):**")
                    st.dataframe(raw_df.head(15), use_container_width=True)
                    st.write("**Cleaned Dataset Sample:**")
                    st.dataframe(df.head(15), use_container_width=True)
        else:
            st.info("Loaded directly from live MySQL `sales_orders` table (already cleaned).")

        st.markdown("---")
        st.subheader("🗄️ Live SQL Query Results")
        if engine is not None:
            sql_suite = run_analytical_sql_suite(engine)
            query_choice = st.selectbox(
                "Select Analytical SQL Query to Inspect",
                options=list(sql_suite.keys()),
                format_func=lambda k: k.replace("_", " ").title(),
            )
            st.dataframe(sql_suite[query_choice], use_container_width=True)
        else:
            st.warning("No active SQL engine connected.")

    # ------------------------------------------------------------------
    # TAB 4: Business Insights, Recommendations & CSV Export
    # ------------------------------------------------------------------
    with tab_insights:
        bundle = generate_business_insights(filtered_df)
        col_ins, col_rec = st.columns(2)

        with col_ins:
            st.subheader("📌 Key Business Insights")
            for ins in bundle["insights"]:
                st.markdown(f'<div class="insight-box">{ins}</div>', unsafe_allow_html=True)

        with col_rec:
            st.subheader("🚀 Strategic Recommendations")
            for rec in bundle["recommendations"]:
                st.markdown(f'<div class="rec-box">{rec}</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.subheader("⬇️ Export Filtered Data")
        csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Sales Data (CSV)",
            data=csv_bytes,
            file_name="filtered_sales_data.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
