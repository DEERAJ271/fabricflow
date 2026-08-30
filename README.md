# FabricFlow — AI-Automated Messy-Data Lakehouse Pipeline

An end-to-end, containerized data engineering pipeline that ingests large,
deliberately messy multi-source CSV/Excel files, cleans and harmonizes them,
loads them into a **Microsoft Fabric Lakehouse/Warehouse** using a medallion
architecture, orchestrates everything with **Apache Airflow**, automates
run notifications (with an LLM-generated summary) via **n8n**, and serves
the result through a **Power BI** dashboard — all reproducible with
**Docker** and built/run from **VS Code**.

Built by **Deeraj Natarajan** — [portfolio](https://deeraj271.github.io/portfolio) · [GitHub](https://github.com/DEERAJ271)

📐 See [`docs/architecture.md`](docs/architecture.md) for the full diagram.
![Sales Overview](docs/sales_overview.png)
![Data Quality Dashboard](docs/data_quality.png)
## Proof of work

**Docker stack running (all 4 containers):**
![Docker Compose](docs/Docker%20start%20via%20terminal.png)

**Airflow DAG — full pipeline run, all tasks green:**
![Airflow DAG](docs/AirflowPipeline.png)

**n8n automation workflow:**
![n8n Workflow](docs/n8nworkflow.png)

**n8n execution history — proof it actually fired from Airflow:**
![n8n Executions](docs/n8nexutionlog.png)

**Fabric workspace:**
![Fabric Workspace](docs/WorkspaceFabricFlow.png)

**Fabric notebook — bronze → silver Delta tables:**
![Fabric Notebook](docs/Notebookfabric.png)

**Fabric SQL analytics endpoint — gold star schema query:**
![Fabric SQL Query](docs/Fabric%20sql%20query.png)
## Why this project

Employers hiring for Data Analyst / ETL Developer / Data Engineer roles
want to see three things in one place: can you (1) actually clean data
that looks like it came from a real, uncoordinated set of systems,
(2) orchestrate that as a real pipeline instead of a notebook, and
(3) get it in front of business users in a warehouse + BI layer. That's
what this repo demonstrates, tool by tool:

| Tool | Where it shows up |
|---|---|
| **Python / pandas** | `scripts/generate_dirty_data.py`, `scripts/clean_data.py` — real cleaning logic (dates, currency, encoding, dedup) |
| **SQL** | `sql/*.sql` — staging → star schema DDL + transform |
| **Docker / Docker Compose** | `docker-compose.yml` — Postgres + Airflow + n8n, one command to stand up |
| **Apache Airflow** | `airflow/dags/fabricflow_pipeline.py` — 7-task DAG, bronze → silver → gold |
| **n8n** | `n8n/fabricflow_notify.json` — webhook-triggered, LLM-summarized run notifications |
| **Microsoft Fabric** | `fabric/` — Lakehouse Delta tables + Warehouse star-schema views |
| **Power BI** | `powerbi/README.md` — Sales dashboard + a Data Quality dashboard |

## Architecture (short version)

```
Messy CSV/Excel (4 regions, 4 schemas, 1 wrong encoding, 1 multi-sheet Excel)
        │
        ▼
  Airflow DAG (Docker) ── pandas cleaning ── Postgres staging
        │                                         │
        │                                    SQL transform
        │                                         ▼
        │                                  Postgres gold (star schema)
        │                                         │
        ├── n8n webhook → LLM run summary → Discord/Slack
        │                                         │
        ▼                                         ▼
  gold_export/*.parquet ──────────────────► Fabric Lakehouse (Delta)
                                                    │
                                             Fabric Warehouse (views)
                                                    │
                                                Power BI
```

---

## Setup — CLI + VS Code, step by step

### 0. Prerequisites
- Docker Desktop (with WSL2 backend if on Windows)
- VS Code with extensions: **Docker**, **Python**, **SQLTools** (or
  "PostgreSQL" by Chris Kolkman), **Excel Viewer** — install from the
  Extensions panel (`Ctrl+Shift+X`) or via CLI:
  ```bash
  code --install-extension ms-azuretools.vscode-docker
  code --install-extension ms-python.python
  code --install-extension mtxr.sqltools
  code --install-extension mtxr.sqltools-driver-pg
  ```
- A free [Microsoft Fabric trial](https://app.fabric.microsoft.com/) (Fabric → Account manager → Start trial)
- Power BI Desktop installed locally
- (Optional) a Discord or Slack **incoming webhook URL** for notifications

### 1. Clone and open in VS Code
```bash
git clone https://github.com/DEERAJ271/fabricflow.git
cd fabricflow
code .
```

### 2. Python environment (for running scripts outside Docker, e.g. to inspect data)
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
In VS Code: `Ctrl+Shift+P` → **Python: Select Interpreter** → choose `.venv`.

### 3. Configure environment
```bash
cp .env.example .env
# edit .env: at minimum you can leave the Postgres defaults as-is;
# add DISCORD_WEBHOOK_URL / ANTHROPIC_API_KEY if you want the
# n8n notification step to actually post somewhere.
```

### 4. Generate the messy dataset
```bash
source .venv/bin/activate
python scripts/generate_dirty_data.py
```
This writes 4 inconsistent regional CSVs + 1 multi-sheet Excel file into
`data/raw/`. Bump `ROWS_PER_REGION` in `.env` (e.g. to `1000000`) before
running again for a bigger "huge data" demo — expect a few minutes at
that size.

### 5. Bring up the stack
```bash
docker compose up -d --build
docker compose logs -f airflow-init     # wait for "user admin created"
```
- Airflow UI → http://localhost:8080 (user/pass: `admin` / `admin`)
- n8n UI → http://localhost:5678 (user/pass: `admin` / `admin`)

### 6. Import the n8n workflow
- n8n UI → **Workflows** → **Import from File** → select `n8n/fabricflow_notify.json`
- Open it → set the `DISCORD_WEBHOOK_URL` / `ANTHROPIC_API_KEY` credentials
  (n8n → Settings → Variables, or hardcode into the node for the demo)
- **Activate** the workflow so the webhook listens.

### 7. Run the pipeline
- Airflow UI → DAGs → `fabricflow_pipeline` → toggle on → **Trigger DAG**
- Or from the CLI:
  ```bash
  docker compose exec airflow-webserver airflow dags trigger fabricflow_pipeline
  ```
- Watch task logs in the Airflow UI; when `notify_n8n` succeeds, check
  n8n's **Executions** tab and your Discord/Slack channel.

### 8. Push cleaned data into Fabric
- `data/processed/gold_export/*.parquet` now has the star schema exports.
- **Fastest path (recommended given a tight deadline):** open your Fabric
  workspace → Lakehouse → **Files** → drag-and-drop
  `data/processed/gold_export/` and `data/raw/` in as `bronze/`.
- **Automated path (stretch goal, needs an Azure AD app registration):**
  fill in the `FABRIC_*` / `AZURE_*` values in `.env`, then:
  ```bash
  python scripts/load_to_fabric.py
  ```
- Open a Fabric notebook on the Lakehouse, paste in
  `fabric/01_bronze_to_silver_notebook.py`, run all cells.
- In the Warehouse (or Lakehouse SQL endpoint) query editor, run
  `fabric/02_warehouse_gold_views.sql`.

### 9. Build the Power BI dashboard
Follow [`powerbi/README.md`](powerbi/README.md) — connect to the Fabric
Warehouse, build the Sales + Data Quality pages, publish, screenshot.

### 10. Ship it
```bash
git add .
git commit -m "FabricFlow: end-to-end messy-data lakehouse pipeline"
git push origin main
```
Add the architecture diagram image and 2–3 Power BI screenshots to the
README before your final push — a repo with visuals gets read; a repo
that's all code doesn't.

---

## Repo structure
```
fabricflow/
├── README.md               this file
├── ROADMAP.md               day-by-day build plan
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── scripts/
│   ├── generate_dirty_data.py
│   ├── clean_data.py
│   ├── load_to_postgres.py
│   ├── export_gold_parquet.py
│   └── load_to_fabric.py
├── airflow/dags/fabricflow_pipeline.py
├── sql/
│   ├── 01_staging_schema.sql
│   ├── 02_star_schema.sql
│   └── 03_transform_gold.sql
├── n8n/fabricflow_notify.json
├── fabric/
│   ├── 01_bronze_to_silver_notebook.py
│   └── 02_warehouse_gold_views.sql
├── powerbi/README.md
└── docs/architecture.md
```

## What to say about it (README summary / LinkedIn hook)

> Built **FabricFlow**, an end-to-end data engineering pipeline that
> ingests messy multi-source CSV/Excel data (inconsistent schemas,
> encodings, date/currency formats), cleans and orchestrates it with
> **Airflow + Docker**, automates run notifications with **n8n +
> an LLM**, lands it in a **Microsoft Fabric Lakehouse/Warehouse** using
> a medallion architecture, and serves a **Power BI** dashboard on top.

## License
MIT — see `LICENSE`.
