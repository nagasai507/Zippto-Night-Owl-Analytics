import json
import pandas as pd
from pathlib import Path

BASE = Path("data/raw/dataset")
OUT = Path("data/processed")
REPORTS = Path("reports")

OUT.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

# --------------------------------------------------
# 1. LOAD INPUTS
# --------------------------------------------------
orders = pd.read_csv(OUT / "orders_non_test.csv")
stores = pd.read_csv(BASE / "stores.csv")
rider_costs = pd.read_csv(BASE / "cost_rider_by_hour.csv")

with open(BASE / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

gross_margin_rate = float(cost_sheet["gross_margin_on_goods"])
packaging_cost = float(cost_sheet["packaging_cost_per_order"])
night_store_cost = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

# --------------------------------------------------
# 2. ATTACH REFUNDS TO ORIGINAL DELIVERED ORDERS
# --------------------------------------------------
refunds = orders[orders["status"].eq("REFUNDED")].copy()

refunds["original_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

refund_map = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .rename("refund_gmv")
)

delivered = orders[orders["status"].eq("DELIVERED")].copy()

delivered = delivered.merge(
    refund_map,
    left_on="order_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0)

# Refunds are negative GMV adjustments.
delivered["adjusted_gmv"] = (
    delivered["gmv"] + delivered["refund_gmv"]
)

# --------------------------------------------------
# 3. CALCULATE ORDER-LEVEL VARIABLE ECONOMICS
# --------------------------------------------------
rider_costs["hour"] = rider_costs["hour"].astype(int)

delivered = delivered.merge(
    rider_costs[["hour", "rider_cost_per_order"]],
    on="hour",
    how="left",
    validate="many_to_one"
)

if delivered["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more delivery hours.")

delivered["net_revenue"] = (
    gross_margin_rate
    * (delivered["adjusted_gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

delivered["packaging_cost"] = packaging_cost

delivered["variable_contribution"] = (
    delivered["net_revenue"]
    - delivered["rider_cost_per_order"]
    - delivered["packaging_cost"]
)

delivered["variable_margin_per_order"] = (
    delivered["variable_contribution"]
)

# --------------------------------------------------
# 4. DEFINE HOUR BANDS
# --------------------------------------------------
def hour_band(hour):
    if 0 <= hour <= 3:
        return "Night"
    elif 4 <= hour <= 7:
        return "Early morning"
    elif 8 <= hour <= 11:
        return "Morning"
    elif 12 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 19:
        return "Evening"
    return "Late evening"

delivered["hour_band"] = delivered["hour"].apply(hour_band)

# --------------------------------------------------
# 5. CITY + HOUR-BAND ECONOMICS
# --------------------------------------------------
city_hour = (
    delivered.groupby(["city", "hour_band"], as_index=False)
    .agg(
        delivered_orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        refund_adjustment=("refund_gmv", "sum"),
        adjusted_gmv=("adjusted_gmv", "sum"),
        discounts=("discount", "sum"),
        delivery_fees=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

city_hour["variable_contribution_per_order"] = (
    city_hour["variable_contribution"]
    / city_hour["delivered_orders"]
)

city_hour["variable_contribution_margin_pct"] = (
    city_hour["variable_contribution"]
    / city_hour["net_revenue"].replace(0, pd.NA)
    * 100
)

city_hour.to_csv(
    REPORTS / "economics_by_city_hour_band.csv",
    index=False
)

# --------------------------------------------------
# 6. NIGHT STORE-NIGHT FIXED COST ALLOCATION
# --------------------------------------------------
launch_start = pd.Timestamp("2026-09-28").date()
launch_end = pd.Timestamp("2026-11-22").date()

stores["night_enabled"] = (
    stores["night_enabled"].astype(str).str.lower()
    .isin(["true", "1"])
)

enabled_stores = stores[stores["night_enabled"]].copy()

night = delivered[
    delivered["hour"].between(0, 3)
    & delivered["order_date"].between(launch_start, launch_end)
].copy()

night = night.merge(
    enabled_stores[["store_id", "city"]],
    on=["store_id", "city"],
    how="inner",
    validate="many_to_one",
    suffixes=("", "_store")
)

# Every store-night must be represented, even if it has no orders.
dates = pd.date_range(launch_start, launch_end).date

store_nights = pd.MultiIndex.from_product(
    [enabled_stores["store_id"], dates],
    names=["store_id", "order_date"]
).to_frame(index=False)

night_counts = (
    night.groupby(["store_id", "order_date"])
    .size()
    .rename("delivered_orders")
    .reset_index()
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["delivered_orders"] = (
    store_nights["delivered_orders"].fillna(0).astype(int)
)

store_nights["fixed_store_cost"] = night_store_cost

store_nights["allocated_cost_per_order"] = (
    store_nights["fixed_store_cost"]
    / store_nights["delivered_orders"].replace(0, pd.NA)
)

store_nights = store_nights.merge(
    enabled_stores[["store_id", "city"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

store_nights.to_csv(
    REPORTS / "night_store_night_allocation.csv",
    index=False
)

# Allocate each active store-night's fixed cost across its deliveries.
night = night.merge(
    store_nights[
        ["store_id", "order_date", "allocated_cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

night["allocated_cost_per_order"] = (
    night["allocated_cost_per_order"].fillna(0)
)

night["fully_loaded_contribution"] = (
    night["variable_contribution"]
    - night["allocated_cost_per_order"]
)

# --------------------------------------------------
# 7. NIGHT ECONOMICS BY CITY
# --------------------------------------------------
night_city = (
    night.groupby("city", as_index=False)
    .agg(
        delivered_orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        refund_adjustment=("refund_gmv", "sum"),
        adjusted_gmv=("adjusted_gmv", "sum"),
        discounts=("discount", "sum"),
        delivery_fees=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_contribution=("variable_contribution", "sum"),
        allocated_fixed_cost=("allocated_cost_per_order", "sum"),
        fully_loaded_contribution=("fully_loaded_contribution", "sum")
    )
)

night_city["variable_contribution_per_order"] = (
    night_city["variable_contribution"]
    / night_city["delivered_orders"]
)

night_city["fully_loaded_contribution_per_order"] = (
    night_city["fully_loaded_contribution"]
    / night_city["delivered_orders"]
)

night_city.to_csv(
    REPORTS / "night_economics_by_city.csv",
    index=False
)

# --------------------------------------------------
# 8. NIGHT P&L SUMMARY
# --------------------------------------------------
total_fixed_cost = len(store_nights) * night_store_cost
unallocated_fixed_cost = (
    store_nights.loc[
        store_nights["delivered_orders"].eq(0),
        "fixed_store_cost"
    ].sum()
)

night_variable_contribution = night["variable_contribution"].sum()

night_pnl = pd.DataFrame([{
    "launch_start": str(launch_start),
    "launch_end": str(launch_end),
    "nights": len(dates),
    "night_enabled_stores": len(enabled_stores),
    "expected_store_nights": len(store_nights),
    "store_nights_with_zero_deliveries": int(
        store_nights["delivered_orders"].eq(0).sum()
    ),
    "delivered_night_orders": len(night),
    "gross_gmv": night["gmv"].sum(),
    "refund_adjustment": night["refund_gmv"].sum(),
    "adjusted_gmv": night["adjusted_gmv"].sum(),
    "discounts": night["discount"].sum(),
    "delivery_fees": night["delivery_fee"].sum(),
    "net_revenue": night["net_revenue"].sum(),
    "rider_cost": night["rider_cost_per_order"].sum(),
    "packaging_cost": night["packaging_cost"].sum(),
    "variable_contribution": night_variable_contribution,
    "fixed_store_cost": total_fixed_cost,
    "unallocated_fixed_cost": unallocated_fixed_cost,
    "fully_loaded_contribution": (
        night_variable_contribution - total_fixed_cost
    ),
    "variable_contribution_per_order": (
        night_variable_contribution / len(night)
    ),
    "fully_loaded_contribution_per_order": (
        (night_variable_contribution - total_fixed_cost) / len(night)
    )
}])

night_pnl.to_csv(
    REPORTS / "night_pnl_summary.csv",
    index=False
)

# --------------------------------------------------
# 9. SAVE ORDER-LEVEL DATASET
# --------------------------------------------------
delivered.to_csv(
    OUT / "order_economics.csv",
    index=False
)

print("\n========== UNIT ECONOMICS PIPELINE COMPLETE ==========")
print("Delivered orders analysed:", len(delivered))
print("Refund records attached:", len(refunds))
print("Night delivered orders:", len(night))
print("Night store-nights:", len(store_nights))
print("Zero-delivery store-nights:",
      int(store_nights["delivered_orders"].eq(0).sum()))

print("\n========== NIGHT P&L ==========")
print(night_pnl.T.to_string(header=False))

print("\n========== CITY / HOUR-BAND ECONOMICS ==========")
print(
    city_hour[
        ["city", "hour_band", "delivered_orders",
         "net_revenue", "variable_contribution",
         "variable_contribution_per_order"]
    ].round(2).to_string(index=False)
)

print("\n========== NIGHT ECONOMICS BY CITY ==========")
print(night_city.round(2).to_string(index=False))

print("\nFiles created:")
print("- data/processed/order_economics.csv")
print("- reports/economics_by_city_hour_band.csv")
print("- reports/night_store_night_allocation.csv")
print("- reports/night_economics_by_city.csv")
print("- reports/night_pnl_summary.csv")
