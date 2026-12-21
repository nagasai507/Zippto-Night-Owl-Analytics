import pandas as pd
from pathlib import Path

BASE = Path("data/raw/dataset")
orders = pd.read_csv("data/processed/orders_non_test.csv")
stores = pd.read_csv(BASE / "stores.csv")

# Recover IST timestamps from the saved cleaned file.
orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

launch_date = pd.Timestamp("2026-09-28").date()
end_date = pd.Timestamp("2026-11-22").date()

night = orders[
    orders["order_date"].between(launch_date, end_date)
    & orders["hour"].between(0, 3)
].copy()

enabled_stores = stores.loc[
    stores["night_enabled"].astype(str).str.lower().isin(["true", "1"]),
    ["store_id", "city"]
].copy()

print("========== LAUNCH PERIOD VALIDATION ==========")
print("Launch date:", launch_date)
print("Last included date:", end_date)
print("Number of nights:", len(pd.date_range(launch_date, end_date)))
print("Night orders in launch period:", len(night))

print("\n========== NIGHT STATUS RECONCILIATION ==========")
print(
    night.groupby("status").agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        missing_delivery_time=("delivered_minutes", lambda x: x.isna().sum())
    ).to_string()
)

print("\n========== NIGHT STORE COVERAGE ==========")
print("Night-enabled stores:", len(enabled_stores))
print("Orders at night-enabled stores:",
      night["store_id"].isin(enabled_stores["store_id"]).sum())
print("Orders at non-night-enabled stores:",
      (~night["store_id"].isin(enabled_stores["store_id"])).sum())

# Build every expected store-night combination.
dates = pd.date_range(launch_date, end_date).date
grid = pd.MultiIndex.from_product(
    [enabled_stores["store_id"], dates],
    names=["store_id", "order_date"]
).to_frame(index=False)

store_night_orders = (
    night[night["store_id"].isin(enabled_stores["store_id"])]
    .groupby(["store_id", "order_date"])
    .size()
    .rename("all_orders")
    .reset_index()
)

store_night_delivered = (
    night[
        night["store_id"].isin(enabled_stores["store_id"])
        & night["status"].eq("DELIVERED")
    ]
    .groupby(["store_id", "order_date"])
    .size()
    .rename("delivered_orders")
    .reset_index()
)

grid = grid.merge(
    store_night_orders,
    on=["store_id", "order_date"],
    how="left"
).merge(
    store_night_delivered,
    on=["store_id", "order_date"],
    how="left"
)

grid[["all_orders", "delivered_orders"]] = (
    grid[["all_orders", "delivered_orders"]].fillna(0).astype(int)
)

print("Expected store-nights:", len(grid))
print("Store-nights with any orders:", (grid["all_orders"] > 0).sum())
print("Store-nights with zero orders:", (grid["all_orders"] == 0).sum())
print("Store-nights with delivered orders:",
      (grid["delivered_orders"] > 0).sum())
print("Total delivered orders in enabled stores:",
      grid["delivered_orders"].sum())

print("\nZero-order store-nights by city:")
grid = grid.merge(
    enabled_stores[["store_id", "city"]],
    on="store_id",
    how="left"
)
print(
    grid[grid["all_orders"] == 0]
    .groupby("city")
    .size()
    .to_string()
)

print("\n========== REFUND INVESTIGATION ==========")
refunds = night[night["status"].eq("REFUNDED")]

print("Refund rows:", len(refunds))
print("Refund GMV total:", round(refunds["gmv"].sum(), 2))
print("Refund discount total:", round(refunds["discount"].sum(), 2))
print("Refund delivery fee total:", round(refunds["delivery_fee"].sum(), 2))
print("Refunds with delivery time:",
      refunds["delivered_minutes"].notna().sum())
print("Refunds without delivery time:",
      refunds["delivered_minutes"].isna().sum())

print("\nRefund examples:")
print(
    refunds[
        ["order_id", "store_id", "created_at_ist", "gmv",
         "discount", "delivery_fee", "delivered_minutes"]
    ].head(10).to_string(index=False)
)

print("\n========== CITY-LEVEL NIGHT ORDERS ==========")
print(
    night.groupby(["city", "status"])
    .size()
    .unstack(fill_value=0)
    .to_string()
)

print("\n========== VALIDATION COMPLETE ==========")
