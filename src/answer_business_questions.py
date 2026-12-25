"""Calculate the official M3 answers and preserve the exact SQL with each answer.

With raw challenge files, executes all twelve queries. With the published
dataset, executes Q1-Q9 and uses documented upstream audits for Q10-Q11,
and the published assignment-level aggregate for Q12.
"""
import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports"
RAW = BASE / "data" / "raw" / "dataset"
ORDERS = BASE / "data" / "processed" / "order_economics.csv.gz"
SQL = BASE / "sql" / "03_business_questions.sql"


def questions():
    parts = re.split(r"(?m)^-- Q(\d+)\. (.+)\n", SQL.read_text(encoding="utf-8"))
    return [(int(parts[i]), parts[i+1], parts[i+2].strip())
            for i in range(1, len(parts), 3)]


def calculate(orders_path=ORDERS):
    columns = ["order_id", "customer_id", "city", "status", "order_date", "hour",
               "gmv", "refund_gmv", "delivered_minutes", "promised_minutes",
               "net_revenue", "rider_cost_per_order", "packaging_cost"]
    orders = pd.read_csv(orders_path, usecols=columns)
    sql_queries = questions()
    results = {}
    source = {}
    with sqlite3.connect(":memory:") as db:
        orders.to_sql("order_economics", db, index=False)
        db.execute("CREATE INDEX idx_customer ON order_economics(customer_id)")
        if (RAW / "stores.csv").exists() and (RAW / "cost_sheet.json").exists():
            stores = pd.read_csv(RAW / "stores.csv")
            costs = pd.DataFrame([json.loads((RAW / "cost_sheet.json").read_text())])
        else:
            allocation = pd.read_csv(REPORTS / "night_store_night_allocation.csv")
            assert not allocation.duplicated(["store_id", "order_date"]).any()
            assert allocation.groupby("store_id").size().eq(56).all()
            assert allocation.fixed_store_cost.nunique() == 1
            stores = allocation[["store_id", "city"]].drop_duplicates().assign(night_enabled=True)
            costs = pd.DataFrame({"night_store_cost_per_store_per_night_inr": [allocation.fixed_store_cost.iloc[0]]})
        stores.to_sql("stores", db, index=False)
        costs.to_sql("cost_sheet", db, index=False)

        for n, _, query in sql_queries[:9]:
            results[n] = db.execute(query).fetchall()
            source[n] = "SQL executed on cleaned delivered orders" + (
                "; enabled-store grid and cost sheet (or committed allocation)" if n in (6, 7) else "")
        if (RAW / "orders.csv").exists():
            pd.read_csv(RAW / "orders.csv", usecols=["order_id", "created_at"]).to_sql("orders_raw", db, index=False)
            for n, _, query in sql_queries[9:11]:
                results[n] = db.execute(query).fetchall()
                source[n] = "SQL executed on original raw orders"
        else:
            audit = pd.read_csv(REPORTS / "cleaning_audit.csv").set_index("stage")
            results[10] = [(int(audit.loc["Duplicate order removal", "rows_removed"]),)]
            raw = pd.read_csv(REPORTS / "raw_timestamp_audit.csv").set_index("metric").row_count
            assert raw.utc_z_suffix_rows + raw.ist_no_suffix_rows == raw.raw_order_rows
            results[11] = [(int(raw.utc_z_suffix_rows),)]
            source[10] = "Committed cleaning audit; raw SQL not rerun"
            source[11] = "Original raw timestamp audit (21 Dec 2026); raw SQL not rerun"
        if (RAW / "experiment_assignment.csv").exists():
            assignment = pd.read_csv(RAW / "experiment_assignment.csv", usecols=["customer_id", "experiment_group"])
            assert assignment.customer_id.is_unique
            assignment.to_sql("experiment_assignment", db, index=False)
            results[12] = db.execute(sql_queries[11][2]).fetchall()
            source[12] = "SQL executed on all assigned customers, including zero orders"
        else:
            groups = pd.read_csv(REPORTS / "experiment_group_summary.csv").set_index("experiment_group")
            control = groups.loc["control", "night_orders"] / groups.loc["control", "assigned_customers"]
            results[12] = []
            for group in ("free_delivery", "control"):
                row = groups.loc[group]
                freq = row.night_orders / row.assigned_customers
                results[12].append((group, int(row.assigned_customers), int(row.night_orders),
                                    round(freq, 6), round(100*(freq/control-1), 2)))
            source[12] = "Recomputed from committed assignment-group counts; raw assignment SQL not rerun"

    r = results
    def money(x):
        return f"INR {x:,.2f}"
    def periods(n, col, fmt):
        return "; ".join(f"{row[0]}: {fmt(row[col])}" for row in r[n])
    answers = {
        1: f"{r[1][0][0]:,}",
        2: "; ".join(f"{i}. {city}: {money(gmv)}" for i, (city, gmv) in enumerate(r[2], 1)),
        3: f"{r[3][0][2]:.2f}% ({r[3][0][1]:,} / {r[3][0][0]:,})",
        4: periods(4, 1, money),
        5: "; ".join(f"{p}: {pct:.2f}% ({on:,} / {total:,})" for p, total, on, pct in r[5]),
        6: periods(6, 1, money),
        7: f"{r[7][0][0]}: {money(r[7][0][1])} per night order",
        8: f"{r[8][0][2]:.2f}% ({r[8][0][1]:,} / {r[8][0][0]:,})",
        9: periods(9, 3, lambda x: f"{x:.2f}%"),
        10: f"{r[10][0][0]:,}",
        11: f"{r[11][0][0]:,}",
        12: (f"Free delivery: {r[12][0][3]:.6f} ({r[12][0][2]:,} / {r[12][0][1]:,}); "
             f"Control: {r[12][1][3]:.6f} ({r[12][1][2]:,} / {r[12][1][1]:,}); "
             f"Lift: {r[12][0][4]:.2f}%"),
    }
    definitions = [
        "All 16 weeks; cleaned delivered records only.",
        "Gross GMV plus signed refund adjustments, ranked highest first.",
        "Delivered night orders divided by all delivered launch orders.",
        "Arithmetic mean of gross GMV, before refunds.",
        "Delivered minutes <= promised minutes; all launch orders have both timings.",
        "Net revenue less rider and packaging costs; night also bears 16 x 56 x INR 2,300, including zero-order store-nights.",
        "City night contribution after all enabled store-night costs, divided by city night orders.",
        "At least two delivered night orders among customers with at least one delivered night order since launch.",
        "Positive refunded GMV divided by gross GMV in each period.",
        "Repeated order IDs removed during deduplication, before test exclusion.",
        "Original raw rows with a UTC Z-suffix, before deduplication or test exclusion.",
        "Delivered night orders divided by all assigned customers, including non-buyers; relative lift = (free/control - 1) x 100.",
    ]
    return pd.DataFrame([{
        "question_number": n, "business_question": question,
        "calculated_answer": answers[n], "calculation_definition": definitions[n-1],
        "sql_query": query, "verification_source": source[n],
    } for n, question, query in sql_queries])


