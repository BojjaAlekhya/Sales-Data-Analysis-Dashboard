-- ============================================================
-- MySQL 8.0 Schema for Sales Data Analysis Dashboard
-- ============================================================

CREATE DATABASE IF NOT EXISTS sales_analytics_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE sales_analytics_db;

DROP TABLE IF EXISTS sales_orders;

CREATE TABLE sales_orders (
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

-- Analytical summary view for quick BI / reporting access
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
