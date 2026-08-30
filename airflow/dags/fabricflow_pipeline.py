"""
FabricFlow pipeline DAG
------------------------
generate (first run only, optional) -> clean -> load_staging ->
create_star_schema -> transform_to_gold -> export_gold_parquet ->
notify_n8n

Runs entirely with PythonOperator + plain psycopg2/subprocess calls so
it needs zero Airflow Connections UI setup - everything is driven from
environment variables shared with docker-compose.
"""
import os
import subprocess
from datetime import datetime

import requests
from airflow import DAG
from airflow.operators.python import PythonOperator

SCRIPTS_DIR = "/opt/airflow/scripts"
SQL_DIR = "/opt/airflow/sql"

PG_CONN = dict(
    host=os.getenv("POSTGRES_HOST", "postgres"),
    port=os.getenv("POSTGRES_PORT", "5432"),
    dbname=os.getenv("POSTGRES_DB", "fabricflow"),
    user=os.getenv("POSTGRES_USER", "fabricflow"),
    password=os.getenv("POSTGRES_PASSWORD", "fabricflow_pw"),
)

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://n8n:5678/webhook/fabricflow-pipeline-complete")

default_args = {"owner": "deeraj", "retries": 1}


def run_script(script_name: str):
    result = subprocess.run(
        ["python", os.path.join(SCRIPTS_DIR, script_name)],
        capture_output=True, text=True, env=os.environ | {"POSTGRES_HOST": PG_CONN["host"]},
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        raise RuntimeError(f"{script_name} failed")


def run_sql_file(sql_filename: str):
    import psycopg2
    with open(os.path.join(SQL_DIR, sql_filename)) as f:
        sql = f.read()
    conn = psycopg2.connect(**PG_CONN)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.close()


def notify_n8n(**context):
    import psycopg2
    conn = psycopg2.connect(**PG_CONN)
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM gold.fact_orders")
        order_count = cur.fetchone()[0]
        cur.execute("SELECT issue_type, SUM(row_count) FROM staging.data_quality_log GROUP BY issue_type")
        issues = {k: int(v) for k, v in cur.fetchall()}
    conn.close()

    payload = {
        "run_id": context["run_id"],
        "dag": "fabricflow_pipeline",
        "status": "success",
        "gold_fact_order_rows": order_count,
        "data_quality_issues": issues,
        "finished_at": datetime.utcnow().isoformat(),
    }
    try:
        requests.post(N8N_WEBHOOK_URL, json=payload, timeout=10)
    except requests.RequestException as e:
        print(f"n8n notification failed (non-fatal): {e}")


with DAG(
    dag_id="fabricflow_pipeline",
    description="Bronze -> Silver -> Gold pipeline for the FabricFlow project",
    start_date=datetime(2026, 8, 1),
    schedule=None,          # trigger manually or via n8n's file-watch -> Airflow REST API call
    catchup=False,
    default_args=default_args,
    tags=["fabricflow", "portfolio"],
) as dag:

    create_staging_schema = PythonOperator(
        task_id="create_staging_schema",
        python_callable=run_sql_file,
        op_args=["01_staging_schema.sql"],
    )

    clean = PythonOperator(
        task_id="clean_data",
        python_callable=run_script,
        op_args=["clean_data.py"],
    )

    load_staging = PythonOperator(
        task_id="load_to_postgres",
        python_callable=run_script,
        op_args=["load_to_postgres.py"],
    )

    create_star_schema = PythonOperator(
        task_id="create_star_schema",
        python_callable=run_sql_file,
        op_args=["02_star_schema.sql"],
    )

    transform_gold = PythonOperator(
        task_id="transform_to_gold",
        python_callable=run_sql_file,
        op_args=["03_transform_gold.sql"],
    )

    export_parquet = PythonOperator(
        task_id="export_gold_parquet",
        python_callable=run_script,
        op_args=["export_gold_parquet.py"],
    )

    notify = PythonOperator(
        task_id="notify_n8n",
        python_callable=notify_n8n,
    )

    create_staging_schema >> clean >> load_staging >> create_star_schema >> transform_gold >> export_parquet >> notify