def main():
    answers = calculate()
    answers.to_csv(REPORTS / "business_questions_answers.csv", index=False)
    lines = ["OFFICIAL M3 BUSINESS QUESTIONS", "All money INR. Night 00:00-03:59 IST; day all other hours.",
             "Since launch: 28 September 2026, 00:00 IST. Observation ends 22 November 2026.", ""]
    for row in answers.itertuples(index=False):
        lines.extend([f"Q{row.question_number}. {row.business_question}", f"Answer: {row.calculated_answer}",
                      f"Definition: {row.calculation_definition}", f"Verification: {row.verification_source}",
                      "SQL:", row.sql_query, ""])
    (REPORTS / "business_questions_summary.txt").write_text("\n".join(lines), encoding="utf-8")
    # Preserve the original weekly-trend output used by the forecast.
    orders = pd.read_csv(ORDERS, usecols=["order_id", "customer_id", "status", "order_date", "hour", "gmv"])
    night = orders.loc[orders.status.eq("DELIVERED") & orders.order_date.ge("2026-09-28") & orders.hour.between(0, 3)].copy()
    dates = pd.to_datetime(night.order_date)
    night["week_start"] = (dates - pd.to_timedelta(dates.dt.weekday, unit="D")).dt.strftime("%Y-%m-%d")
    weekly = night.groupby("week_start").agg(
        night_orders=("order_id", "nunique"), active_customers=("customer_id", "nunique"),
        gross_gmv=("gmv", "sum")).reset_index()
    weekly["gross_gmv"] = weekly.gross_gmv.round(2)
    weekly.to_csv(REPORTS / "night_weekly_trend.csv", index=False)
    print(answers[["question_number", "calculated_answer"]].to_string(index=False))


if __name__ == "__main__":
    main()
