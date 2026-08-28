"""
load_to_postgres.py
--------------------
Loads data/processed/orders_clean.parquet, data_quality_log.csv, and the
Excel customer master into the local Postgres `staging` schema so Airflow
can run the SQL transform (03_transform_gold.sql) on top of it.

Run:
    python scripts/load_to_postgres.py
"""
import os
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine


def parse_date(val):
    if pd.isna(val):
        return None
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%d-%b-%Y",
                "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    try:
        return pd.to_datetime(s, errors="raise")
    except Exception:
        return None

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = os.getenv("POSTGRES_PORT", "5432")
PG_DB = os.getenv("POSTGRES_DB", "fabricflow")
PG_USER = os.getenv("POSTGRES_USER", "fabricflow")
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD", "fabricflow_pw")


def get_engine():
    url = f"postgresql+psycopg2://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{PG_DB}"
    return create_engine(url)


def main():
    engine = get_engine()

    orders = pd.read_parquet(os.path.join(PROCESSED_DIR, "orders_clean.parquet"))
    orders.to_sql("orders_clean", engine, schema="staging", if_exists="replace", index=False)
    print(f"Loaded {len(orders):,} rows into staging.orders_clean")

    log = pd.read_csv(os.path.join(PROCESSED_DIR, "data_quality_log.csv"))
    log.to_sql("data_quality_log", engine, schema="staging", if_exists="replace", index=False)
    print(f"Loaded {len(log):,} rows into staging.data_quality_log")

    customers = pd.read_excel(os.path.join(RAW_DIR, "customers_master.xlsx"), sheet_name="Customers")
    customers = customers.rename(columns={
        "CustomerID": "customer_id", "Full Name": "full_name", "Phone": "phone",
        "SignupDate": "signup_date", "Segment": "segment", "Country": "country",
    })
    customers["signup_date"] = customers["signup_date"].apply(parse_date)
    customers.to_sql("customers_master", engine, schema="staging", if_exists="replace", index=False)
    print(f"Loaded {len(customers):,} rows into staging.customers_master")


if __name__ == "__main__":
    main()
