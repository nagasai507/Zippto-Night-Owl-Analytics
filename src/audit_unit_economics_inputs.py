import pandas as pd
import json
from pathlib import Path

BASE = Path("data/raw/dataset")
orders = pd.read_csv("data/processed/orders_non_test.csv")
stores = pd.read_csv(BASE / "stores.csv")
rider_cost = pd.read_csv(BASE / "cost_rider_by_hour.csv")

# Parse the already-normalized IST timestamps
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    format="mixed",
    errors="coerce"
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

night = orders[
    orders["hour"].between(0, 3)
].copy()

delivered_night = night[
    night["status"].eq("DELIVERED")
].copy()

print("========== DATA PERIOD ==========")
print("Earliest order:", orders["created_at_ist"].min())
print("Latest order:", orders["created_at_ist"].max())
print("Distinct order dates:", orders["order_date"].nunique())

print("\n========== NIGHT ORDER COUNTS ==========")
print("All non-test orders:", len(orders))
print("All orders in 00:00-03:59 IST:", len(night))
print("Delivered night orders:", len(delivered_night))
print("Refunded night rows:", night["status"].eq("REFUNDED").sum())
print("Cancelled night rows:", night["status"].eq("CANCELLED").sum())

print("\nNight orders by date:")
print(
    night.groupby("order_date").size()
    .to_string()
)

print("\nFirst date with delivered night orders:",
      delivered_night["order_date"].min())
print("Last date with delivered night orders:",
      delivered_night["order_date"].max())

print("\n========== NIGHT-ENABLED STORES ==========")
print(stores.to_string(index=False))
enabled = stores[stores["night_enabled"].astype(str).str.lower().isin(
    ["true", "1"]
)]
print("\nNight-enabled store count:", len(enabled))
print("Night-enabled stores by city:")
print(enabled.groupby("city").size().to_string())

print("\n========== NIGHT ORDERS BY STORE ==========")
print(
    delivered_night.groupby(["city", "store_id"])
    .size()
    .sort_values(ascending=False)
    .to_string()
)

print("\n========== RIDER COST COVERAGE ==========")
print(rider_cost.to_string(index=False))
print("Rider cost rows:", len(rider_cost))
print("Unique hours:", rider_cost["hour"].nunique())
print("Missing rider costs:", rider_cost["rider_cost_per_order"].isna().sum())

print("\n========== COST SHEET ==========")
with open(BASE / "cost_sheet.json", encoding="utf-8") as f:
    print(json.dumps(json.load(f), indent=2))

print("\n========== NIGHT ORDER HOURLY DISTRIBUTION ==========")
print(
    delivered_night.groupby("hour").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum")
    ).to_string()
)

print("\n========== UNIT ECONOMICS INPUT AUDIT COMPLETE ==========")
