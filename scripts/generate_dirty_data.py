"""
generate_dirty_data.py
-----------------------
Generates a large, deliberately messy, multi-source retail dataset to
simulate what a real Data/ETL Engineer actually receives: several
regional CSV exports with different schemas, plus Excel master files,
full of the usual real-world dirtiness (nulls, dupes, mixed date/currency
formats, inconsistent casing, encoding issues, outliers).

Run:
    python scripts/generate_dirty_data.py

Env vars (see .env.example):
    ROWS_PER_REGION   rows generated per region file (default 250_000)
"""
import os
import random
import string
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from faker import Faker

load_dotenv()

random.seed(42)
np.random.seed(42)
fake = Faker()
Faker.seed(42)

ROWS_PER_REGION = int(os.getenv("ROWS_PER_REGION", 250_000))
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(OUT_DIR, exist_ok=True)

REGIONS = {
    # region_key: (display name, column-naming style, file encoding, date style)
    "north":  ("North",  "snake",  "utf-8",   "iso"),
    "south":  ("South",  "camel",  "utf-8",   "us"),
    "east":   ("East",   "title",  "latin-1", "eu"),   # <- intentionally non-UTF8 file
    "west":   ("West",   "upper",  "utf-8",   "text"),
}

CATEGORIES = ["Electronics", "electronics", "ELECTRONICS", "Home & Kitchen",
              "home and kitchen", "Apparel", "apparel ", "Sports", "Books",
              "Toys", "Beauty", "Grocery"]

COUNTRY_VARIANTS = {
    "India": ["India", "india", "IN", "INDIA", "Bharat"],
    "USA": ["USA", "United States", "U.S.A.", "usa", "US"],
    "UK": ["UK", "United Kingdom", "U.K.", "England", "uk"],
    "Germany": ["Germany", "germany", "DE", "Deutschland"],
    "UAE": ["UAE", "United Arab Emirates", "U.A.E.", "uae"],
}

PAYMENT_METHODS = ["Credit Card", "credit_card", "UPI", "upi", "Net Banking",
                    "COD", "cod", "PayPal", "Debit Card"]

DATE_FORMATS = {
    "iso":  "%Y-%m-%d",
    "us":   "%m/%d/%Y",
    "eu":   "%d/%m/%Y",
    "text": "%d-%b-%Y",
}


def messy_price(base_price: float) -> str:
    """Return price as one of several real-world messy string formats."""
    style = random.choice(["plain", "dollar", "usd_suffix", "comma_decimal", "spaced"])
    if style == "plain":
        return f"{base_price:.2f}"
    if style == "dollar":
        return f"${base_price:.2f}"
    if style == "usd_suffix":
        return f"{base_price:.2f} USD"
    if style == "comma_decimal":
        return f"{base_price:.2f}".replace(".", ",")
    return f" {base_price:.2f} "


def messy_date(dt: datetime, fmt_key: str) -> str:
    if random.random() < 0.05:  # 5% of dates come in a random wrong format anyway
        fmt_key = random.choice(list(DATE_FORMATS))
    return dt.strftime(DATE_FORMATS[fmt_key])


def maybe_null(value, null_rate: float):
    return np.nan if random.random() < null_rate else value


def rename_for_style(df: pd.DataFrame, style: str) -> pd.DataFrame:
    mapping_snake = {
        "order_id": "order_id", "order_date": "order_date", "customer_id": "customer_id",
        "customer_name": "customer_name", "email": "email", "country": "country",
        "state": "state", "city": "city", "product_id": "product_id",
        "product_name": "product_name", "category": "category", "quantity": "quantity",
        "unit_price": "unit_price", "payment_method": "payment_method",
        "channel": "channel", "region": "region",
    }
    if style == "snake":
        return df.rename(columns=mapping_snake)
    if style == "camel":
        return df.rename(columns={k: "".join(w.capitalize() if i else w for i, w in enumerate(k.split("_")))
                                   for k in mapping_snake})
    if style == "title":
        return df.rename(columns={k: k.replace("_", " ").title() for k in mapping_snake})
    if style == "upper":
        return df.rename(columns={k: k.upper() for k in mapping_snake})
    return df


