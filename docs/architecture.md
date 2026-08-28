# FabricFlow — Architecture

```mermaid
flowchart LR
    subgraph Source["Messy Source Files"]
        A1[orders_north.csv]
        A2[orders_south.csv]
        A3[orders_east.csv - latin-1]
        A4[orders_west.csv]
        A5[customers_master.xlsx - 2 sheets]
    end

    subgraph Docker["Docker Compose (local)"]
        subgraph Airflow
            B1[clean_data.py<br/>pandas: dates, currency,<br/>dedup, encoding fixes]
            B2[load_to_postgres.py]
            B3[SQL: staging schema]
            B4[SQL: star schema + transform]
            B5[export_gold_parquet.py]
        end
        PG[(Postgres<br/>staging + gold)]
        N8N[n8n<br/>webhook + LLM summary<br/>+ Discord/Slack notify]
    end

    subgraph Fabric["Microsoft Fabric"]
        LH[(Lakehouse<br/>Files + Delta tables)]
        WH[(Warehouse / SQL endpoint<br/>star schema views)]
    end

    PBI[Power BI<br/>Sales + Data Quality dashboards]

    Source --> B1 --> B2 --> PG
    B3 --> PG
    PG --> B4 --> PG
    PG --> B5 --> LH
    Source -.manual/OneLake API.-> LH
    LH --> WH --> PBI
    B5 --> N8N
    Airflow -- run summary webhook --> N8N
```

**Medallion layers**
| Layer  | Where | What |
|---|---|---|
| Bronze | `data/raw/` → Lakehouse `Files/bronze/` | Raw CSV/Excel exactly as received, multiple schemas/encodings |
| Silver | Postgres `staging.*` / Lakehouse Delta `bronze_orders_raw` | Cleaned, harmonized, deduped, quality-logged |
| Gold   | Postgres `gold.*` → Fabric Warehouse views | Star schema (`fact_orders`, `dim_customer`, `dim_product`, `dim_date`) that Power BI reads |
