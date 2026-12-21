import pandas as pd
import numpy as np
from scipy.stats import chi2_contingency, mannwhitneyu

START = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-22")

assignment = pd.read_csv("data/raw/dataset/experiment_assignment.csv")
customers = pd.read_csv("data/raw/dataset/customers.csv")
econ = pd.read_csv("data/processed/order_economics.csv")

econ["order_date"] = pd.to_datetime(econ["order_date"])
econ["hour"] = pd.to_numeric(econ["hour"])

# Post-launch delivered orders
period = econ[
    econ["order_date"].between(START, END)
].copy()

night = period[period["hour"].between(0, 3)].copy()

# Join assignment and customer information
cohort = assignment.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

cohort["customer_id"] = cohort["customer_id"].astype(str)

# Randomization balance by city
print("\n========== RANDOMIZATION CHECK ==========")
print("\nGroup counts:")
print(cohort["experiment_group"].value_counts())

print("\nCity distribution by group:")
print(pd.crosstab(
    cohort["city"],
    cohort["experiment_group"]
))

city_table = pd.crosstab(
    cohort["city"],
    cohort["experiment_group"]
)

chi2, p_value, dof, expected = chi2_contingency(city_table)
print("\nCity balance chi-square p-value:", round(p_value, 6))

# Customer-level metrics, including customers with zero orders
all_metrics = period.groupby("customer_id").agg(
    total_orders=("order_id", "nunique"),
    total_gmv=("gmv", "sum"),
    total_contribution=("variable_contribution", "sum")
)

night_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "nunique"),
    night_gmv=("gmv", "sum"),
    night_contribution=("variable_contribution", "sum"),
    night_delivery_fees=("delivery_fee", "sum")
)

metrics = cohort.merge(
    all_metrics,
    on="customer_id",
    how="left"
).merge(
    night_metrics,
    on="customer_id",
    how="left"
)

numeric_cols = [
    "total_orders", "total_gmv", "total_contribution",
    "night_orders", "night_gmv", "night_contribution",
    "night_delivery_fees"
]

metrics[numeric_cols] = metrics[numeric_cols].fillna(0)

metrics["any_buyer"] = metrics["total_orders"] > 0
metrics["night_buyer"] = metrics["night_orders"] > 0

# Group-level experiment summary
summary = metrics.groupby("experiment_group").agg(
    assigned_customers=("customer_id", "nunique"),
    buyers=("any_buyer", "sum"),
    night_buyers=("night_buyer", "sum"),
    total_orders=("total_orders", "sum"),
    night_orders=("night_orders", "sum"),
    total_gmv=("total_gmv", "sum"),
    night_gmv=("night_gmv", "sum"),
    total_variable_contribution=("total_contribution", "sum"),
    night_variable_contribution=("night_contribution", "sum"),
    night_delivery_fees=("night_delivery_fees", "sum")
)

summary["purchase_rate_pct"] = (
    summary["buyers"] / summary["assigned_customers"] * 100
)

summary["night_purchase_rate_pct"] = (
    summary["night_buyers"] / summary["assigned_customers"] * 100
)

summary["orders_per_assigned_customer"] = (
    summary["total_orders"] / summary["assigned_customers"]
)

summary["night_orders_per_assigned_customer"] = (
    summary["night_orders"] / summary["assigned_customers"]
)

summary["aov"] = (
    summary["total_gmv"] / summary["total_orders"]
)

summary["night_aov"] = (
    summary["night_gmv"] / summary["night_orders"].replace(0, np.nan)
)

summary["variable_contribution_per_order"] = (
    summary["total_variable_contribution"] /
    summary["total_orders"].replace(0, np.nan)
)

summary["night_variable_contribution_per_order"] = (
    summary["night_variable_contribution"] /
    summary["night_orders"].replace(0, np.nan)
)

summary["contribution_per_assigned_customer"] = (
    summary["total_variable_contribution"] /
    summary["assigned_customers"]
)

summary["night_contribution_per_assigned_customer"] = (
    summary["night_variable_contribution"] /
    summary["assigned_customers"]
)

print("\n========== EXPERIMENT RESULTS ==========")
print(summary.round(3).to_string())

# Order count lift
control_orders = summary.loc["control", "total_orders"]
treatment_orders = summary.loc["free_delivery", "total_orders"]

print("\n========== TREATMENT EFFECTS ==========")
print("Total order difference:",
      int(treatment_orders - control_orders))

print("Order count lift (%):",
      round((treatment_orders / control_orders - 1) * 100, 2))

# Customer-level significance tests
print("\n========== STATISTICAL TESTS ==========")

for metric in [
    "total_orders",
    "night_orders",
    "total_contribution",
    "night_contribution"
]:
    control_values = metrics.loc[
        metrics["experiment_group"] == "control", metric
    ]

    treatment_values = metrics.loc[
        metrics["experiment_group"] == "free_delivery", metric
    ]

    statistic, p = mannwhitneyu(
        treatment_values,
        control_values,
        alternative="two-sided"
    )

    print(f"{metric}: p-value = {p:.6f}")

# Save detailed outputs
summary.to_csv("reports/experiment_group_summary.csv")

metrics.to_csv(
    "data/processed/experiment_customer_metrics.csv",
    index=False
)

print("\nSaved:")
print("reports/experiment_group_summary.csv")
print("data/processed/experiment_customer_metrics.csv")

