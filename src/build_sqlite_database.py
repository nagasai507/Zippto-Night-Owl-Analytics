import json
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw" / "dataset"
PROCESSED = BASE / "data" / "processed"
DB_PATH = PROCESSED / "zippto_analysis.db"

PROCESSED.mkdir(parents=True, exist_ok=True)

tables = {
    "orders_raw": RAW / "orders.csv",
    "order_economics": PROCESSED / "order_economics.csv.gz",
    "customers": RAW / "customers.csv",
    "experiment_assignment": RAW / "experiment_assignment.csv",
    "stores": RAW / "stores.csv",
    "riders": RAW / "riders.csv",
    "rider_cost_by_hour": RAW / "cost_rider_by_hour.csv",
}

if DB_PATH.exists():
    DB_PATH.unlink()

with sqlite3.connect(DB_PATH) as conn:
    for table_name, file_path in tables.items():
        print(f"Loading {table_name}...")

        df = pd.read_csv(file_path)

        df.to_sql(
            table_name,
            conn,
            if_exists="replace",
            index=False,
            chunksize=10000
        )

        print(f"  Loaded {len(df):,} rows")

    with open(RAW / "cost_sheet.json", encoding="utf-8") as f:
        costs = json.load(f)

    pd.DataFrame([costs]).to_sql(
        "cost_sheet",
        conn,
        if_exists="replace",
        index=False
    )

    indexes = [
        "CREATE INDEX idx_raw_order_id ON orders_raw(order_id)",
        "CREATE INDEX idx_econ_order_id ON order_economics(order_id)",
        "CREATE INDEX idx_econ_customer_id ON order_economics(customer_id)",
        "CREATE INDEX idx_econ_city ON order_economics(city)",
        "CREATE INDEX idx_econ_date ON order_economics(order_date)",
        "CREATE INDEX idx_assignment_customer ON experiment_assignment(customer_id)",
        "CREATE INDEX idx_customers_customer ON customers(customer_id)",
    ]

    for statement in indexes:
        conn.execute(statement)

    print("\nDATABASE TABLE SUMMARY")
    for table_name in list(tables) + ["cost_sheet"]:
        count = conn.execute(
            f'SELECT COUNT(*) FROM "{table_name}"'
        ).fetchone()[0]
        print(f"{table_name}: {count:,} rows")

    print("\nIntegrity check:", conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0])

print(f"\nDatabase created: {DB_PATH}")