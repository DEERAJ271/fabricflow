"""
clean_data.py
--------------
Bronze -> Silver: reads every raw regional CSV (different schemas,
different encodings) + the Excel customer master, harmonizes them into
one clean orders table, and writes a data-quality log describing every
issue it fixed (this log is what feeds the Power BI "Data Quality"
dashboard).

Run:
    python scripts/clean_data.py
"""
import glob
import os
import re
from datetime import datetime, timezone

import chardet
import pandas as pd

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)

COLUMN_MAP = {
    # every messy source variant -> canonical snake_case name
    "order_id": "order_id", "orderid": "order_id",
    "order_date": "order_date", "orderdate": "order_date",
    "customer_id": "customer_id", "customerid": "customer_id",
    "customer_name": "customer_name", "customername": "customer_name",
    "email": "email",
    "country": "country",
    "state": "state",
    "city": "city",
    "product_id": "product_id", "productid": "product_id",
    "product_name": "product_name", "productname": "product_name",
    "category": "category",
    "quantity": "quantity",
    "unit_price": "unit_price", "unitprice": "unit_price",
    "payment_method": "payment_method", "paymentmethod": "payment_method",
    "channel": "channel",
    "region": "region",
}

COUNTRY_STANDARD = {
    "india": "India", "in": "India", "bharat": "India",
    "usa": "USA", "united states": "USA", "u.s.a.": "USA", "us": "USA",
    "uk": "UK", "united kingdom": "UK", "u.k.": "UK", "england": "UK",
    "germany": "Germany", "de": "Germany", "deutschland": "Germany",
    "uae": "UAE", "united arab emirates": "UAE", "u.a.e.": "UAE",
}

quality_log = []  # list of dicts: {source_file, issue_type, detail, row_count}


def log_issue(source_file, issue_type, detail, row_count):
    quality_log.append({
        "source_file": source_file, "issue_type": issue_type,
        "detail": detail, "row_count": row_count,
        "logged_at": datetime.now(timezone.utc).isoformat(),
    })


def detect_encoding(path, sample_size=100_000):
    with open(path, "rb") as f:
        raw = f.read(sample_size)
    return chardet.detect(raw)["encoding"] or "utf-8"


def parse_price(val):
    """Turn '$19.99' / '19,99' / '19.99 USD' / ' 19.99 ' into a float."""
    if pd.isna(val):
        return None
    s = str(val).strip().replace("USD", "").replace("$", "").strip()
    # European comma-decimal, e.g. "19,99" with no thousands separator
    if re.match(r"^\d+,\d{2}$", s):
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return None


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
        return pd.to_datetime(s, dayfirst=False, errors="raise")
    except Exception:
        return None


def load_region_file(path: str) -> pd.DataFrame:
    fname = os.path.basename(path)
    encoding = detect_encoding(path)
    try:
        df = pd.read_csv(path, encoding=encoding)
    except UnicodeDecodeError:
        log_issue(fname, "encoding_fallback", f"utf-8 read failed, retried with {encoding}", 0)
        df = pd.read_csv(path, encoding=encoding, encoding_errors="replace")

    before = len(df)
    df = df.dropna(how="all")  # drop fully-blank injected rows
    if before != len(df):
        log_issue(fname, "blank_rows_dropped", "fully empty rows removed", before - len(df))

    df.columns = [COLUMN_MAP.get(re.sub(r"[\s_]", "", c).lower(), c) for c in df.columns]
    df["__source_file"] = fname
    return df


def standardize(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)

    # dates
    df["order_date_parsed"] = df["order_date"].apply(parse_date)
    bad_dates = df["order_date_parsed"].isna().sum()
    if bad_dates:
        log_issue("orders_combined", "unparseable_date", "order_date could not be parsed", int(bad_dates))
    future_dates = (df["order_date_parsed"] > datetime.now()).sum()
    if future_dates:
        log_issue("orders_combined", "future_date", "order_date is in the future (data-entry error)", int(future_dates))

    # price
    df["unit_price_clean"] = df["unit_price"].apply(parse_price)
    bad_price = df["unit_price_clean"].isna().sum()
    if bad_price:
        log_issue("orders_combined", "unparseable_price", "unit_price could not be parsed", int(bad_price))

    # quantity / returns
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    returns = (df["quantity"] < 0).sum()
    if returns:
        log_issue("orders_combined", "negative_quantity_return", "quantity < 0, flagged as return", int(returns))
    df["is_return"] = df["quantity"] < 0

    # text normalization
    for col in ["country", "category", "channel", "payment_method", "city", "customer_name"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[df[col].isin(["nan", "None", ""]), col] = None

    df["country_clean"] = df["country"].str.lower().map(COUNTRY_STANDARD).fillna(df["country"])
    df["category_clean"] = df["category"].str.strip().str.title()
    df["channel_clean"] = df["channel"].str.strip().str.title().replace({"In Store": "In-Store"})
    df["payment_method_clean"] = (df["payment_method"].str.replace("_", " ", regex=False)
                                   .str.strip().str.title())

    nulls_customer_name = df["customer_name"].isna().sum()
    if nulls_customer_name:
        log_issue("orders_combined", "missing_customer_name", "customer_name missing", int(nulls_customer_name))

    return df


def main():
    files = sorted(glob.glob(os.path.join(RAW_DIR, "orders_*.csv")))
    if not files:
        raise SystemExit(f"No raw files found in {RAW_DIR}. Run generate_dirty_data.py first.")

    frames = [load_region_file(f) for f in files]
    combined = pd.concat(frames, ignore_index=True, sort=False)
    raw_count = len(combined)

    combined = standardize(combined)

    # dedup
    before = len(combined)
    combined = combined.drop_duplicates(
        subset=["order_id", "customer_id", "product_id", "order_date"], keep="first"
    )
    dupes_removed = before - len(combined)
    if dupes_removed:
        log_issue("orders_combined", "duplicate_rows_removed", "exact duplicate order rows", dupes_removed)

    final_cols = {
        "order_id": "order_id", "order_date_parsed": "order_date", "customer_id": "customer_id",
        "customer_name": "customer_name", "email": "email", "country_clean": "country",
        "state": "state", "city": "city", "product_id": "product_id", "product_name": "product_name",
        "category_clean": "category", "quantity": "quantity", "unit_price_clean": "unit_price",
        "payment_method_clean": "payment_method", "channel_clean": "channel", "region": "region",
        "is_return": "is_return", "__source_file": "source_file",
    }
    clean = combined[list(final_cols)].rename(columns=final_cols)
    clean["revenue"] = (clean["quantity"] * clean["unit_price"]).round(2)

    out_parquet = os.path.join(OUT_DIR, "orders_clean.parquet")
    clean.to_parquet(out_parquet, index=False)

    log_df = pd.DataFrame(quality_log)
    log_path = os.path.join(OUT_DIR, "data_quality_log.csv")
    log_df.to_csv(log_path, index=False)

    print(f"Raw rows ingested   : {raw_count:,}")
    print(f"Clean rows written  : {len(clean):,}  -> {out_parquet}")
    print(f"Quality issues found: {len(log_df):,} logged entries -> {log_path}")
    print(f"  issue breakdown:\n{log_df['issue_type'].value_counts().to_string() if len(log_df) else '  (none)'}")


if __name__ == "__main__":
    main()
