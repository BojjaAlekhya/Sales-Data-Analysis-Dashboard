"""Data loader module for importing sales data from CSV or Excel files."""

from pathlib import Path
from typing import Union, IO
import pandas as pd


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def load_sales_data(source: Union[str, Path, IO], filename: str = "") -> pd.DataFrame:
    """Load sales data from a CSV or Excel file path or uploaded file-like object.

    Args:
        source: Path to a .csv / .xlsx / .xls file, or a binary/text file-like object.
        filename: Optional filename (used when `source` is an uploaded Streamlit buffer).

    Returns:
        Raw pandas DataFrame.
    """
    if isinstance(source, (str, Path)):
        file_path = Path(source)
        if not file_path.exists():
            raise FileNotFoundError(f"Data file not found: {file_path}")
        ext = file_path.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. Supported types: {sorted(SUPPORTED_EXTENSIONS)}"
            )
        if ext == ".csv":
            return pd.read_csv(file_path)
        return pd.read_excel(file_path, engine="openpyxl")

    # File-like object (e.g., Streamlit UploadedFile)
    inferred_name = filename or getattr(source, "name", "")
    ext = Path(inferred_name).suffix.lower()
    if ext == ".csv":
        return pd.read_csv(source)
    if ext in {".xlsx", ".xls"}:
        return pd.read_excel(source, engine="openpyxl")
    raise ValueError(
        f"Cannot determine file type from '{inferred_name}'. Please upload a .csv or .xlsx file."
    )
