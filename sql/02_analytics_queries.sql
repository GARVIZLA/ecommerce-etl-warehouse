-- 1. Revenue and order volume by product category
SELECT
    p.category,
    COUNT(o.order_id) AS total_orders,
    SUM(o.quantity) AS units_sold,
    ROUND(SUM(o.total_amount), 2) AS total_revenue
FROM dw_ecommerce.fact_orders o
JOIN dw_ecommerce.dim_products p ON o.product_id = p.product_id
GROUP BY p.category
ORDER BY total_revenue DESC;

-- 2. Top 10 customers by total spend and average order value
SELECT
    c.customer_id,
    c.full_name,
    c.country,
    COUNT(o.order_id) AS total_orders,
    ROUND(SUM(o.total_amount), 2) AS total_spent,
    ROUND(AVG(o.total_amount), 2) AS avg_order_value
FROM dw_ecommerce.fact_orders o
JOIN dw_ecommerce.dim_customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.full_name, c.country
ORDER BY total_spent DESC
LIMIT 10;

-- 3. Monthly sales trend
SELECT
    DATE_TRUNC('month', order_date)::DATE AS sales_month,
    COUNT(order_id) AS total_orders,
    ROUND(SUM(total_amount), 2) AS monthly_revenue
FROM dw_ecommerce.fact_orders
GROUP BY sales_month
ORDER BY sales_month;

-- 4. ETL data quality and rejection rate monitoring
SELECT
    run_id,
    started_at,
    status,
    raw_rows_read,
    valid_rows_loaded,
    rejected_rows,
    ROUND((rejected_rows::NUMERIC / NULLIF(raw_rows_read, 0)) * 100, 2) AS rejection_rate_pct,
    notes
FROM dw_ecommerce.etl_audit_log
ORDER BY run_id DESC;
