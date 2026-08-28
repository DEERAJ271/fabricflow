-- Run in a Fabric Warehouse (or the Lakehouse SQL analytics endpoint)
-- against the Delta tables written by 01_bronze_to_silver_notebook.py.
-- Power BI's "Direct Lake" mode or Import mode connects to this
-- Warehouse / SQL endpoint.

CREATE VIEW vw_sales_summary AS
SELECT
    d.year,
    d.month_name,
    dc.country,
    dc.segment,
    dp.category,
    f.region,
    f.channel,
    SUM(f.revenue)                                   AS total_revenue,
    SUM(CASE WHEN f.is_return = 1 THEN 1 ELSE 0 END)  AS return_count,
    COUNT(*)                                          AS order_line_count,
    COUNT(DISTINCT f.customer_id)                     AS distinct_customers
FROM fact_orders f
JOIN dim_date d      ON f.date_key = d.date_key
JOIN dim_customer dc ON f.customer_id = dc.customer_id
JOIN dim_product dp  ON f.product_id = dp.product_id
GROUP BY d.year, d.month_name, dc.country, dc.segment, dp.category, f.region, f.channel;

CREATE VIEW vw_data_quality_summary AS
SELECT issue_type, SUM(row_count) AS total_rows_affected
FROM staging_data_quality_log   -- exported/synced alongside the gold tables
GROUP BY issue_type;
