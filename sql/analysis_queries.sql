-- ============================================================
-- Analytical SQL Queries (MySQL 8.0)
-- ============================================================
USE sales_analytics_db;

-- 1. Executive KPIs: Total Sales, Total Profit, Total Orders, Average Order Value (AOV)
SELECT
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit,
    COUNT(DISTINCT Order_ID) AS total_orders,
    ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS avg_order_value,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS profit_margin_pct,
    SUM(Quantity) AS total_units_sold
FROM sales_orders;

-- 2. Top 10 Best-Selling Products by Revenue & Profit
SELECT
    Product_Name,
    Category,
    Sub_Category,
    SUM(Quantity) AS units_sold,
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS profit_margin_pct
FROM sales_orders
GROUP BY Product_Name, Category, Sub_Category
ORDER BY total_sales DESC
LIMIT 10;

-- 3. Best-Performing Categories & Sub-Categories
SELECT
    Category,
    COUNT(DISTINCT Order_ID) AS total_orders,
    SUM(Quantity) AS units_sold,
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS profit_margin_pct,
    ROUND(SUM(Sales) * 100.0 / SUM(SUM(Sales)) OVER (), 2) AS revenue_share_pct
FROM sales_orders
GROUP BY Category
ORDER BY total_sales DESC;

-- 4. Monthly Sales & Profit Trend
SELECT
    Year_Month,
    Order_Year,
    Order_Month,
    COUNT(DISTINCT Order_ID) AS total_orders,
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit
FROM sales_orders
GROUP BY Year_Month, Order_Year, Order_Month
ORDER BY Order_Year, Order_Month;

-- 5. Quarterly Sales Trend with Quarter-over-Quarter Growth
WITH quarterly_agg AS (
    SELECT
        Order_Year,
        Order_Quarter,
        Year_Quarter,
        COUNT(DISTINCT Order_ID) AS total_orders,
        ROUND(SUM(Sales), 2) AS total_sales,
        ROUND(SUM(Profit), 2) AS total_profit
    FROM sales_orders
    GROUP BY Order_Year, Order_Quarter, Year_Quarter
)
SELECT
    Year_Quarter,
    total_orders,
    total_sales,
    total_profit,
    ROUND(
        (total_sales - LAG(total_sales) OVER (ORDER BY Order_Year, Order_Quarter))
        / NULLIF(LAG(total_sales) OVER (ORDER BY Order_Year, Order_Quarter), 0) * 100,
        2
    ) AS qoq_growth_pct
FROM quarterly_agg
ORDER BY Order_Year, Order_Quarter;

-- 6. Yearly Sales & YoY Growth Analysis
WITH yearly_agg AS (
    SELECT
        Order_Year,
        COUNT(DISTINCT Order_ID) AS total_orders,
        ROUND(SUM(Sales), 2) AS total_sales,
        ROUND(SUM(Profit), 2) AS total_profit,
        ROUND(SUM(Sales) / NULLIF(COUNT(DISTINCT Order_ID), 0), 2) AS avg_order_value
    FROM sales_orders
    GROUP BY Order_Year
)
SELECT
    Order_Year,
    total_orders,
    total_sales,
    total_profit,
    avg_order_value,
    ROUND(
        (total_sales - LAG(total_sales) OVER (ORDER BY Order_Year))
        / NULLIF(LAG(total_sales) OVER (ORDER BY Order_Year), 0) * 100,
        2
    ) AS yoy_growth_pct
FROM yearly_agg
ORDER BY Order_Year;

-- 7. Regional & Segment Performance
SELECT
    Region,
    Segment,
    COUNT(DISTINCT Order_ID) AS total_orders,
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS profit_margin_pct
FROM sales_orders
GROUP BY Region, Segment
ORDER BY Region, total_sales DESC;

-- 8. Top 10 Customers by Lifetime Revenue
SELECT
    Customer_ID,
    Customer_Name,
    Segment,
    Region,
    COUNT(DISTINCT Order_ID) AS order_count,
    ROUND(SUM(Sales), 2) AS lifetime_sales,
    ROUND(SUM(Profit), 2) AS lifetime_profit
FROM sales_orders
GROUP BY Customer_ID, Customer_Name, Segment, Region
ORDER BY lifetime_sales DESC
LIMIT 10;

-- 9. Impact of Discount Tiers on Profit Margin
SELECT
    CASE
        WHEN Discount = 0 THEN '0% (No Discount)'
        WHEN Discount <= 0.10 THEN '1% - 10%'
        WHEN Discount <= 0.20 THEN '11% - 20%'
        ELSE 'Above 20%'
    END AS discount_tier,
    COUNT(*) AS line_items,
    ROUND(SUM(Sales), 2) AS total_sales,
    ROUND(SUM(Profit), 2) AS total_profit,
    ROUND((SUM(Profit) / NULLIF(SUM(Sales), 0)) * 100, 2) AS avg_margin_pct
FROM sales_orders
GROUP BY discount_tier
ORDER BY avg_margin_pct DESC;
