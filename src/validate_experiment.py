import pandas as pd
import numpy as np
from scipy.stats import mannwhitneyu

rng = np.random.default_rng(2026)

assignment = pd.read_csv("data/raw/dataset/experiment_assignment.csv")
customers = pd.read_csv("data/raw/dataset/customers.csv")
econ = pd.read_csv("data/processed/order_economics.csv")

econ["order_date"] = pd.to_datetime(econ["order_date"])
econ["hour"] = pd.to_numeric(econ["hour"])

period = econ[
    econ["order_date"].between("2026-09-28", "2026-11-22")
].copy()

night = period[period["hour"].between(0, 3)].copy()

cohort = assignment.merge(
    customers[["customer_id", "city", "signup_date"]],
    on="customer_id",
    how="left",
    validate="one_to_one"
)

all_metrics = period.groupby("customer_id").agg(
    total_orders=("order_id", "nunique"),
    total_contribution=("variable_contribution", "sum"),
    total_delivery_fees=("delivery_fee", "sum")
)

night_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "nunique"),
    night_contribution=("variable_contribution", "sum"),
    night_delivery_fees=("delivery_fee", "sum")
)

metrics = cohort.merge(all_metrics, on="customer_id", how="left")
metrics = metrics.merge(night_metrics, on="customer_id", how="left")

cols = [
    "total_orders", "total_contribution", "total_delivery_fees",
    "night_orders", "night_contribution", "night_delivery_fees"
]
metrics[cols] = metrics[cols].fillna(0)

metrics["any_buyer"] = metrics["total_orders"] > 0
metrics["night_buyer"] = metrics["night_orders"] > 0

print("========== DATA INTEGRITY ==========")
print("Assignment rows:", len(assignment))
print("Unique assigned customers:", assignment["customer_id"].nunique())
print("Missing customer details:", metrics["city"].isna().sum())
print("Duplicate customer assignments:",
      assignment["customer_id"].duplicated().sum())

print("\n========== SIGNUP DATE BALANCE ==========")
metrics["signup_date"] = pd.to_datetime(metrics["signup_date"])
print(metrics.groupby("experiment_group")["signup_date"].agg(
    ["min", "max", "mean"]
))

control_signup = metrics.loc[
    metrics["experiment_group"] == "control", "signup_date"
].astype("int64")

treatment_signup = metrics.loc[
    metrics["experiment_group"] == "free_delivery", "signup_date"
].astype("int64")

print("Signup-date Mann-Whitney p-value:",
      mannwhitneyu(treatment_signup, control_signup).pvalue)

print("\n========== DELIVERY FEE VALIDATION ==========")
print(metrics.groupby("experiment_group").agg(
    customers=("customer_id", "nunique"),
    total_delivery_fees=("total_delivery_fees", "sum"),
    customers_with_delivery_fee=("total_delivery_fees",
                                 lambda x: (x > 0).sum()),
    night_delivery_fees=("night_delivery_fees", "sum"),
    customers_with_night_fee=("night_delivery_fees",
                              lambda x: (x > 0).sum())
).to_string())

# Bootstrap difference in mean per assigned customer
def bootstrap_difference(control, treatment, iterations=5000):
    control = np.asarray(control, dtype=float)
    treatment = np.asarray(treatment, dtype=float)

    differences = np.empty(iterations)

    for i in range(iterations):
        c = rng.choice(control, size=len(control), replace=True)
        t = rng.choice(treatment, size=len(treatment), replace=True)
        differences[i] = t.mean() - c.mean()

    return (
        treatment.mean() - control.mean(),
        np.percentile(differences, 2.5),
        np.percentile(differences, 97.5)
    )

print("\n========== 95% BOOTSTRAP CONFIDENCE INTERVALS ==========")

for metric in [
    "total_orders",
    "night_orders",
    "total_contribution",
    "night_contribution"
]:
    c = metrics.loc[metrics["experiment_group"] == "control", metric]
    t = metrics.loc[metrics["experiment_group"] == "free_delivery", metric]

    difference, lower, upper = bootstrap_difference(c, t)

    print(f"\n{metric}")
    print("Treatment minus control:", round(difference, 4))
    print("95% CI:", (round(lower, 4), round(upper, 4)))

    print("Mann-Whitney p-value:",
          round(mannwhitneyu(t, c).pvalue, 8))

# Purchase-rate differences with normal-approximation CI
print("\n========== PURCHASE RATE CONFIDENCE INTERVALS ==========")

for metric in ["any_buyer", "night_buyer"]:
    c = metrics.loc[metrics["experiment_group"] == "control", metric].astype(float)
    t = metrics.loc[metrics["experiment_group"] == "free_delivery", metric].astype(float)

    diff = t.mean() - c.mean()
    se = np.sqrt(
        t.mean() * (1-t.mean()) / len(t) +
        c.mean() * (1-c.mean()) / len(c)
    )

    print(metric)
    print("Difference in percentage points:", round(diff * 100, 3))
    print("95% CI percentage points:",
          (round((diff - 1.96*se)*100, 3),
           round((diff + 1.96*se)*100, 3)))

print("\nExperiment validation complete.")