def generate_region(region_key: str, n_rows: int) -> pd.DataFrame:
    display, style, encoding, date_style = REGIONS[region_key]
    country_name = random.choice(list(COUNTRY_VARIANTS))
    start = datetime(2023, 1, 1)

    rows = []
    for i in range(n_rows):
        order_date = start + timedelta(days=random.randint(0, 900),
                                        seconds=random.randint(0, 86_400))
        if random.random() < 0.002:  # rare bad-data-entry future date
            order_date = datetime.now() + timedelta(days=random.randint(1, 60))

        qty = random.randint(1, 8)
        if random.random() < 0.01:  # returns entered as negative qty
            qty = -qty

        base_price = round(random.uniform(4.0, 799.0), 2)

        rows.append({
            "order_id": f"{region_key.upper()}-{100000 + i}",
            "order_date": messy_date(order_date, date_style),
            "customer_id": f"CUST{random.randint(1, n_rows // 3):07d}",
            "customer_name": maybe_null(fake.name(), 0.03),
            "email": maybe_null(fake.email(), 0.05),
            "country": random.choice(COUNTRY_VARIANTS[country_name]),
            "state": maybe_null(fake.state(), 0.08),
            "city": maybe_null(f"  {fake.city()}  ".upper() if random.random() < 0.3 else fake.city(), 0.10),
            "product_id": f"P{random.randint(1, 4000):05d}",
            "product_name": fake.catch_phrase(),
            "category": random.choice(CATEGORIES),
            "quantity": qty,
            "unit_price": messy_price(base_price),
            "payment_method": random.choice(PAYMENT_METHODS),
            "channel": random.choice(["Online", "online", "In-Store", "in store", "Mobile App"]),
            "region": display,
        })

    df = pd.DataFrame(rows)

    # inject exact duplicate rows (~2%)
    dupe_frac = 0.02
    dupes = df.sample(frac=dupe_frac, random_state=1)
    df = pd.concat([df, dupes], ignore_index=True)

    # inject a few completely blank rows (real files have these)
    blanks = pd.DataFrame([{} for _ in range(max(1, n_rows // 20000))])
    df = pd.concat([df, blanks], ignore_index=True)

    return rename_for_style(df, style), encoding


def generate_customers_excel(n_customers: int):
    """Messy multi-sheet Excel customer master with duplicate + inconsistent records."""
    records = []
    for i in range(n_customers):
        cust_id = f"CUST{i:07d}"
        phone_style = random.choice(["+91-{}", "0{}", "{}", "(0{})"])
        phone_digits = "".join(random.choices(string.digits, k=10))
        records.append({
            "CustomerID": cust_id,
            "Full Name": fake.name(),
            "Phone": phone_style.format(phone_digits),
            "SignupDate": messy_date(fake.date_time_between(start_date="-3y", end_date="now"),
                                      random.choice(list(DATE_FORMATS))),
            "Segment": random.choice(["Retail", "retail", "Wholesale", "VIP", "vip "]),
            "Country": random.choice(sum(COUNTRY_VARIANTS.values(), [])),
        })
    df_customers = pd.DataFrame(records)
    # duplicate ~3% of customers with slightly different casing (classic dedup challenge)
    dupes = df_customers.sample(frac=0.03, random_state=2).copy()
    dupes["Full Name"] = dupes["Full Name"].str.upper()
    df_customers = pd.concat([df_customers, dupes], ignore_index=True)

    clean_categories = sorted(set(c.strip().title() for c in CATEGORIES))
    categories_df = pd.DataFrame({
        "CategoryCode": [f"C{i:03d}" for i in range(1, len(clean_categories) + 1)],
        "CategoryName": clean_categories,
    })

    path = os.path.join(OUT_DIR, "customers_master.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df_customers.to_excel(writer, sheet_name="Customers", index=False)
        categories_df.to_excel(writer, sheet_name="Categories", index=False)
    print(f"  wrote {path}  ({len(df_customers):,} customer rows, 2 sheets)")


def main():
    print(f"Generating messy dataset -> {os.path.abspath(OUT_DIR)}")
    print(f"ROWS_PER_REGION = {ROWS_PER_REGION:,}  (x{len(REGIONS)} regions)")

    total = 0
    for region_key in REGIONS:
        df, encoding = generate_region(region_key, ROWS_PER_REGION)
        out_path = os.path.join(OUT_DIR, f"orders_{region_key}.csv")
        df.to_csv(out_path, index=False, encoding=encoding)
        total += len(df)
        print(f"  wrote {out_path}  ({len(df):,} rows, encoding={encoding})")

    generate_customers_excel(n_customers=max(5000, ROWS_PER_REGION // 20))

    print(f"\nDone. ~{total:,} raw order rows across {len(REGIONS)} inconsistent regional files "
          f"+ 1 multi-sheet Excel master. Increase ROWS_PER_REGION in .env for a bigger run.")


if __name__ == "__main__":
    main()
