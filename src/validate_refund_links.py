import pandas as pd
import numpy as np

orders = pd.read_csv("data/processed/orders_non_test.csv")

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

refunds = night[night["status"].eq("REFUNDED")].copy()
refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

originals = orders[
    ["order_id", "status", "created_at_ist", "city", "store_id",
     "gmv", "discount", "delivery_fee", "delivered_minutes"]
].copy()

originals = originals.rename(columns={
    "order_id": "original_order_id",
    "status": "original_status",
    "created_at_ist": "original_created_at",
    "city": "original_city",
    "store_id": "original_store_id",
    "gmv": "original_gmv",
    "discount": "original_discount",
    "delivery_fee": "original_delivery_fee",
    "delivered_minutes": "original_delivered_minutes"
})

linked = refunds.merge(
    originals,
    on="original_order_id",
    how="left",
    validate="one_to_one"
)

linked["refund_pct_of_original_gmv"] = np.where(
    linked["original_gmv"].abs() > 0,
    linked["gmv"].abs() / linked["original_gmv"].abs() * 100,
    np.nan
)

linked["same_city"] = linked["city"].eq(linked["original_city"])
linked["same_store"] = linked["store_id"].eq(linked["original_store_id"])

print("========== REFUND LINKAGE ==========")
print("Refunds:", len(linked))
print("Original records found:", linked["original_status"].notna().sum())
print("\nOriginal order status:")
print(linked["original_status"].value_counts(dropna=False).to_string())

print("\nSame city:", linked["same_city"].sum())
print("Same store:", linked["same_store"].sum())

print("\nRefund amount vs original GMV:")
print(linked["refund_pct_of_original_gmv"].describe().round(2).to_string())

print("\nOriginal order date/hour:")
print("Original dates:")
print(linked["original_created_at"].dt.date.value_counts().head(10).to_string())
print("\nOriginal hour:")
print(linked["original_created_at"].dt.hour.value_counts().sort_index().to_string())

print("\nRefund date/hour:")
print(linked["created_at_ist"].dt.hour.value_counts().sort_index().to_string())

print("\n========== SAMPLE LINKED RECORDS ==========")
print(
    linked[
        ["order_id", "original_order_id", "original_status",
         "created_at_ist", "original_created_at",
         "city", "original_city", "gmv", "original_gmv",
         "refund_pct_of_original_gmv"]
    ].head(15).to_string(index=False)
)

print("\n========== REFUND RECONCILIATION ==========")
print("Refund GMV total:", round(linked["gmv"].sum(), 2))
print("Original GMV total:", round(linked["original_gmv"].sum(), 2))
print("Combined GMV:", round(
    linked["gmv"].sum() + linked["original_gmv"].sum(), 2
))

print("\n========== COMPLETE ==========")
