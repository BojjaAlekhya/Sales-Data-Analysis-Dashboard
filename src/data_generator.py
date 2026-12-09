"""Generate a realistic, intentionally messy sales dataset (CSV and Excel).

This script creates ~2,500+ order line items across 2023-2025 with realistic
seasonal trends, product margins, regional distributions, plus intentional
data-quality issues (missing values, duplicates, currency strings, mixed dates,
and inconsistent whitespace/casing) so the cleaning pipeline is meaningfully tested.
"""

from datetime import datetime, timedelta
from pathlib import Path
import random
import numpy as np
import pandas as pd

from src.config import RAW_CSV_PATH, RAW_EXCEL_PATH


PRODUCT_CATALOG = [
    # Technology
    ("Technology", "Laptops", "ProBook 15 Laptop", 850.0, 610.0),
    ("Technology", "Laptops", "UltraSlim Air 13", 1120.0, 800.0),
    ("Technology", "Laptops", "WorkStation X17", 1450.0, 1040.0),
    ("Technology", "Smartphones", "NovaPhone 14 Pro", 899.0, 630.0),
    ("Technology", "Smartphones", "PixelWave 8", 699.0, 495.0),
    ("Technology", "Smartphones", "GalaxyEdge S24", 799.0, 570.0),
    ("Technology", "Monitors", "VisionSharp 27 4K Monitor", 390.0, 265.0),
    ("Technology", "Monitors", "UltraWide 34 Curved Display", 560.0, 390.0),
    ("Technology", "Accessories", "ErgoClick Wireless Mouse", 45.0, 22.0),
    ("Technology", "Accessories", "MechKey RGB Keyboard", 95.0, 52.0),
    ("Technology", "Accessories", "NoiseCancel Studio Headset", 180.0, 102.0),
    # Furniture
    ("Furniture", "Chairs", "ErgoMesh Executive Chair", 320.0, 210.0),
    ("Furniture", "Chairs", "TaskComfort Swivel Chair", 195.0, 132.0),
    ("Furniture", "Chairs", "Conference Leather Chair", 260.0, 180.0),
    ("Furniture", "Tables", "Standing Desk Pro 60\"", 480.0, 345.0),
    ("Furniture", "Tables", "Oakwood Conference Table", 650.0, 495.0),
    ("Furniture", "Tables", "Compact Study Desk", 210.0, 150.0),
    ("Furniture", "Bookcases", "Modular 5-Tier Bookcase", 175.0, 128.0),
    ("Furniture", "Bookcases", "SteelFrame Shelving Unit", 240.0, 178.0),
    # Office Supplies
    ("Office Supplies", "Storage", "HeavyDuty File Cabinet", 160.0, 105.0),
    ("Office Supplies", "Storage", "Stackable Storage Bins (6-Pk)", 42.0, 24.0),
    ("Office Supplies", "Paper", "Premium A4 Copy Paper (Case)", 48.0, 26.0),
    ("Office Supplies", "Paper", "Thermal Receipt Rolls (24-Pk)", 34.0, 18.0),
    ("Office Supplies", "Binders", "Archival Ring Binders (12-Pk)", 36.0, 19.0),
    ("Office Supplies", "Binders", "Presentation Folders (50-Pk)", 28.0, 14.0),
    ("Office Supplies", "Printers", "LaserJet Duplex Printer", 290.0, 195.0),
    ("Office Supplies", "Printers", "EcoTank Color All-in-One", 340.0, 230.0),
    ("Office Supplies", "Art Supplies", "Dry-Erase Marker Set (24-Pk)", 24.0, 11.0),
    ("Office Supplies", "Art Supplies", "Magnetic Glass Whiteboard", 135.0, 82.0),
]

