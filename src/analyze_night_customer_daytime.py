import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "processed"
REPORTS = BASE / "reports"
REPORTS.mkdir(exist_ok=True)

print("Loading validated order data...", flush=True)
df = pd.read_csv(DATA / "order_economics.csv")

print("Filtering experiment period...", flush=True)
df = df[
    (df["status"] == "DELIVERED")
    & (df["order_date"] >= "2026-09-28")
    & (df["order_date"] <= "2026-11-22")
].copy()

df["is_night"] = df["hour"].between(0, 3)
df["is_day"] = df["hour"].between(4, 23)

for metric in ["gmv", "variable_contribution"]:
    df[f"night_{metric}"] = df[metric].where(df["is_night"], 0)
    df[f"daytime_{metric}"] = df[metric].where(df["is_day"], 0)

print("Aggregating customer behaviour...", flush=True)

customer = df.groupby("customer_id", sort=False).agg(
    total_orders=("order_id", "size"),
    night_orders=("is_night", "sum"),
    daytime_orders=("is_day", "sum"),
    total_gmv=("gmv", "sum"),
    night_gmv=("night_gmv", "sum"),
    daytime_gmv=("daytime_gmv", "sum"),
    total_contribution=("variable_contribution", "sum"),
    night_contribution=("night_variable_contribution", "sum"),
    daytime_contribution=("daytime_variable_contribution", "sum")
).reset_index()

night_customers = customer[customer["night_orders"] > 0].copy()
cross_time = night_customers[night_customers["daytime_orders"] > 0].copy()

summary = pd.DataFrame([
    ["Night Owl customers", len(night_customers)],
    ["Also ordered during daytime", len(cross_time)],
    ["Daytime ordering share among Night Owl customers",
     len(cross_time) / len(night_customers) * 100],
    ["Night Owl customers with no daytime orders",
     len(night_customers) - len(cross_time)],
    ["Daytime orders by Night Owl customers",
     cross_time["daytime_orders"].sum()],
    ["Daytime GMV by Night Owl customers",
     cross_time["daytime_gmv"].sum()],
    ["Average daytime orders per cross-time customer",
     cross_time["daytime_orders"].mean()],
    ["Night orders by Night Owl customers",
     night_customers["night_orders"].sum()],
    ["Night GMV by Night Owl customers",
     night_customers["night_gmv"].sum()],
], columns=["metric", "value"])

summary.to_csv(REPORTS / "night_customer_daytime_summary.csv", index=False)
night_customers.to_csv(
    REPORTS / "night_customer_daytime_detail.csv", index=False
)

print("\nNIGHT CUSTOMER DAYTIME BEHAVIOUR")
print(summary.to_string(index=False))
print("\nSaved summary and customer-level detail in reports/")