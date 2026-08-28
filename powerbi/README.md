# Power BI — connecting & building the dashboard

## 1. Connect
- Open Power BI Desktop → **Get Data** → **Azure** → **SQL Server / Fabric Warehouse (Beta)**.
- Paste the SQL connection string from your Fabric Warehouse (or Lakehouse
  "SQL analytics endpoint") — find it under the item's **Settings**.
- Sign in with the same Microsoft account used for the Fabric trial.
- Pick **DirectQuery** (near-real-time, no import wait) or **Import**
  (faster visuals, needs manual refresh) — Import is simpler for a demo.

## 2. Build two report pages

**Page 1 — Sales Overview**
- KPI cards: Total Revenue, Order Count, Distinct Customers, Return Rate
- Line chart: Revenue by month (`dim_date.month_name` × `fact_orders.revenue`)
- Bar chart: Revenue by category / region
- Map: Revenue by country
- Slicers: year, region, channel

**Page 2 — Data Quality Dashboard** (this is the page that shows off the
engineering, not just the BI — pull it from `vw_data_quality_summary`)
- Bar chart: rows affected per `issue_type` (duplicates, bad dates, bad
  prices, missing names, negative quantities, encoding fallbacks…)
- Card: total raw rows ingested vs. clean rows written (shows the % cleaned)
- Table: issue_type × source_file breakdown

## 3. Publish
- **Publish** → select your Fabric workspace → this creates a Power BI
  Service report backed by the Warehouse.
- Grab the **Publish to web** or a **shareable link** (if your tenant
  allows it) to embed in the GitHub README and the LinkedIn post.
- Screenshot both pages for the README even if you can't share a live link —
  recruiters look at the screenshot before they click anything.
