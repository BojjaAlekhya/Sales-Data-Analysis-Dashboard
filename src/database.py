"""Database management module for MySQL (primary) and SQLite (offline demo fallback).

Handles:
- Testing MySQL connectivity.
- Creating the MySQL database, sales_orders table, indexes, and analytical views.
- Loading cleaned DataFrames into SQL without dropping schema indexes.
- Executing analytical SQL queries via SQLAlchemy and returning DataFrames.
"""

from pathlib import Path
from typing import Dict, Optional, Tuple, Any
from urllib.parse import quote_plus
import pandas as pd
import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import SQLITE_FALLBACK_PATH, get_mysql_config


MYSQL_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sales_orders (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    Order_ID VARCHAR(32) NOT NULL,
    Order_Date DATE NOT NULL,
    Customer_ID VARCHAR(32) NOT NULL,
    Customer_Name VARCHAR(120) NOT NULL,
    Segment VARCHAR(50) NOT NULL,
    Region VARCHAR(50) NOT NULL,
    State VARCHAR(80) NOT NULL,
    City VARCHAR(80) NOT NULL,
    Category VARCHAR(80) NOT NULL,
    Sub_Category VARCHAR(80) NOT NULL,
    Product_Name VARCHAR(160) NOT NULL,
    Quantity INT NOT NULL,
    Unit_Price DECIMAL(12, 2) NOT NULL,
    Discount DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    Sales DECIMAL(14, 2) NOT NULL,
    Cost DECIMAL(14, 2) NOT NULL,
    Profit DECIMAL(14, 2) NOT NULL,
    Profit_Margin_Pct DECIMAL(7, 2) NOT NULL,
    Payment_Mode VARCHAR(60) NOT NULL,
    Order_Year INT NOT NULL,
    Order_Quarter INT NOT NULL,
    Order_Month INT NOT NULL,
    Year_Month VARCHAR(7) NOT NULL,
    Year_Quarter VARCHAR(7) NOT NULL,
    INDEX idx_order_date (Order_Date),
    INDEX idx_order_id (Order_ID),
    INDEX idx_category (Category),
    INDEX idx_region (Region),
    INDEX idx_product (Product_Name),
    INDEX idx_year_month (Year_Month)
) ENGINE=InnoDB;
"""

MYSQL_CREATE_VIEW_SQL = """
CREATE OR REPLACE VIEW vw_monthly_sales_summary AS
SELECT
    Order_Year,
    Order_Month,
    Year_Month,
    COUNT(DISTINCT Order_ID) AS Total_Orders,
    SUM(Quantity) AS Total_Units_Sold,
    ROUND(SUM(Sales), 2) AS Total_Sales,
    ROUND(SUM(Profit), 2) AS Total_Profit,
    ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS Avg_Order_Value,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS Profit_Margin_Pct
FROM sales_orders
GROUP BY Order_Year, Order_Month, Year_Month
ORDER BY Order_Year, Order_Month;
"""


def test_mysql_connection(mysql_cfg: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """Check whether MySQL server accepts the provided credentials."""
    cfg = mysql_cfg or get_mysql_config()
    try:
        conn = pymysql.connect(
            host=cfg["host"],
            port=int(cfg["port"]),
            user=cfg["user"],
            password=cfg["password"],
            connect_timeout=4,
        )
        conn.close()
        return True, "Connected to MySQL server successfully."
    except Exception as exc:
        return False, f"MySQL connection failed: {exc}"


def get_mysql_engine(mysql_cfg: Optional[Dict[str, Any]] = None) -> Engine:
    """Create a SQLAlchemy engine pointing to the configured MySQL database."""
    cfg = mysql_cfg or get_mysql_config()
    user = quote_plus(str(cfg["user"]))
    password = quote_plus(str(cfg["password"]))
    host = cfg["host"]
    port = int(cfg["port"])
    database = cfg["database"]
    url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset=utf8mb4"
    return create_engine(url, pool_pre_ping=True, future=False)


def init_mysql_schema(mysql_cfg: Optional[Dict[str, Any]] = None) -> Engine:
    """Create the MySQL database, sales_orders table, indexes, and view."""
    cfg = mysql_cfg or get_mysql_config()
    db_name = cfg["database"]

    conn = pymysql.connect(
        host=cfg["host"],
        port=int(cfg["port"]),
        user=cfg["user"],
        password=cfg["password"],
        autocommit=True,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
            )
            cursor.execute(f"USE `{db_name}`;")
            cursor.execute(MYSQL_CREATE_TABLE_SQL)
            cursor.execute(MYSQL_CREATE_VIEW_SQL)
    finally:
        conn.close()

    return get_mysql_engine(cfg)


def get_sqlite_engine(db_path: Path = SQLITE_FALLBACK_PATH) -> Engine:
    """Return a SQLAlchemy SQLite engine for offline demos or automated tests."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{db_path.as_posix()}", future=False)


