import pandas as pd
import json
from pathlib import Path

BASE = Path("data/raw/dataset")
OUT = Path("reports")
OUT.mkdir(exist_ok=True)

orders = pd.read_csv(BASE / "orders.csv")
customers = pd.read_csv(BASE / "customers.csv")
stores = pd.read_csv(BASE / "stores.csv")
riders = pd.read_csv(BASE / "riders.csv")
experiment = pd.read_csv(BASE / "experiment_assignment.csv")

print("\n========== 1. BASIC COUNTS ==========")
print("Orders:", len(orders))
print("Customers:", len(customers))
print("Stores:", len(stores))
print("Riders:", len(riders))
print("Experiment assignments:", len(experiment))

print("\n========== 2. DUPLICATES ==========")
print("Exact duplicate rows:", orders.duplicated().sum())
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())
print("Unique order IDs:", orders["order_id"].nunique())

print("\n========== 3. MISSING VALUES ==========")
print(orders.isna().sum().to_string())

print("\n========== 4. ORDER STATUS ==========")
print(orders["status"].value_counts(dropna=False).to_string())

print("\n========== 5. TEST ORDERS ==========")
print(orders["is_test"].value_counts(dropna=False).to_string())

print("\n========== 6. REFUND / NEGATIVE VALUES ==========")
print("Statuses containing REFUND:")
print(orders.loc[
    orders["status"].astype(str).str.contains("refund", case=False, na=False),
    "status"
].value_counts().to_string())

for col in ["gmv", "discount", "delivery_fee"]:
    print(f"Negative {col} rows:", (orders[col] < 0).sum())

print("\n========== 7. CITY VARIATIONS ==========")
for name, df in [
    ("orders", orders),
    ("customers", customers),
    ("stores", stores),
    ("riders", riders)
]:
    print(f"\n{name}:")
    print(df["city"].astype("string").value_counts(dropna=False).to_string())

print("\n========== 8. TIMESTAMP FORMATS ==========")
ts = orders["created_at"].astype("string")

print("Total timestamps:", len(ts))
print("UTC Z suffix:", ts.str.endswith("Z", na=False).sum())
print("Explicit timezone offsets:",
      ts.str.contains(r"[+-]\d{2}:\d{2}$", regex=True, na=False).sum())
print("Timezone-naive-looking timestamps:",
      (~ts.str.contains(r"(Z|[+-]\d{2}:\d{2})$", regex=True, na=False)).sum())

parsed = pd.to_datetime(orders["created_at"], errors="coerce", utc=True)
print("Unparseable timestamps:", parsed.isna().sum())
print("Earliest parsed timestamp:", parsed.min())
print("Latest parsed timestamp:", parsed.max())

print("\n========== 9. RELATIONSHIP CHECKS ==========")
for col, reference, label in [
    ("customer_id", customers, "customer_id"),
    ("store_id", stores, "store_id"),
    ("rider_id", riders, "rider_id")
]:
    missing = ~orders[col].isin(reference[label])
    print(f"Orders with unknown {col}:", missing.sum())

print("Duplicate customer records:", customers["customer_id"].duplicated().sum())
print("Duplicate store records:", stores["store_id"].duplicated().sum())
print("Duplicate rider records:", riders["rider_id"].duplicated().sum())
print("Duplicate experiment assignments:",
      experiment["customer_id"].duplicated().sum())

print("\n========== 10. DELIVERY DATA ==========")
print("Missing delivered_minutes:", orders["delivered_minutes"].isna().sum())
print("Zero/negative delivered_minutes:",
      (orders["delivered_minutes"] <= 0).sum())
print("Missing promised_minutes:", orders["promised_minutes"].isna().sum())

print("\n========== 11. NIGHT COST CONFIGURATION ==========")
with open(BASE / "cost_sheet.json", encoding="utf-8") as f:
    print(json.dumps(json.load(f), indent=2))

print("\n========== AUDIT COMPLETE ==========")
