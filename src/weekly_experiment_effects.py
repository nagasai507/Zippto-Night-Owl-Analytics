import pandas as pd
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

night["week_start"] = (
    night["order_date"]
    - pd.to_timedelta(night["order_date"].dt.day_of_week, unit="D")
)

weeks = sorted(night["week_start"].unique())
results = []

for week in weeks:
    weekly = night[night["week_start"] == week]

    weekly_metrics = weekly.groupby("customer_id").agg(
        night_orders=("order_id", "nunique"),
        night_contribution=("variable_contribution", "sum")
    )

    data = cohort.merge(
        weekly_metrics,
        on="customer_id",
        how="left"
    )

    data[["night_orders", "night_contribution"]] = (
        data[["night_orders", "night_contribution"]].fillna(0)
    )

    for outcome in ["night_orders", "night_contribution"]:
        model = smf.ols(
            f"{outcome} ~ treatment + C(city) + signup_days",
            data=data
        ).fit(cov_type="HC3")

        effect = model.params["treatment"]
        lower, upper = model.conf_int().loc["treatment"]

        results.append({
            "week_start": pd.Timestamp(week).strftime("%Y-%m-%d"),
            "metric": outcome,
            "adjusted_effect": effect,
            "ci_lower": lower,
            "ci_upper": upper,
            "p_value": model.pvalues["treatment"]
        })

result = pd.DataFrame(results)

result.to_csv(
    "reports/experiment_weekly_effects.csv",
    index=False
)

print("\n========== WEEKLY ADJUSTED TREATMENT EFFECTS ==========")

for _, row in result.iterrows():
    print(
        f"{row['week_start']} | {row['metric']} | "
        f"Effect: {row['adjusted_effect']:.4f} | "
        f"95% CI: ({row['ci_lower']:.4f}, "
        f"{row['ci_upper']:.4f}) | "
        f"p={row['p_value']:.6f}"
    )

print("\nSaved: reports/experiment_weekly_effects.csv")