def load_dataframe_to_sql(
    df: pd.DataFrame,
    engine: Engine,
    table_name: str = "sales_orders",
    replace_rows: bool = True,
) -> int:
    """Write a cleaned sales DataFrame into the SQL table.

    Uses TRUNCATE/DELETE + append when the table already exists so MySQL indexes
    and column definitions created by schema.sql are preserved.
    """
    export_df = df.copy()
    export_df["Order_Date"] = pd.to_datetime(export_df["Order_Date"]).dt.date

    dialect = engine.dialect.name
    with engine.begin() as conn:
        table_exists = engine.dialect.has_table(conn, table_name)
        if table_exists and replace_rows:
            if dialect == "mysql":
                conn.execute(text(f"TRUNCATE TABLE `{table_name}`;"))
            else:
                conn.execute(text(f"DELETE FROM {table_name};"))

    if_exists_mode = "append" if (replace_rows and engine.dialect.has_table(engine.connect(), table_name)) else "replace"
    export_df.to_sql(
        name=table_name,
        con=engine,
        if_exists=if_exists_mode,
        index=False,
        chunksize=500,
    )
    return len(export_df)


def run_sql_query(query: str, engine: Engine, params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    """Execute a SQL SELECT query and return the result as a DataFrame."""
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params or {})


def fetch_sales_data_from_sql(engine: Engine, table_name: str = "sales_orders") -> pd.DataFrame:
    """Load the full sales table from SQL and ensure proper datetime types."""
    df = run_sql_query(f"SELECT * FROM {table_name} ORDER BY Order_Date, Order_ID", engine)
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    return df


def run_analytical_sql_suite(engine: Engine) -> Dict[str, pd.DataFrame]:
    """Run core analytical SQL queries (compatible with both MySQL 8 and SQLite)."""
    queries = {
        "kpis": """
            SELECT
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit,
                COUNT(DISTINCT Order_ID) AS total_orders,
                ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS avg_order_value,
                ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100.0, 2) AS profit_margin_pct,
                SUM(Quantity) AS total_units_sold
            FROM sales_orders
        """,
        "top_products": """
            SELECT
                Product_Name,
                Category,
                Sub_Category,
                SUM(Quantity) AS units_sold,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit
            FROM sales_orders
            GROUP BY Product_Name, Category, Sub_Category
            ORDER BY total_sales DESC
            LIMIT 10
        """,
        "category_performance": """
            SELECT
                Category,
                COUNT(DISTINCT Order_ID) AS total_orders,
                SUM(Quantity) AS units_sold,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit,
                ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100.0, 2) AS profit_margin_pct
            FROM sales_orders
            GROUP BY Category
            ORDER BY total_sales DESC
        """,
        "monthly_trend": """
            SELECT
                Year_Month,
                Order_Year,
                Order_Month,
                COUNT(DISTINCT Order_ID) AS total_orders,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit
            FROM sales_orders
            GROUP BY Year_Month, Order_Year, Order_Month
            ORDER BY Order_Year, Order_Month
        """,
        "quarterly_trend": """
            SELECT
                Year_Quarter,
                Order_Year,
                Order_Quarter,
                COUNT(DISTINCT Order_ID) AS total_orders,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit
            FROM sales_orders
            GROUP BY Year_Quarter, Order_Year, Order_Quarter
            ORDER BY Order_Year, Order_Quarter
        """,
        "yearly_trend": """
            SELECT
                Order_Year,
                COUNT(DISTINCT Order_ID) AS total_orders,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit
            FROM sales_orders
            GROUP BY Order_Year
            ORDER BY Order_Year
        """,
        "region_performance": """
            SELECT
                Region,
                COUNT(DISTINCT Order_ID) AS total_orders,
                ROUND(SUM(Sales), 2) AS total_sales,
                ROUND(SUM(Profit), 2) AS total_profit,
                ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100.0, 2) AS profit_margin_pct
            FROM sales_orders
            GROUP BY Region
            ORDER BY total_sales DESC
        """,
    }
    return {name: run_sql_query(sql, engine) for name, sql in queries.items()}
