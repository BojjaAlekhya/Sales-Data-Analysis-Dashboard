# 🎯 Project Explanation for Data Analyst & Python Developer Interviews

Use this structured guide to present your **Sales Data Analysis Dashboard** project clearly in interviews.

---

## 1. 60-Second Elevator Pitch

> "I built an end-to-end Sales Data Analysis Dashboard using Python, MySQL, Pandas, NumPy, Matplotlib, Plotly, and Streamlit. The pipeline ingests messy sales data from CSV or Excel files, cleans duplicates, mixed date formats, currency strings, and missing values, and stores the validated records in an indexed MySQL 8.0 database. On top of the SQL layer, I built an interactive Streamlit dashboard with multi-dimensional filters—Date, Region, Category, and Product—to track KPIs like Total Sales, Profit, Orders, and Average Order Value, explore monthly/quarterly/yearly trends, and surface automated business recommendations such as optimizing discount caps and Q4 inventory planning."

---

## 2. End-to-End Architecture Walkthrough

1. **Ingestion (`src/data_loader.py`):** Accepts `.csv` and `.xlsx` files via Pandas and OpenPyXL.
2. **Data Cleaning (`src/data_cleaner.py`):**
   - Strips leading/trailing whitespace and normalizes casing (`"  electronics "` → `"Electronics"`).
   - Removes exact duplicate records after normalization.
   - Parses heterogeneous date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `Mon DD, YYYY`) into standard `datetime64`.
   - Converts currency strings (`"$1,250.00"`) and `"N/A"` placeholders into numeric floats.
   - Applies domain-aware imputation: recovers `Region` from `State`, imputes `Unit_Price` via product-level medians, estimates `Quantity` from `Sales / (Unit_Price * (1 - Discount))` where recoverable, and drops rows missing critical keys (`Order_ID`, `Product_Name`, `Order_Date`).
   - Engineers derived features: `Profit_Margin_Pct`, `Order_Year`, `Order_Quarter`, `Year_Month`, and `Year_Quarter`.
3. **SQL Storage & Analytics (`sql/schema.sql`, `sql/analysis_queries.sql`, `src/database.py`):**
   - Creates `sales_orders` in MySQL 8.0 with B-tree indexes on `Order_Date`, `Order_ID`, `Category`, `Region`, `Product_Name`, and `Year_Month`.
   - Preserves indexes on reload by truncating and appending instead of dropping the table.
   - Uses window functions (`LAG()`, `SUM(...) OVER ()`) for QoQ growth, YoY growth, and category revenue share.
4. **EDA & Visualization (`src/eda_analysis.py`, `src/charts.py`):**
   - Uses NumPy/Pandas for descriptive statistics, percentiles, and discount-margin correlation.
   - Uses Matplotlib for static report-ready PNG exports and Plotly for interactive dashboard exploration.
5. **Interactive Dashboard (`app.py`):**
   - Multi-tab Streamlit UI with KPI cards, sidebar filters, live SQL query explorer, data cleaning audit log, and CSV download.

---

## 3. Common Interview Questions & Strong Answers

### Q1: How did you calculate Average Order Value (AOV) and why `COUNT(DISTINCT Order_ID)`?
**Answer:** "In transactional sales datasets, a single order (`Order_ID`) often contains multiple line items (different products). Using `COUNT(*)` would count line items instead of unique customer orders and understate AOV. Therefore, both in SQL (`SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0)`) and in Pandas (`df['Order_ID'].nunique()`), I divide total revenue by distinct order count."

### Q2: How did you handle missing values instead of blindly dropping every row?
**Answer:** "I separated missing fields into **unrecoverable critical keys** vs. **recoverable attributes**. Rows missing `Order_ID`, `Order_Date`, or `Product_Name` were dropped because they cannot be reliably guessed. For `Region`, I built a lookup dictionary from valid `State -> Region` pairs. For `Unit_Price`, I used the product-level median price rather than the global mean (which would distort cheap accessories vs. expensive laptops). For missing `Quantity` where `Sales` and `Unit_Price` existed, I back-calculated quantity algebraically."

### Q3: Why did you use both Matplotlib and Plotly?
**Answer:** "Matplotlib is ideal for automated batch reporting and exporting static high-resolution PNG charts in the CLI pipeline (`outputs/charts/`). Plotly excels inside the Streamlit web dashboard because stakeholders can hover over exact dollar values, toggle categories in the legend, and zoom into specific time periods."

### Q4: How did you optimize MySQL performance for dashboard queries?
**Answer:** "I created targeted indexes on the primary filter and grouping columns (`Order_Date`, `Category`, `Region`, `Product_Name`, `Year_Month`), created a reusable SQL view (`vw_monthly_sales_summary`) for pre-aggregated reporting, and used `TRUNCATE` + chunked batch inserts (`chunksize=500`) so reloading fresh data never drops the table indexes."

### Q5: What business insight stood out from the analysis?
**Answer:** "Two patterns stand out: first, heavy discounting (≥20%) sharply erodes profit margin—especially in Furniture—while Technology drives both the largest revenue share and healthy margins. Second, sales show clear Q4 seasonality (October–December), meaning pre-stocking hero SKUs and bundling high-margin accessories with laptops/monitors can lift both AOV and net profit."
