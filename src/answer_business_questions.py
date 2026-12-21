import pandas as pd
import json
from pathlib import Path

BASE = Path(".")
REPORTS = BASE / "reports"
REPORTS.mkdir(exist_ok=True)

START = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-22")

orders = pd.read_csv("data/processed/orders_non_test.csv")
econ = pd.read_csv("data/processed/order_economics.csv")
customers = pd.read_csv("data/raw/dataset/customers.csv")
experiment = pd.read_csv("data/raw/dataset/experiment_assignment.csv")
stores = pd.read_csv("data/raw/dataset/stores.csv")
pnl = pd.read_csv("reports/night_pnl_summary.csv").iloc[0]

# Convert dates consistently
econ["order_date"] = pd.to_datetime(econ["order_date"])
econ["hour"] = pd.to_numeric(econ["hour"])

# Actual Night Owl launch period
period = econ[
    (econ["order_date"] >= START) &
    (econ["order_date"] <= END)
].copy()

night = period[period["hour"].between(0, 3)].copy()
regular = period[~period["hour"].between(0, 3)].copy()

# Overall delivered-order population for repeat rate
all_delivered = econ.copy()

answers = []

def add_answer(number, question, answer, definition):
    answers.append({
        "question_number": number,
        "business_question": question,
        "calculated_answer": answer,
        "calculation_definition": definition
    })

# 1. Night Owl GMV
gross_gmv = night["gmv"].sum()
adjusted_gmv = night["adjusted_gmv"].sum()

add_answer(
    1,
    "What is the total GMV from Night Owl?",
    f"Gross GMV: INR {gross_gmv:,.2f}; "
    f"Refund-adjusted GMV: INR {adjusted_gmv:,.2f}",
    "Delivered Night Owl orders, 00:00-03:59 IST, "
    "28 Sep-22 Nov 2026. Refunds linked to original orders."
)

# 2. Percentage of delivered orders that are Night Owl
night_share = len(night) / len(period) * 100 if len(period) else 0

add_answer(
    2,
    "What percentage of orders are Night Owl?",
    f"{night_share:.2f}%",
    "Night Owl delivered orders divided by all delivered orders "
    "during the post-launch period."
)

# 3. AOV Night Owl vs regular
night_aov = night["gmv"].mean()
regular_aov = regular["gmv"].mean()

add_answer(
    3,
    "What is AOV for Night Owl vs regular?",
    f"Night: INR {night_aov:,.2f}; Regular: INR {regular_aov:,.2f}",
    "Average gross GMV per delivered order in the same post-launch period."
)

# 4. Night Owl customer purchase rate among assigned customers
night_customers = set(night["customer_id"].dropna().astype(str))
assigned_customers = set(experiment["customer_id"].dropna().astype(str))
night_assigned = night_customers.intersection(assigned_customers)

purchase_rate = (
    len(night_assigned) / len(assigned_customers) * 100
    if assigned_customers else 0
)

add_answer(
    4,
    "What is conversion rate for Night Owl customers?",
    f"{purchase_rate:.2f}% ({len(night_assigned):,} of "
    f"{len(assigned_customers):,} assigned customers)",
    "Night-order purchaser rate among experiment-assigned customers. "
    "This is a purchase-rate proxy, not true session conversion."
)

# 5. Active Night Owl customers
add_answer(
    5,
    "How many active customers for Night Owl?",
    f"{night['customer_id'].nunique():,}",
    "Distinct customers with at least one delivered Night Owl order "
    "during the post-launch period."
)

# 6. Repeat rate across all delivered orders in the dataset
customer_orders = all_delivered.groupby("customer_id")["order_id"].nunique()
ordering_customers = len(customer_orders)
repeat_customers = int((customer_orders >= 2).sum())
repeat_rate = (
    repeat_customers / ordering_customers * 100
    if ordering_customers else 0
)

add_answer(
    6,
    "What is customer repeat rate?",
    f"{repeat_rate:.2f}% ({repeat_customers:,} of "
    f"{ordering_customers:,} ordering customers)",
    "Customers with at least two delivered orders divided by "
    "customers with at least one delivered order, full dataset."
)

