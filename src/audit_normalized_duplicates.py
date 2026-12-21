import pandas as pd
from pathlib import Path

BASE = Path("data/raw/dataset")
orders = pd.read_csv(BASE / "orders.csv")

print("========== NORMALIZED DUPLICATE INVESTIGATION ==========")

# 1. Normalize city names
city_map = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

orders["city_norm"] = (
    orders["city"].astype("string").str.strip().str.lower().map(city_map)
)

print("\nUnmapped city rows:", orders["city_norm"].isna().sum())
print("Normalized city counts:")
print(orders["city_norm"].value_counts(dropna=False).to_string())

# 2. Convert both timestamp sources to IST
orders["created_at_ist"] = pd.NaT

app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

app_times = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    format="mixed",
    errors="coerce"
)

legacy_times = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    format="mixed",
    errors="coerce",
    utc=True
)

orders.loc[app_mask, "created_at_ist"] = (
    app_times.dt.tz_localize("Asia/Kolkata").values
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_times.dt.tz_convert("Asia/Kolkata").values
)

print("\nTimestamp conversion failures:",
      orders["created_at_ist"].isna().sum())

# 3. Compare duplicate IDs after normalization
duplicate_rows = orders[
    orders["order_id"].duplicated(keep=False)
].copy()

comparison_cols = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_norm",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

# Give missing values a consistent representation for hashing.
normalized = duplicate_rows[["order_id"] + comparison_cols].copy()
normalized = normalized.fillna("<MISSING>")

normalized["_signature"] = pd.util.hash_pandas_object(
    normalized[comparison_cols], index=False
).astype("string")

signature_counts = normalized.groupby("order_id")["_signature"].nunique()

print("\nDuplicate order ID groups:", len(signature_counts))
print("Groups identical after normalization:",
      (signature_counts == 1).sum())
print("Groups still conflicting after normalization:",
      (signature_counts > 1).sum())

print("\nSource-system combinations among duplicate IDs:")
source_combinations = (
    duplicate_rows.groupby("order_id")["source_system"]
    .agg(lambda x: " + ".join(sorted(set(x))))
    .value_counts()
)
print(source_combinations.to_string())

# 4. Inspect any remaining conflicts
conflicting_ids = signature_counts[
    signature_counts > 1
].index

if len(conflicting_ids):
    print("\nRemaining conflicting order IDs (first 10):")
    print(
        duplicate_rows[
            duplicate_rows["order_id"].isin(conflicting_ids[:10])
        ][["order_id", "source_system"] + comparison_cols]
        .sort_values(["order_id", "source_system"])
        .to_string(index=False)
    )

# 5. Check if duplicate groups contain same-source repetitions
source_counts = duplicate_rows.groupby("order_id")["source_system"].agg(
    ["count", "nunique"]
)
print("\nDuplicate groups with only one source system:",
      (source_counts["nunique"] == 1).sum())
print("Duplicate groups with multiple source systems:",
      (source_counts["nunique"] > 1).sum())

print("\n========== INVESTIGATION COMPLETE ==========")
