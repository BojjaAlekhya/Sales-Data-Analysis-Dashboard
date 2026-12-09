"""Automated unit and integration tests for the Sales Data Analysis pipeline."""

from pathlib import Path
import sys
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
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
from src.data_cleaner import clean_sales_data
from src.data_generator import generate_sales_dataset
from src.data_loader import load_sales_data
from src.database import (
    fetch_sales_data_from_sql,
    get_sqlite_engine,
    load_dataframe_to_sql,
    run_analytical_sql_suite,
)
from src.eda_analysis import compute_eda_summary, generate_matplotlib_eda_charts
from src.kpi_and_insights import (
    calculate_kpis,
    generate_business_insights,
    get_category_performance,
    get_time_trends,
    get_top_products,
)


@pytest.fixture(scope="module")
def sample_paths(tmp_path_factory):
    base = tmp_path_factory.mktemp("sales_test")
    csv_path = base / "raw_sales.csv"
    excel_path = base / "raw_sales.xlsx"
    db_path = base / "test_sales.db"
    charts_dir = base / "charts"
    generate_sales_dataset(num_orders=250, seed=7, save_csv=csv_path, save_excel=excel_path)
    return {
        "csv": csv_path,
        "excel": excel_path,
        "db": db_path,
        "charts": charts_dir,
    }


def test_load_csv_and_excel(sample_paths):
    df_csv = load_sales_data(sample_paths["csv"])
    df_xlsx = load_sales_data(sample_paths["excel"])
    assert len(df_csv) == len(df_xlsx)
    assert len(df_csv) > 250
    assert "Order_ID" in df_csv.columns


def test_clean_sales_data_removes_duplicates_and_fixes_types(sample_paths):
    raw_df = load_sales_data(sample_paths["csv"])
    cleaned_df, report = clean_sales_data(raw_df)

    assert report["duplicates_removed"] > 0
    assert report["final_missing_cells"] == 0
    assert pd.api.types.is_datetime64_any_dtype(cleaned_df["Order_Date"])
    assert pd.api.types.is_numeric_dtype(cleaned_df["Sales"])
    assert pd.api.types.is_numeric_dtype(cleaned_df["Profit"])
    assert (cleaned_df["Quantity"] > 0).all()
    assert set(cleaned_df["Category"].unique()).issubset({"Technology", "Furniture", "Office Supplies"})


def test_sql_load_and_analytical_queries(sample_paths):
    raw_df = load_sales_data(sample_paths["csv"])
    cleaned_df, _ = clean_sales_data(raw_df)

    engine = get_sqlite_engine(sample_paths["db"])
    inserted = load_dataframe_to_sql(cleaned_df, engine)
    assert inserted == len(cleaned_df)

    fetched = fetch_sales_data_from_sql(engine)
    assert len(fetched) == len(cleaned_df)

    suite = run_analytical_sql_suite(engine)
    assert set(suite.keys()) == {
        "kpis",
        "top_products",
        "category_performance",
        "monthly_trend",
        "quarterly_trend",
        "yearly_trend",
        "region_performance",
    }
    sql_kpis = suite["kpis"].iloc[0]
    py_kpis = calculate_kpis(cleaned_df)
    assert abs(float(sql_kpis["total_sales"]) - py_kpis["total_sales"]) < 0.5
    assert int(sql_kpis["total_orders"]) == py_kpis["total_orders"]


def test_eda_kpis_insights_and_charts(sample_paths):
    raw_df = load_sales_data(sample_paths["excel"])
    cleaned_df, _ = clean_sales_data(raw_df)

    eda = compute_eda_summary(cleaned_df)
    assert eda["row_count"] == len(cleaned_df)
    assert eda["sales_mean"] > 0

    chart_paths = generate_matplotlib_eda_charts(cleaned_df, output_dir=sample_paths["charts"])
    assert len(chart_paths) == 4
    assert all(p.exists() and p.stat().st_size > 0 for p in chart_paths)

    trends = get_time_trends(cleaned_df)
    cat_df = get_category_performance(cleaned_df)
    top_df = get_top_products(cleaned_df, top_n=10)
    bundle = generate_business_insights(cleaned_df)

    assert not trends["monthly"].empty
    assert not trends["quarterly"].empty
    assert not trends["yearly"].empty
    assert len(bundle["insights"]) >= 4
    assert len(bundle["recommendations"]) >= 3

    # Verify Plotly & Matplotlib figure builders do not raise
    assert plot_trend_chart(trends["monthly"], "Year_Month", "Monthly").data
    assert plot_category_bar(cat_df).data
    assert plot_top_products_bar(top_df).data
    assert plot_region_donut(cleaned_df).data
    assert plot_segment_payment_heatmap(cleaned_df).data
    assert plot_discount_profit_scatter(cleaned_df).data
    mpl_fig = plot_matplotlib_eda_figure(cleaned_df)
    assert mpl_fig is not None
