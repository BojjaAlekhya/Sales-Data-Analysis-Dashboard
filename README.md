# 📊 Sales Data Analysis Dashboard (Python + MySQL + Streamlit)

An end-to-end **Sales Data Analytics & Business Intelligence** project built with **Python, MySQL, Pandas, NumPy, Matplotlib, Plotly, and Streamlit**.

It ingests messy raw sales data (CSV or Excel), runs an automated data-cleaning pipeline, loads clean records into **MySQL**, executes analytical SQL queries, performs **Exploratory Data Analysis (EDA)**, and surfaces interactive KPIs, trends, filters, and actionable business recommendations in a professional **Streamlit dashboard**.

---

## ✨ Key Features

- **Multi-Format Ingestion:** Import sales records from `.csv` or `.xlsx` files (supports both bundled sample data and custom file uploads).
- **Automated Data Cleaning:** Removes duplicate rows, standardizes inconsistent casing/whitespace, parses mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `Mon DD, YYYY`), strips currency formatting (`$1,250.00`), and handles missing values via smart domain imputation.
- **MySQL Database Integration:** Includes full MySQL 8.0 DDL (`sql/schema.sql`) with indexes, an analytical summary view (`vw_monthly_sales_summary`), and analytical SQL queries (`sql/analysis_queries.sql`). Also includes a zero-setup local SQLite fallback for quick offline demos.
- **Executive KPIs:** Total Sales, Total Profit, Profit Margin %, Total Orders, Average Order Value (AOV), and Units Sold.
- **Product & Category Rankings:** Top-N best-selling products and category revenue/margin comparison.
- **Multi-Granularity Time Trends:** Interactive Monthly, Quarterly (with QoQ growth), and Yearly (with YoY growth) trend analysis.
- **Interactive Filters:** Filter dynamically by Date Range, Region, Category, Product, and Customer Segment.
- **EDA & Visualizations:** Combines interactive **Plotly** charts (trends, donuts, heatmaps, scatter plots) with statistical **Matplotlib** EDA plots and NumPy/Pandas descriptive summaries.
- **Automated Business Insights:** Generates dynamic, filter-aware business insights, margin diagnostics, and strategic recommendations.

---

## 📁 Project Folder Structure

```text
Sales Data Analysis/
├── .env.example                 # Template for MySQL credentials
├── .gitignore                   # Git ignore rules
├── requirements.txt             # Python dependencies
├── README.md                    # Project documentation
├── INTERVIEW_GUIDE.md           # Interview walkthrough & Q&A prep
├── app.py                       # Main Streamlit interactive dashboard
├── data/
│   ├── raw/
│   │   ├── raw_sales_data.csv   # Messy raw CSV dataset
│   │   └── raw_sales_data.xlsx  # Messy raw Excel dataset
│   └── processed/
│       └── cleaned_sales_data.csv
├── sql/
│   ├── schema.sql               # MySQL database, table, indexes & view
│   └── analysis_queries.sql     # Analytical SQL queries (KPIs, trends, rankings)
├── src/
│   ├── __init__.py
│   ├── config.py                # Path & environment configuration
│   ├── data_generator.py        # Reproducible raw dataset generator
│   ├── data_loader.py           # CSV & Excel file importer
│   ├── data_cleaner.py          # Data cleaning & feature engineering
│   ├── database.py              # MySQL / SQLite connection & SQL runner
│   ├── eda_analysis.py          # Pandas/NumPy EDA & Matplotlib chart export
│   ├── kpi_and_insights.py      # KPIs, trends & insight generation engine
│   └── charts.py                # Plotly & Matplotlib visualization builders
├── scripts/
│   └── run_pipeline.py          # End-to-end CLI ETL + SQL + EDA script
├── outputs/
│   └── charts/                  # Saved high-resolution Matplotlib PNG charts
└── tests/
    └── test_pipeline.py         # Automated pytest suite
```

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3.7+ |
| **Data Processing** | Pandas, NumPy, OpenPyXL |
| **Database** | MySQL 8.0, PyMySQL, SQLAlchemy |
| **Visualization** | Plotly, Matplotlib |
| **Dashboard** | Streamlit |
| **Testing** | Pytest |

---

## 🚀 Installation & Setup

### 1. Clone or Open the Project
```bash
cd "Sales Data Analysis"
```

### 2. Create and Activate a Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure MySQL Credentials
Copy `.env.example` to `.env` and update your MySQL settings:
```ini
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=sales_analytics_db
```
*(Optional)* You can also inspect or run [sql/schema.sql](sql/schema.sql) directly inside MySQL Workbench.

---

## ▶️ Execution Instructions

### Option A: Run the Full ETL + MySQL + EDA Pipeline (CLI)
```bash
python scripts/run_pipeline.py
```
- Use `--excel` to ingest `raw_sales_data.xlsx` instead of CSV:
  ```bash
  python scripts/run_pipeline.py --excel
  ```
- Use `--sqlite` if you want to test the full SQL pipeline locally before configuring MySQL:
  ```bash
  python scripts/run_pipeline.py --sqlite
  ```

### Option B: Launch the Interactive Streamlit Dashboard
```bash
streamlit run app.py
```
Open the URL printed in the terminal (usually `http://localhost:8501`).

Inside the dashboard sidebar:
- Switch to **"MySQL Database (Live)"** and click **"Sync Bundled Data to MySQL"** to load cleaned records into MySQL and query them live.
- Or use **"Bundled Dataset + SQL Engine"** / **"Upload Custom CSV / Excel"** for instant exploration.

### Option C: Run Automated Tests
```bash
pytest -v
```

---

## 📊 Business Insights Covered

1. **Revenue & Margin Concentration:** Identifies which product categories drive top-line revenue vs. highest profit margin.
2. **Discount Erosion Analysis:** Quantifies how heavy discounting (20%+) compresses profit margins compared to full-price orders.
3. **Seasonality & Growth:** Highlights Q4 holiday peaks and Year-over-Year (YoY) / Quarter-over-Quarter (QoQ) momentum.
4. **Regional & Segment Opportunities:** Surfaces underperforming regions and top-performing customer segments for targeted campaigns.
