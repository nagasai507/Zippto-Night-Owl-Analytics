import pandas as pd

orders = pd.read_csv("data/processed/orders_non_test.csv")

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

refunds = orders[orders["status"].eq("REFUNDED")].copy()
originals = orders[orders["status"].eq("DELIVERED")].copy()

refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

originals = originals.rename(columns={
    "order_id": "original_order_id",
    "created_at_ist": "original_created_at",
    "gmv": "original_gmv"
})

linked = refunds.merge(
    originals[
        ["original_order_id", "original_created_at", "original_gmv",
         "city", "store_id"]
    ],
    on="original_order_id",
    how="left",
    indicator=True
)

linked["original_hour"] = linked["original_created_at"].dt.hour
linked["refund_hour"] = linked["created_at_ist"].dt.hour
linked["hours_after_original"] = (
    linked["created_at_ist"] - linked["original_created_at"]
).dt.total_seconds() / 3600

print("========== FULL DATASET REFUND LINKAGE ==========")
print("Total refund records:", len(refunds))
print("Matched to delivered originals:",
      (linked["_merge"] == "both").sum())
print("Unmatched refunds:",
      (linked["_merge"] != "both").sum())

print("\nRefunds per original order:")
print("Unique original orders:", linked["original_order_id"].nunique())
print("Duplicate refund references:",
      linked["original_order_id"].duplicated().sum())

print("\nOriginal order hour distribution:")
print(linked["original_hour"].value_counts().sort_index().to_string())

print("\nRefund issue hour distribution:")
print(linked["refund_hour"].value_counts().sort_index().to_string())

print("\nHours between original and refund:")
print(linked["hours_after_original"].describe().round(2).to_string())

print("\n========== REFUND AMOUNTS BY ORIGINAL HOUR ==========")
print(
    linked.groupby("original_hour").agg(
        refund_count=("order_id", "count"),
        refund_gmv=("gmv", "sum"),
        original_gmv=("original_gmv", "sum")
    ).round(2).to_string()
)

night_originals = linked[linked["original_hour"].between(0, 3)]

print("\n========== REFUNDS FOR ACTUAL NIGHT ORDERS ==========")
print("Refunds linked to original night orders:", len(night_originals))
print("Refund GMV:", round(night_originals["gmv"].sum(), 2))
print("Original GMV:", round(night_originals["original_gmv"].sum(), 2))

print("\n========== COMPLETE ==========")
