import pandas as pd
from pathlib import Path

orders = pd.read_csv("data/processed/orders_non_test.csv")
stores = pd.read_csv("data/raw/dataset/stores.csv")

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

night = orders[
    orders["order_date"].between(
        pd.Timestamp("2026-09-28").date(),
        pd.Timestamp("2026-11-22").date()
    )
    & orders["hour"].between(0, 3)
].copy()

stores["night_enabled"] = (
    stores["night_enabled"].astype(str).str.lower().isin(["true", "1"])
)

night = night.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left"
)

print("========== NON-NIGHT-ENABLED STORE RECORDS ==========")

outside = night[night["night_enabled"] != True]

print("Total records:", len(outside))
print("\nBy status:")
print(outside.groupby("status").size().to_string())

print("\nBy store and status:")
print(
    outside.groupby(["store_id", "status"])
    .size()
    .unstack(fill_value=0)
    .to_string()
)

print("\nStore details:")
print(
    stores[~stores["night_enabled"]]
    [["store_id", "city", "night_enabled"]]
    .to_string(index=False)
)

print("\n========== REFUND-TO-ORIGINAL ORDER MATCH ==========")

all_order_ids = set(orders["order_id"].astype(str))

refunds = night[night["status"].eq("REFUNDED")].copy()
refunds["possible_original_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)
refunds["original_found"] = refunds["possible_original_id"].isin(all_order_ids)

print("Refund records:", len(refunds))
print("Refunds with matching original ID:", refunds["original_found"].sum())
print("Refunds without matching original ID:", (~refunds["original_found"]).sum())

print("\nRefund matching by store type:")
print(
    refunds.groupby("night_enabled")["original_found"]
    .agg(["count", "sum"])
    .to_string()
)

print("\nSample matched refunds:")
print(
    refunds[refunds["original_found"]][
        ["order_id", "possible_original_id", "store_id",
         "night_enabled", "gmv"]
    ].head(10).to_string(index=False)
)

print("\n========== NIGHT DELIVERED ORDERS BY STORE TYPE ==========")
print(
    night.groupby(["night_enabled", "status"])
    .size()
    .unstack(fill_value=0)
    .to_string()
)

print("\n========== COMPLETE ==========")
