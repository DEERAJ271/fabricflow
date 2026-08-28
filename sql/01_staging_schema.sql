-- Staging layer: raw-ish clean rows land here exactly as produced by clean_data.py
CREATE SCHEMA IF NOT EXISTS staging;

CREATE TABLE IF NOT EXISTS staging.orders_clean (
    order_id        TEXT,
    order_date      TIMESTAMP,
    customer_id     TEXT,
    customer_name   TEXT,
    email           TEXT,
    country         TEXT,
    state           TEXT,
    city            TEXT,
    product_id      TEXT,
    product_name    TEXT,
    category        TEXT,
    quantity        NUMERIC,
    unit_price      NUMERIC,
    payment_method  TEXT,
    channel         TEXT,
    region          TEXT,
    is_return       BOOLEAN,
    source_file     TEXT,
    revenue         NUMERIC,
    loaded_at       TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS staging.data_quality_log (
    source_file  TEXT,
    issue_type   TEXT,
    detail       TEXT,
    row_count    INTEGER,
    logged_at    TIMESTAMP
);

CREATE TABLE IF NOT EXISTS staging.customers_master (
    customer_id  TEXT,
    full_name    TEXT,
    phone        TEXT,
    signup_date  TIMESTAMP,
    segment      TEXT,
    country      TEXT,
    loaded_at    TIMESTAMP DEFAULT now()
);
