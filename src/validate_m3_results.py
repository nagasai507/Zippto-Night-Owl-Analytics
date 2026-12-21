import pandas as pd

weekly = pd.read_csv("reports/night_weekly_trend.csv")
experiment = pd.read_csv("data/raw/dataset/experiment_assignment.csv")
econ = pd.read_csv("data/processed/order_economics.csv")

print("========== WEEKLY NIGHT ORDERS ==========")
print(weekly.to_string(index=False))

print("\n========== EXPERIMENT ASSIGNMENT ==========")
print("Group counts:")
print(experiment["experiment_group"].value_counts())

print("\nAssignment date samples:")
print(experiment["assigned_at"].head(10).to_string(index=False))

assigned = pd.to_datetime(experiment["assigned_at"], format="mixed", utc=True)
print("\nAssignment date range:")
print("Earliest:", assigned.min())
print("Latest:", assigned.max())

print("\n========== ORDER DATE RANGE ==========")
print("Earliest:", econ["created_at_ist"].min())
print("Latest:", econ["created_at_ist"].max())

print("\n========== NIGHT CUSTOMER CHECK ==========")
night = econ[
    (pd.to_numeric(econ["hour"]) >= 0) &
    (pd.to_numeric(econ["hour"]) <= 3) &
    (pd.to_datetime(econ["order_date"]) >= "2026-09-28") &
    (pd.to_datetime(econ["order_date"]) <= "2026-11-22")
]
print("Night orders:", len(night))
print("Unique night customers:", night["customer_id"].nunique())
print("Night orders by city:")
print(night.groupby("city")["order_id"].nunique().sort_values(ascending=False))

