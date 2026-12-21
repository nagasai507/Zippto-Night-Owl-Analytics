import pandas as pd
import numpy as np
import statsmodels.formula.api as smf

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
    validate="one_to_one"
)

cohort["treatment"] = (
    cohort["experiment_group"] == "free_delivery"
).astype(int)

cohort["signup_date"] = pd.to_datetime(cohort["signup_date"])
cohort["signup_days"] = (
    cohort["signup_date"] - cohort["signup_date"].min()
).dt.days

all_metrics = period.groupby("customer_id").agg(
    total_orders=("order_id", "nunique"),
    total_contribution=("variable_contribution", "sum")
)

night_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "nunique"),
    night_contribution=("variable_contribution", "sum")
)

metrics = cohort.merge(all_metrics, on="customer_id", how="left")
metrics = metrics.merge(night_metrics, on="customer_id", how="left")

for col in [
    "total_orders", "total_contribution",
    "night_orders", "night_contribution"
]:
    metrics[col] = metrics[col].fillna(0)

metrics["any_buyer"] = (metrics["total_orders"] > 0).astype(int)
metrics["night_buyer"] = (metrics["night_orders"] > 0).astype(int)

print("\n========== SIGNUP-ADJUSTED TREATMENT EFFECTS ==========")

for outcome in [
    "total_orders",
    "night_orders",
    "total_contribution",
    "night_contribution",
    "any_buyer",
    "night_buyer"
]:
    model = smf.ols(
        f"{outcome} ~ treatment + C(city) + signup_days",
        data=metrics
    ).fit(cov_type="HC3")

    coef = model.params["treatment"]
    lower, upper = model.conf_int().loc["treatment"]

    print(f"\n{outcome}")
    print("Adjusted treatment effect:", round(coef, 4))
    print("95% CI:", (round(lower, 4), round(upper, 4)))
    print("p-value:", round(model.pvalues["treatment"], 8))

# Weekly outcomes, keeping zero-order customers in each group
period["week_start"] = (
    period["order_date"]
    - pd.to_timedelta(period["order_date"].dt.day_of_week, unit="D")
)

night["week_start"] = (
    night["order_date"]
    - pd.to_timedelta(night["order_date"].dt.day_of_week, unit="D")
)

weekly_all = period.groupby("customer_id")["order_id"].nunique()
weekly_night = night.groupby("customer_id")["order_id"].nunique()

weekly_rows = []

for week in sorted(period["week_start"].unique()):
    w_all = period[period["week_start"] == week]
    w_night = night[night["week_start"] == week]

    all_counts = w_all.groupby("customer_id")["order_id"].nunique()
    night_counts = w_night.groupby("customer_id")["order_id"].nunique()

    temp = cohort[["customer_id", "experiment_group"]].copy()
    temp["total_orders"] = temp["customer_id"].map(all_counts).fillna(0)
    temp["night_orders"] = temp["customer_id"].map(night_counts).fillna(0)

    result = temp.groupby("experiment_group").agg(
        customers=("customer_id", "nunique"),
        total_orders=("total_orders", "sum"),
        night_orders=("night_orders", "sum")
    )

    result["week_start"] = pd.Timestamp(week).strftime("%Y-%m-%d")
    result["total_orders_per_customer"] = (
        result["total_orders"] / result["customers"]
    )
    result["night_orders_per_customer"] = (
        result["night_orders"] / result["customers"]
    )

    for group, row in result.iterrows():
        weekly_rows.append({
            "week_start": row["week_start"],
            "experiment_group": group,
            "customers": int(row["customers"]),
            "total_orders": int(row["total_orders"]),
            "night_orders": int(row["night_orders"]),
            "total_orders_per_customer": row["total_orders_per_customer"],
            "night_orders_per_customer": row["night_orders_per_customer"]
        })

weekly_result = pd.DataFrame(weekly_rows)
weekly_result.to_csv(
    "reports/experiment_weekly_trend.csv",
    index=False
)

print("\n========== WEEKLY EXPERIMENT TREND ==========")
print(weekly_result.round(3).to_string(index=False))

print("\nSaved: reports/experiment_weekly_trend.csv")
print("\nAdjusted experiment analysis complete.")
