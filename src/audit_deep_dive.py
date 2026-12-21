import pandas as pd
from pathlib import Path

BASE = Path("data/raw/dataset")
orders = pd.read_csv(BASE / "orders.csv")

print("PANDAS VERSION:", pd.__version__)

# 1. Inspect timestamp formats
ts = orders["created_at"].astype("string").str.strip()
aware_mask = ts.str.endswith("Z", na=False)
naive_mask = ~aware_mask

print("\n========== TIMESTAMP INVESTIGATION ==========")
print("UTC-style rows:", aware_mask.sum())
print("No-timezone rows:", naive_mask.sum())

print("\nUTC-style examples:")
print(ts[aware_mask].head(8).to_string(index=False))

print("\nNo-timezone examples:")
print(ts[naive_mask].head(12).to_string(index=False))

# Parse each group separately for diagnosis only.
parsed_utc = pd.to_datetime(ts[aware_mask], format="mixed",
                            errors="coerce", utc=True)
parsed_naive = pd.to_datetime(ts[naive_mask], format="mixed",
                              errors="coerce")

print("\nUTC-style parse failures:", parsed_utc.isna().sum())
print("No-timezone parse failures:", parsed_naive.isna().sum())
print("No-timezone parsed range:",
      parsed_naive.min(), "to", parsed_naive.max())

print("\nTimestamp styles by source system:")
style = pd.Series("NO_TIMEZONE", index=orders.index)
style.loc[aware_mask] = "UTC_Z"
print(pd.crosstab(orders["source_system"], style).to_string())

# 2. Investigate duplicate order IDs
print("\n========== DUPLICATE ORDER INVESTIGATION ==========")
dup = orders[orders["order_id"].duplicated(keep=False)].copy()
print("Rows belonging to duplicate-ID groups:", len(dup))
print("Duplicate-ID groups:", dup["order_id"].nunique())

print("\nDuplicate group sizes:")
print(dup.groupby("order_id").size().value_counts().sort_index().to_string())

compare_cols = [
    "customer_id", "store_id", "rider_id", "city", "created_at",
    "status", "gmv", "discount", "delivery_fee", "is_test"
]
conflict_counts = dup.groupby("order_id")[compare_cols].nunique(dropna=False)
conflicting_ids = conflict_counts.index[(conflict_counts > 1).any(axis=1)]

print("\nDuplicate IDs with conflicting values:",
      len(conflicting_ids))

if len(conflicting_ids):
    print("\nExamples of conflicting duplicate records:")
    print(
        dup[dup["order_id"].isin(conflicting_ids[:5])]
        [["order_id"] + compare_cols]
        .sort_values("order_id")
        .to_string(index=False)
    )

# 3. Verify test orders vs unknown customers
print("\n========== TEST ORDER / CUSTOMER CHECK ==========")
customers = pd.read_csv(BASE / "customers.csv")
unknown_customer = ~orders["customer_id"].isin(customers["customer_id"])

print("Test orders:", orders["is_test"].eq(True).sum())
print("Unknown customer orders:", unknown_customer.sum())
print("Unknown customer AND test orders:",
      (unknown_customer & orders["is_test"].eq(True)).sum())
print("Unknown customer AND non-test orders:",
      (unknown_customer & orders["is_test"].eq(False)).sum())

print("\nTest flag by customer match:")
print(pd.crosstab(orders["is_test"], unknown_customer,
                  rownames=["is_test"],
                  colnames=["customer_missing"]).to_string())

# 4. Refund and cancellation details
print("\n========== STATUS / FINANCIAL CHECK ==========")
print(pd.crosstab(orders["status"], orders["is_test"]).to_string())
print("\nStatus-wise GMV totals:")
print(orders.groupby("status")["gmv"].agg(["count", "sum", "min", "max"]).to_string())

print("\n========== INVESTIGATION COMPLETE ==========")
