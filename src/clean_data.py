import pandas as pd
from pathlib import Path

BASE = Path("data/raw/dataset")
OUT = Path("data/processed")
REPORTS = Path("reports")

OUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

print("========== ZIPPT? CLEANING PIPELINE ==========")

# 1. Load raw data
orders = pd.read_csv(BASE / "orders.csv")
customers = pd.read_csv(BASE / "customers.csv")

raw_count = len(orders)
audit = []

audit.append({
    "stage": "Raw input",
    "rows_before": raw_count,
    "rows_after": raw_count,
    "rows_removed": 0,
    "reason": "Original dataset loaded without modification"
})

# 2. Normalize city names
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

orders["city"] = (
    orders["city"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map(city_map)
)

if orders["city"].isna().any():
    raise ValueError("Unmapped or missing city values found.")

print("City normalization: successful")

# 3. Normalize timestamps to IST
app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

if not (app_mask | legacy_mask).all():
    raise ValueError("Unexpected source_system values found.")

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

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

if app_times.isna().any() or legacy_times.isna().any():
    raise ValueError("Timestamp parsing failed. Stop and investigate.")

orders.loc[app_mask, "created_at_ist"] = (
    app_times.dt.tz_localize("Asia/Kolkata").array
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_times.dt.tz_convert("Asia/Kolkata").array
)

if orders["created_at_ist"].isna().any():
    raise ValueError("Some timestamps were not converted.")

print("Timestamp normalization: successful")

# 4. Verify duplicate IDs after normalization
comparison_cols = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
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

duplicate_rows = orders[
    orders["order_id"].duplicated(keep=False)
]

conflicts = (
    duplicate_rows
    .groupby("order_id")[comparison_cols]
    .nunique(dropna=False)
)

conflicting_ids = conflicts.index[
    (conflicts > 1).any(axis=1)
]

if len(conflicting_ids):
    raise ValueError(
        f"{len(conflicting_ids)} duplicate IDs still conflict. "
        "No deduplication performed."
    )

duplicate_groups = duplicate_rows["order_id"].nunique()
before_dedup = len(orders)

# Keep the first original record after normalized fields match.
orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

after_dedup = len(orders)
removed_duplicates = before_dedup - after_dedup

audit.append({
    "stage": "Duplicate order removal",
    "rows_before": before_dedup,
    "rows_after": after_dedup,
    "rows_removed": removed_duplicates,
    "reason": (
        f"Removed repeated order IDs after confirming all "
        f"{duplicate_groups} duplicate groups matched on "
        "normalized transaction fields"
    )
})

print("Duplicate IDs resolved:", duplicate_groups)
print("Duplicate rows removed:", removed_duplicates)

# 5. Validate customer relationships
unknown_customers = ~orders["customer_id"].isin(
    customers["customer_id"]
)

test_mask = orders["is_test"].eq(True)

if (unknown_customers & ~test_mask).any():
    raise ValueError(
        "Unknown customer IDs exist among non-test orders."
    )

if not (unknown_customers == test_mask).all():
    raise ValueError(
        "Test flag and customer matching do not align as expected."
    )

# 6. Save the complete cleaned dataset
all_path = OUT / "orders_cleaned_all.csv"
orders.to_csv(all_path, index=False)

# 7. Create non-test analysis dataset
before_test_filter = len(orders)

non_test = orders.loc[~test_mask.reindex(orders.index)].copy()

after_test_filter = len(non_test)
removed_tests = before_test_filter - after_test_filter

audit.append({
    "stage": "Test order exclusion",
    "rows_before": before_test_filter,
    "rows_after": after_test_filter,
    "rows_removed": removed_tests,
    "reason": (
        "Excluded records explicitly marked is_test=True "
        "from business-performance analysis"
    )
})

non_test_path = OUT / "orders_non_test.csv"
non_test.to_csv(non_test_path, index=False)

# 8. Preserve cancellation and refund records
print("\nStatuses in non-test dataset:")
print(non_test["status"].value_counts().to_string())

# 9. Save cleaning audit
audit_df = pd.DataFrame(audit)
audit_path = REPORTS / "cleaning_audit.csv"
audit_df.to_csv(audit_path, index=False)

print("\n========== CLEANING SUMMARY ==========")
print("Raw rows:", raw_count)
print("Rows after deduplication:", after_dedup)
print("Duplicate rows removed:", removed_duplicates)
print("Test rows excluded:", removed_tests)
print("Non-test rows:", after_test_filter)

print("\nCreated files:")
print(all_path)
print(non_test_path)
print(audit_path)

print("\n========== CLEANING COMPLETE ==========")
