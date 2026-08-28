-- Staging -> Gold: build dimensions + fact from cleaned staging rows.
-- Idempotent-ish: uses ON CONFLICT so Airflow can re-run this task safely.

-- dim_date: generate every calendar date covered by the data
INSERT INTO gold.dim_date (date_key, year, quarter, month, month_name, day, day_of_week, is_weekend)
SELECT
    d::date,
    EXTRACT(YEAR FROM d)::INT,
    EXTRACT(QUARTER FROM d)::INT,
    EXTRACT(MONTH FROM d)::INT,
    TO_CHAR(d, 'Month'),
    EXTRACT(DAY FROM d)::INT,
    TO_CHAR(d, 'Day'),
    EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series(
    (SELECT MIN(order_date)::date FROM staging.orders_clean),
    (SELECT MAX(order_date)::date FROM staging.orders_clean),
    interval '1 day'
) AS d
ON CONFLICT (date_key) DO NOTHING;

-- dim_customer: prefer the customer master, fall back to order-level info
INSERT INTO gold.dim_customer (customer_id, full_name, segment, country, signup_date)
SELECT DISTINCT ON (cm.customer_id)
    cm.customer_id, cm.full_name, cm.segment, cm.country, cm.signup_date::date
FROM staging.customers_master cm
ON CONFLICT (customer_id) DO NOTHING;

INSERT INTO gold.dim_customer (customer_id, full_name, segment, country, signup_date)
SELECT DISTINCT ON (oc.customer_id)
    oc.customer_id, oc.customer_name, 'Unknown', oc.country, NULL
FROM staging.orders_clean oc
WHERE oc.customer_id IS NOT NULL
ON CONFLICT (customer_id) DO NOTHING;

-- dim_product
INSERT INTO gold.dim_product (product_id, product_name, category)
SELECT DISTINCT ON (product_id) product_id, product_name, category
FROM staging.orders_clean
WHERE product_id IS NOT NULL
ON CONFLICT (product_id) DO NOTHING;

-- fact_orders
INSERT INTO gold.fact_orders
    (order_id, date_key, customer_id, product_id, region, channel, payment_method,
     quantity, unit_price, revenue, is_return)
SELECT
    order_id, order_date::date, customer_id, product_id, region, channel, payment_method,
    quantity, unit_price, revenue, is_return
FROM staging.orders_clean
WHERE order_date IS NOT NULL AND customer_id IS NOT NULL AND product_id IS NOT NULL
ON CONFLICT (order_id, product_id, customer_id) DO NOTHING;
