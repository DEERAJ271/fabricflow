"""
export_gold_parquet.py
------------------------
Exports the gold.* star-schema tables from Postgres into parquet files
under data/processed/gold_export/, ready to be loaded into a Fabric
Lakehouse (either by drag-and-drop in the UI, or via load_to_fabric.py).

Run:
    python scripts/export_gold_parquet.py
"""
import os

import pandas as pd
from sqlalchemy import create_engine

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed", "gold_export")
os.makedirs(OUT_DIR, exist_ok=True)

PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = os.getenv("POSTGRES_PORT", "5432")
PG_DB = os.getenv("POSTGRES_DB", "fabricflow")
PG_USER = os.getenv("POSTGRES_USER", "fabricflow")
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD", "fabricflow_pw")

TABLES = ["dim_date", "dim_customer", "dim_product", "fact_orders"]


def main():
    engine = create_engine(f"postgresql+psycopg2://{PG_USER}:{PG_PASSWORD}@{PG_HOST}:{PG_PORT}/{PG_DB}")
    for table in TABLES:
        df = pd.read_sql(f"SELECT * FROM gold.{table}", engine)
        out_path = os.path.join(OUT_DIR, f"{table}.parquet")
        df.to_parquet(out_path, index=False)
        print(f"Exported gold.{table} ({len(df):,} rows) -> {out_path}")


if __name__ == "__main__":
    main()
