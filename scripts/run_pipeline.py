"""End-to-end CLI pipeline for the Sales Data Analysis project.

Steps executed:
1. Generate sample raw CSV and Excel datasets if they do not already exist.
2. Import raw sales data from CSV (or Excel with --excel).
3. Clean missing values, duplicates, and incorrect data types.
4. Save cleaned dataset to data/processed/cleaned_sales_data.csv.
5. Store cleaned data into MySQL (or SQLite fallback with --sqlite).
6. Run analytical SQL queries and print KPI summary.
7. Run Exploratory Data Analysis (EDA) and export Matplotlib charts.
"""

import argparse
import sys
from pathlib import Path

# Allow running directly as `python scripts/run_pipeline.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLEANED_CSV_PATH, RAW_CSV_PATH, RAW_EXCEL_PATH, get_mysql_config
from src.data_cleaner import clean_sales_data
from src.data_generator import generate_sales_dataset
from src.data_loader import load_sales_data
from src.database import (
    get_sqlite_engine,
    init_mysql_schema,
    load_dataframe_to_sql,
    run_analytical_sql_suite,
    test_mysql_connection,
)
from src.eda_analysis import compute_eda_summary, generate_matplotlib_eda_charts
from src.kpi_and_insights import generate_business_insights


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Sales Data Analysis ETL & EDA Pipeline")
    parser.add_argument("--excel", action="store_true", help="Load from raw_sales_data.xlsx instead of CSV")
    parser.add_argument("--regenerate", action="store_true", help="Regenerate raw CSV/Excel sample dataset")
    parser.add_argument("--sqlite", action="store_true", help="Use local SQLite fallback instead of MySQL")
    args = parser.parse_args()

    # Step 1: Ensure raw data exists
    if args.regenerate or not RAW_CSV_PATH.exists() or not RAW_EXCEL_PATH.exists():
        print("[1/6] Generating sample raw sales datasets (CSV & Excel)...")
        generate_sales_dataset()
    else:
        print("[1/6] Raw datasets already present.")

    # Step 2: Import raw data
    source_path = RAW_EXCEL_PATH if args.excel else RAW_CSV_PATH
    print(f"[2/6] Loading raw data from: {source_path}")
    raw_df = load_sales_data(source_path)
    print(f"      Loaded {len(raw_df):,} raw rows and {raw_df.shape[1]} columns.")

    # Step 3: Clean data
    print("[3/6] Cleaning data (duplicates, types, missing values)...")
    cleaned_df, report = clean_sales_data(raw_df)
    cleaned_df.to_csv(CLEANED_CSV_PATH, index=False)
    print(
        f"      Cleaned rows: {report['final_rows']:,} | "
        f"Duplicates removed: {report['duplicates_removed']} | "
        f"Unrecoverable rows dropped: {report['critical_missing_dropped']} | "
        f"Remaining missing cells: {report['final_missing_cells']}"
    )
    print(f"      Saved cleaned dataset -> {CLEANED_CSV_PATH}")

    # Step 4: Store in SQL database
    if args.sqlite:
        print("[4/6] Storing cleaned data into local SQLite database (--sqlite mode)...")
        engine = get_sqlite_engine()
    else:
        cfg = get_mysql_config()
        ok, msg = test_mysql_connection(cfg)
        if not ok:
            print(f"[ERROR] {msg}")
            print("        Update .env with valid MySQL credentials, or run with --sqlite for offline demo.")
            return 1
        print(f"[4/6] Initializing MySQL schema `{cfg['database']}` and loading data...")
        engine = init_mysql_schema(cfg)

    inserted = load_dataframe_to_sql(cleaned_df, engine)
    print(f"      Inserted {inserted:,} rows into table `sales_orders`.")

    # Step 5: Run SQL queries
    print("[5/6] Executing analytical SQL queries...")
    sql_results = run_analytical_sql_suite(engine)
    kpis = sql_results["kpis"].iloc[0]
    print(
        f"      SQL KPIs -> Sales: ${kpis['total_sales']:,.2f} | "
        f"Profit: ${kpis['total_profit']:,.2f} | "
        f"Orders: {int(kpis['total_orders']):,} | "
        f"AOV: ${kpis['avg_order_value']:,.2f} | "
        f"Margin: {kpis['profit_margin_pct']:.2f}%"
    )

    # Step 6: EDA & Matplotlib charts
    print("[6/6] Running EDA and exporting Matplotlib charts...")
    eda = compute_eda_summary(cleaned_df)
    chart_paths = generate_matplotlib_eda_charts(cleaned_df)
    print(
        f"      Mean line-item sales: ${eda['sales_mean']:,.2f} | "
        f"Median: ${eda['sales_median']:,.2f} | "
        f"Discount-Margin corr: {eda['correlation_discount_margin']}"
    )
    for p in chart_paths:
        print(f"      Saved chart -> {p}")

    insights_bundle = generate_business_insights(cleaned_df)
    print("\n--- Key Business Insights ---")
    for item in insights_bundle["insights"]:
        print(" *", item.replace("**", "").replace("`", ""))

    print("\nPipeline completed successfully!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
