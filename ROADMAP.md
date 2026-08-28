# ROADMAP — Fri Aug 28 → Sun Aug 30

Honest framing first: doing *deep* work in seven tools in two days isn't
really possible, and trying to will produce a demo that breaks when
someone asks a follow-up question. What's realistic — and still fully
legitimate to claim on a resume/LinkedIn — is getting **one real,
working pipeline** where every tool does something genuine, even if
Fabric/Power BI are the thinner layers on top. Prioritize in this order
if time runs out: **Python/SQL cleaning → Docker/Airflow → n8n → Fabric
→ Power BI**. The first three are where an interviewer will actually
probe; Fabric + Power BI mostly need to *look* right and be explainable.

## Friday Aug 28 (today) — core pipeline, local only
- [ ] `git init`, push empty repo skeleton to GitHub (commit early, commit often)
- [ ] Set up venv, install requirements, run `generate_dirty_data.py`
      at a small `ROWS_PER_REGION` (e.g. 5,000) to iterate fast
- [ ] Run `clean_data.py`, sanity-check `data_quality_log.csv` —
      this file is your proof of "handled unorganized data"
- [ ] `docker compose up -d`, get Airflow + Postgres + n8n containers healthy
- [ ] Get the DAG running end-to-end locally (staging → gold in Postgres)
- [ ] Once the DAG works at small scale, bump `ROWS_PER_REGION` to
      500,000–1,000,000+, regenerate, re-run the DAG once for the
      "huge data" version — **do this today**, not Sunday night, so you
      have time if Docker chokes on memory/runtime at that size

**End of Friday checkpoint:** Airflow DAG runs green, Postgres has a
populated `gold.*` star schema, `data/processed/gold_export/*.parquet` exists.

## Saturday Aug 29 — n8n, Fabric, Power BI
- [ ] Import and activate the n8n workflow, wire up a Discord/Slack
      webhook (free, 2-minute setup: Discord → channel → Integrations →
      Webhooks → New Webhook → copy URL into `.env`)
- [ ] Re-trigger the DAG, confirm the notification arrives
- [ ] Start the Fabric trial, create a workspace + Lakehouse + Warehouse
- [ ] Upload `data/raw/` and `data/processed/gold_export/` into Lakehouse
      Files (drag-and-drop — don't burn time on the service-principal
      automated path unless the rest is already done)
- [ ] Run the bronze→silver notebook, run the Warehouse view SQL
- [ ] Connect Power BI Desktop, build the two dashboard pages, publish

**End of Saturday checkpoint:** Fabric has real Delta tables + a
Warehouse with views; Power BI report is built and published.

## Sunday Aug 30 — polish, ship, post
- [ ] Add the architecture diagram + 2–3 dashboard screenshots to the README
- [ ] Record a 30–60s screen capture of: Airflow DAG running → n8n
      notification firing → Power BI dashboard (this GIF/video is worth
      more than any amount of README text on LinkedIn)
- [ ] Final `git push`, tag a `v1.0` release
- [ ] Write and post the LinkedIn post (see below)
- [ ] Update portfolio site + resume with the project link

## LinkedIn post skeleton
```
Built FabricFlow — an end-to-end data engineering pipeline that takes
messy, multi-source CSV/Excel data (inconsistent schemas, encodings,
date & currency formats — the kind you actually get in the real world)
and turns it into a governed, business-ready dataset.

🔧 Stack: Python (pandas) → Docker → Apache Airflow → PostgreSQL →
Microsoft Fabric (Lakehouse + Warehouse, medallion architecture) →
Power BI, with n8n automating pipeline-run notifications using an LLM
to summarize data quality issues in plain English.

📊 [X]M+ raw rows ingested across 4 inconsistent regional sources,
[Y] data quality issues auto-detected and logged, dashboarded in Power BI.

Repo: github.com/DEERAJ271/fabricflow
[attach GIF / screenshots]

#DataEngineering #Airflow #MicrosoftFabric #PowerBI #Python #Docker
```
Fill in the X/Y numbers from your actual `data_quality_log.csv` and
`gold.fact_orders` row count — real numbers read better than round ones.

## If you're short on time by Sunday morning
Cut in this order, not randomly:
1. Skip the automated `load_to_fabric.py` OneLake upload — manual
   drag-and-drop is a legitimate, explainable choice.
2. Skip the LLM-summary node in n8n — a plain webhook → Discord message
   still proves the automation layer works.
3. Do **not** cut the Airflow DAG, the SQL star schema, or the Power BI
   dashboard — those three are what most interviewers will ask about.
