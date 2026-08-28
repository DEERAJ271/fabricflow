# =====================================================================
# Fabric Lakehouse Notebook: Bronze -> Silver
# Paste this into a new Notebook attached to your FabricFlow Lakehouse.
# Prereq: the raw files from data/raw/ and data/processed/gold_export/
#         have been uploaded into Lakehouse "Files" (drag-and-drop, or
#         via scripts/load_to_fabric.py). Expected layout:
#           Files/bronze/orders_*.csv
#           Files/bronze/customers_master.xlsx
#           Files/bronze/gold_export/*.parquet   (already-cleaned star schema
#                                                  exported from the local
#                                                  Postgres pipeline)
# =====================================================================

from pyspark.sql import functions as F

LAKEHOUSE_FILES = "Files/bronze"

# ---- Load the already-cleaned gold star schema straight into Delta ----
# (cleaning/dedup/standardization happened in the local Airflow pipeline;
# this notebook demonstrates the Fabric-native ingestion + Delta write path)

for table in ["dim_date", "dim_customer", "dim_product", "fact_orders"]:
    df = spark.read.parquet(f"{LAKEHOUSE_FILES}/gold_export/{table}.parquet")
    (df.write
       .mode("overwrite")
       .format("delta")
       .saveAsTable(table))
    print(f"Wrote Delta table: {table}  ({df.count():,} rows)")

# ---- Optional: also demonstrate raw ingestion natively in Fabric ----
# (useful if you want to show Spark-based cleaning too, not just a copy)

raw_orders = (spark.read
              .option("header", True)
              .option("inferSchema", True)
              .csv(f"{LAKEHOUSE_FILES}/orders_*.csv"))

print(f"Raw orders read directly in Fabric: {raw_orders.count():,} rows")
raw_orders.write.mode("overwrite").format("delta").saveAsTable("bronze_orders_raw")

# quick data-quality sanity check, mirrors staging.data_quality_log
null_report = raw_orders.select([
    F.count(F.when(F.col(c).isNull(), c)).alias(c) for c in raw_orders.columns
])
display(null_report)
