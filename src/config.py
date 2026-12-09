"""Project configuration, paths, and MySQL connection settings."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env if present
load_dotenv(BASE_DIR / ".env")

# Data & output paths
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SQL_DIR = BASE_DIR / "sql"
OUTPUTS_DIR = BASE_DIR / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"

RAW_CSV_PATH = RAW_DATA_DIR / "raw_sales_data.csv"
RAW_EXCEL_PATH = RAW_DATA_DIR / "raw_sales_data.xlsx"
CLEANED_CSV_PATH = PROCESSED_DATA_DIR / "cleaned_sales_data.csv"
SQLITE_FALLBACK_PATH = DATA_DIR / "sales_demo.db"

# Ensure directories exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, CHARTS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)


def get_mysql_config() -> dict:
    """Return MySQL connection settings from environment variables."""
    return {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
        "database": os.getenv("MYSQL_DATABASE", "sales_analytics_db"),
    }
