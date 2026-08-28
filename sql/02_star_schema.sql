-- Gold layer: business-ready star schema for reporting (Power BI connects here)
CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.dim_date (
    date_key      DATE PRIMARY KEY,
    year          INT,
    quarter       INT,
    month         INT,
    month_name    TEXT,
    day           INT,
    day_of_week   TEXT,
    is_weekend    BOOLEAN
);

CREATE TABLE IF NOT EXISTS gold.dim_customer (
    customer_id    TEXT PRIMARY KEY,
    full_name      TEXT,
    segment        TEXT,
    country        TEXT,
    signup_date    DATE
);

CREATE TABLE IF NOT EXISTS gold.dim_product (
    product_id     TEXT PRIMARY KEY,
    product_name   TEXT,
    category       TEXT
);

CREATE TABLE IF NOT EXISTS gold.fact_orders (
    order_id        TEXT,
    date_key        DATE REFERENCES gold.dim_date(date_key),
    customer_id     TEXT REFERENCES gold.dim_customer(customer_id),
    product_id      TEXT REFERENCES gold.dim_product(product_id),
    region          TEXT,
    channel         TEXT,
    payment_method  TEXT,
    quantity        NUMERIC,
    unit_price      NUMERIC,
    revenue         NUMERIC,
    is_return       BOOLEAN,
    PRIMARY KEY (order_id, product_id, customer_id)
);

CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON gold.fact_orders(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_orders_customer ON gold.fact_orders(customer_id);