REGIONS = {
    "West": [("California", "San Francisco"), ("California", "Los Angeles"), ("Washington", "Seattle"), ("Oregon", "Portland")],
    "East": [("New York", "New York City"), ("Massachusetts", "Boston"), ("Pennsylvania", "Philadelphia"), ("New Jersey", "Newark")],
    "South": [("Texas", "Austin"), ("Texas", "Dallas"), ("Florida", "Miami"), ("Georgia", "Atlanta")],
    "North": [("Illinois", "Chicago"), ("Michigan", "Detroit"), ("Ohio", "Columbus"), ("Minnesota", "Minneapolis")],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
PAYMENT_MODES = ["Credit Card", "Debit Card", "Digital Wallet", "Bank Transfer", "Cash on Delivery"]

FIRST_NAMES = [
    "Aarav", "Emma", "Liam", "Sophia", "Noah", "Olivia", "Ethan", "Mia",
    "Lucas", "Amelia", "Mason", "Harper", "Logan", "Evelyn", "James", "Abigail",
    "Benjamin", "Ella", "Henry", "Scarlett", "Alexander", "Chloe", "Daniel", "Grace",
]
LAST_NAMES = [
    "Sharma", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Patel", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas", "Taylor",
    "Moore", "Jackson", "Martin", "Lee", "Thompson", "White", "Clark", "Lewis",
]


def _seasonal_month_weight(month: int) -> float:
    """Return seasonal demand weight (Q4 holiday spike, slight Q1 dip)."""
    weights = {
        1: 0.75, 2: 0.78, 3: 0.92,
        4: 0.95, 5: 1.00, 6: 1.05,
        7: 0.96, 8: 1.02, 9: 1.10,
        10: 1.15, 11: 1.38, 12: 1.50,
    }
    return weights[month]


def generate_sales_dataset(
    num_orders: int = 2100,
    seed: int = 42,
    save_csv: Path = RAW_CSV_PATH,
    save_excel: Path = RAW_EXCEL_PATH,
) -> pd.DataFrame:
    """Generate raw sales dataset with realistic trends and intentional messiness."""
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    # Create a reusable pool of 280 customers
    customers = []
    for i in range(1, 281):
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        segment = rng.choices(SEGMENTS, weights=[0.50, 0.32, 0.18])[0]
        region = rng.choices(["West", "East", "South", "North"], weights=[0.32, 0.28, 0.22, 0.18])[0]
        state, city = rng.choice(REGIONS[region])
        customers.append((f"CUST-{i:04d}", name, segment, region, state, city))

    # Build date pool from 2023-01-01 to 2025-12-31 with YoY growth & seasonality
    start_date = datetime(2023, 1, 1)
    all_dates = [start_date + timedelta(days=d) for d in range(365 * 3)]
    date_weights = []
    for dt in all_dates:
        yoy_growth = 1.0 + 0.14 * (dt.year - 2023)
        date_weights.append(yoy_growth * _seasonal_month_weight(dt.month))

    rows = []
    for order_idx in range(1, num_orders + 1):
        order_dt = rng.choices(all_dates, weights=date_weights, k=1)[0]
        order_id = f"ORD-{order_dt.year}-{order_idx:05d}"
        cust_id, cust_name, segment, region, state, city = rng.choice(customers)
        payment_mode = rng.choices(PAYMENT_MODES, weights=[0.40, 0.22, 0.20, 0.12, 0.06])[0]

        # 20% of orders contain 2 items, 5% contain 3 items
        n_items = rng.choices([1, 2, 3], weights=[0.75, 0.20, 0.05])[0]
        chosen_products = rng.sample(PRODUCT_CATALOG, k=n_items)

        for category, sub_cat, prod_name, base_price, base_cost in chosen_products:
            qty = int(rng.choices([1, 2, 3, 4, 5, 6, 8], weights=[0.35, 0.28, 0.16, 0.10, 0.06, 0.03, 0.02])[0])

            # Slight price noise (+/- 3%)
            unit_price = round(base_price * float(np_rng.uniform(0.97, 1.03)), 2)

            # Furniture tends to have higher promotional discounts, hurting margins slightly
            if category == "Furniture":
                discount = rng.choices([0.0, 0.05, 0.10, 0.15, 0.20, 0.25], weights=[0.25, 0.15, 0.22, 0.18, 0.12, 0.08])[0]
            else:
                discount = rng.choices([0.0, 0.05, 0.10, 0.15, 0.20], weights=[0.48, 0.20, 0.18, 0.10, 0.04])[0]

            gross = qty * unit_price
            sales = round(gross * (1.0 - discount), 2)
            cost = round(qty * base_cost * float(np_rng.uniform(0.98, 1.02)), 2)
            profit = round(sales - cost, 2)

            rows.append({
                "Order_ID": order_id,
                "Order_Date": order_dt.strftime("%Y-%m-%d"),
                "Customer_ID": cust_id,
                "Customer_Name": cust_name,
                "Segment": segment,
                "Region": region,
                "State": state,
                "City": city,
                "Category": category,
                "Sub_Category": sub_cat,
                "Product_Name": prod_name,
                "Quantity": qty,
                "Unit_Price": unit_price,
                "Discount": discount,
                "Sales": sales,
                "Cost": cost,
                "Profit": profit,
                "Payment_Mode": payment_mode,
            })

    df = pd.DataFrame(rows)

    # ------------------------------------------------------------------
    # Inject intentional messy records for realistic data-cleaning demo
    # ------------------------------------------------------------------
    df_messy = df.copy()
    df_messy["Order_Date"] = df_messy["Order_Date"].astype(object)
    df_messy["Unit_Price"] = df_messy["Unit_Price"].astype(object)
    df_messy["Sales"] = df_messy["Sales"].astype(object)
    df_messy["Quantity"] = df_messy["Quantity"].astype(object)

    n_rows = len(df_messy)
    # 1. Missing values across columns
    for col in ["Customer_Name", "Region", "Discount", "Payment_Mode"]:
        missing_idx = rng.sample(range(n_rows), k=18)
        df_messy.loc[missing_idx, col] = np.nan

    # Missing Sales / Unit_Price / Quantity (recoverable or droppable)
    missing_price_idx = rng.sample(range(n_rows), k=12)
    df_messy.loc[missing_price_idx, "Unit_Price"] = np.nan

    missing_qty_idx = rng.sample(range(n_rows), k=10)
    df_messy.loc[missing_qty_idx, "Quantity"] = np.nan

    # Rows with missing Order_Date (unusable for time series -> should be dropped)
    bad_date_idx = rng.sample(range(n_rows), k=6)
    df_messy.loc[bad_date_idx, "Order_Date"] = np.nan

    # 2. Incorrect data types (currency formatting like "$1,250.00" and text placeholders)
    currency_idx = rng.sample(range(n_rows), k=25)
    for idx in currency_idx:
        val = df_messy.loc[idx, "Sales"]
        if pd.notna(val):
            df_messy.loc[idx, "Sales"] = f"${float(val):,.2f}"

    price_str_idx = rng.sample(range(n_rows), k=20)
    for idx in price_str_idx:
        val = df_messy.loc[idx, "Unit_Price"]
        if pd.notna(val):
            df_messy.loc[idx, "Unit_Price"] = f"${float(val):,.2f}"

    # Invalid string values in Quantity
    bad_qty_idx = rng.sample(range(n_rows), k=5)
    for idx in bad_qty_idx:
        df_messy.loc[idx, "Quantity"] = "N/A"

    # 3. Mixed date formats
    mixed_date_idx = rng.sample(range(n_rows), k=30)
    for i, idx in enumerate(mixed_date_idx):
        val = df_messy.loc[idx, "Order_Date"]
        if pd.notna(val):
            dt = datetime.strptime(str(val), "%Y-%m-%d")
            df_messy.loc[idx, "Order_Date"] = dt.strftime("%d/%m/%Y" if i % 2 == 0 else "%b %d, %Y")

    # 4. Inconsistent whitespace & casing in categorical columns
    ws_idx = rng.sample(range(n_rows), k=25)
    for i, idx in enumerate(ws_idx):
        cat = df_messy.loc[idx, "Category"]
        reg = df_messy.loc[idx, "Region"]
        if pd.notna(cat):
            df_messy.loc[idx, "Category"] = f"  {cat.lower()} " if i % 2 == 0 else cat.upper()
        if pd.notna(reg):
            df_messy.loc[idx, "Region"] = f" {reg.lower()}  "

    # 5. Exact duplicate rows (35 duplicates)
    dup_sample = df_messy.sample(n=35, random_state=seed)
    df_messy = pd.concat([df_messy, dup_sample], ignore_index=True)

    # Shuffle rows so messy records are realistic and distributed
    df_messy = df_messy.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    save_csv.parent.mkdir(parents=True, exist_ok=True)
    save_excel.parent.mkdir(parents=True, exist_ok=True)

    df_messy.to_csv(save_csv, index=False)
    df_messy.to_excel(save_excel, index=False, engine="openpyxl")

    print(f"Generated raw dataset with {len(df_messy)} rows -> {save_csv} & {save_excel}")
    return df_messy


if __name__ == "__main__":
    generate_sales_dataset()