# 7. Night on-time delivery
on_time = night[
    night["delivered_minutes"].notna() &
    night["promised_minutes"].notna()
]
on_time_count = (
    on_time["delivered_minutes"] <= on_time["promised_minutes"]
).sum()
on_time_rate = (
    on_time_count / len(on_time) * 100 if len(on_time) else 0
)

add_answer(
    7,
    "What is on-time delivery rate for Night Owl?",
    f"{on_time_rate:.2f}% ({on_time_count:,} of {len(on_time):,})",
    "Night delivered orders completed within promised minutes."
)

# 8. Night Owl fully loaded contribution
add_answer(
    8,
    "What is margin contribution of Night Owl?",
    f"INR {pnl['fully_loaded_contribution']:,.2f}; "
    f"INR {pnl['fully_loaded_contribution_per_order']:,.2f} per order",
    "Validated night P&L after rider, packaging and allocated "
    "night-enabled store fixed costs."
)

# 9. Highest-volume city
city_volume = night.groupby("city")["order_id"].nunique().sort_values(
    ascending=False
)
top_city = city_volume.index[0] if len(city_volume) else "N/A"

add_answer(
    9,
    "Which city has highest Night Owl volume?",
    f"{top_city} ({int(city_volume.iloc[0]):,} orders)" if len(city_volume) else "N/A",
    "Delivered Night Owl orders by city during the post-launch period."
)

# 10. Night-enabled stores
night_store_count = int(stores["night_enabled"].astype(str).str.lower().isin(
    ["true", "1", "yes"]
).sum())

add_answer(
    10,
    "How many night-enabled stores?",
    str(night_store_count),
    "Count of stores with night_enabled set to true."
)

# 11. Average rider cost
avg_rider_cost = night["rider_cost_per_order"].mean()

add_answer(
    11,
    "What is average rider cost for Night Owl?",
    f"INR {avg_rider_cost:,.2f}",
    "Mean rider cost per delivered Night Owl order."
)

# 12. Weekly Night Owl growth trend
night["order_date"] = pd.to_datetime(night["order_date"])
night["week_start"] = (
    night["order_date"]
    - pd.to_timedelta(night["order_date"].dt.weekday, unit="D")
)

weekly = (
    night.groupby("week_start")
    .agg(
        night_orders=("order_id", "nunique"),
        active_customers=("customer_id", "nunique"),
        gross_gmv=("gmv", "sum")
    )
    .reset_index()
    .sort_values("week_start")
)

weekly["week_start"] = weekly["week_start"].dt.strftime("%Y-%m-%d")
weekly.to_csv(REPORTS / "night_weekly_trend.csv", index=False)

weekly_summary = (
    f"{len(weekly)} calendar weeks measured; "
    f"weekly order counts range from "
    f"{weekly['night_orders'].min():,} to "
    f"{weekly['night_orders'].max():,}."
    if len(weekly) else "No weekly data available."
)

add_answer(
    12,
    "What is weekly growth trend?",
    weekly_summary,
    "Weekly delivered Night Owl order counts, Monday-start calendar weeks. "
    "Partial launch and final weeks should be interpreted carefully."
)

# Save all answers
result = pd.DataFrame(answers)
result.to_csv(REPORTS / "business_questions_answers.csv", index=False)

with open(REPORTS / "business_questions_summary.txt", "w", encoding="utf-8") as f:
    f.write("ZIP PTO NIGHT OWL - 12 BUSINESS QUESTIONS\n")
    f.write("=" * 60 + "\n\n")
    for row in answers:
        f.write(f"{row['question_number']}. {row['business_question']}\n")
        f.write(f"Answer: {row['calculated_answer']}\n")
        f.write(f"Definition: {row['calculation_definition']}\n\n")

print("\n========== M3 BUSINESS QUESTIONS ==========")
for row in answers:
    print(f"\nQ{row['question_number']}. {row['business_question']}")
    print("Answer:", row["calculated_answer"])

print("\nFiles created:")
print("reports/business_questions_answers.csv")
print("reports/business_questions_summary.txt")
print("reports/night_weekly_trend.csv")
print("\nM3 initial calculations complete.")
