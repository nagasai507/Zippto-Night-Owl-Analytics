"""Read-only release checks for the committed Night Owl inputs and reports.

Run from any directory: python src/validate_submission.py
Alternatively, use a full-period, all-city Data Explorer CSV:
python src/validate_submission.py --orders-csv path/to/export.csv
"""
import argparse
import ast
from pathlib import Path
import re

import numpy as np
import pandas as pd
from validate_m3_results import validate as validate_m3

BASE = Path(__file__).resolve().parents[1]
REPORTS = BASE / "reports"
APP = BASE / "dashboard" / "app.py"
DEFAULT_ORDERS = BASE / "data" / "processed" / "order_economics.csv.gz"


def require(condition, message):
    if not bool(condition):
        raise AssertionError(message)


def close(actual, expected, label, tolerance=0.01):
    require(np.isclose(actual, expected, atol=tolerance, rtol=0),
            f"{label}: expected {expected}, got {actual}")


def read(name):
    return pd.read_csv(REPORTS / name)


def validate(orders_path):
    # Syntax and delivery structure are independent of Streamlit installation.
    scripts = [APP, BASE / "inspect_dataset.py", *sorted((BASE / "src").glob("*.py"))]
    for path in scripts:
        ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    sql_paths = sorted((BASE / "sql").glob("*.sql"))
    require(len(sql_paths) == 4 and all(p.stat().st_size for p in sql_paths),
            "Expected four nonempty SQL modules")
    print(f"PASS: {len(scripts)} Python files parse; four SQL modules present")

    # Exercise the exact pure routing function in the dashboard without running the UI.
    app_ast = ast.parse(APP.read_text(encoding="utf-8"))
    node = next(n for n in app_ast.body if isinstance(n, ast.FunctionDef)
                and n.name == "question_topic")
    scope = {"re": re}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(APP), "exec"), scope)
    cases = {
        "Is Night Owl profitable?": "profitability",
        "Which city performs best?": "city",
        "How many Night Owl orders were delivered?": "orders",
        "What happened when free delivery was offered?": "experiment",
        "How many Night Owl customers also order during daytime?": "daytime",
        "Do night users order more during the day too?": "daytime",
        "What is the four-week demand forecast?": "forecast",
        "What is the forecast for the next 28 days?": "forecast",
        "Did free delivery improve profit?": "experiment",
        "Which city is most profitable?": "city",
        "How many active Night Owl customers?": "customers",
        "How many days were measured?": "unknown",
        "How many orders were cancelled?": "unknown",
        "What is the weather?": "unknown",
    }
    for question, expected in cases.items():
        require(scope["question_topic"](question) == expected, f"Routing: {question}")
    print(f"PASS: {len(cases)} Ask the Data routing checks")

    pnl = read("night_pnl_summary.csv").iloc[0]
    start, end = pd.Timestamp(pnl.launch_start), pd.Timestamp(pnl.launch_end)
    orders = pd.read_csv(orders_path, compression="infer")
    orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.normalize()
    launch = orders.loc[orders.order_date.between(start, end)].copy()
    require(launch.order_id.is_unique, "Duplicate delivered order IDs in launch period")
    require(launch.status.eq("DELIVERED").all(), "Non-delivered records in launch period")
    require(launch.hour.between(0, 23).all(), "Invalid local hour")
    require(launch.city.nunique() == 4, "Missing city in launch period")
    require(launch.order_date.nunique() == pnl.nights, "Missing launch date")
    night = launch.loc[launch.hour.between(0, 3)]
    regular = launch.loc[launch.hour.between(4, 23)]
    close(len(night), pnl.delivered_night_orders, "Delivered night orders", 0)
    for order_col, report_col in [
        ("gmv", "gross_gmv"), ("refund_gmv", "refund_adjustment"),
        ("adjusted_gmv", "adjusted_gmv"), ("discount", "discounts"),
        ("delivery_fee", "delivery_fees"), ("net_revenue", "net_revenue"),
        ("rider_cost_per_order", "rider_cost"), ("packaging_cost", "packaging_cost"),
        ("variable_contribution", "variable_contribution"),
    ]:
        close(night[order_col].sum(), pnl[report_col], report_col)
    close(pnl.gross_gmv + pnl.refund_adjustment, pnl.adjusted_gmv, "Refund reconciliation")
    close(pnl.net_revenue - pnl.rider_cost - pnl.packaging_cost,
          pnl.variable_contribution, "Variable contribution identity")
    close(pnl.variable_contribution - pnl.fixed_store_cost,
          pnl.fully_loaded_contribution, "Fully loaded contribution identity")
    close(pnl.fully_loaded_contribution / len(night),
          pnl.fully_loaded_contribution_per_order, "Fully loaded contribution/order")
    print(f"PASS: {len(launch):,} delivered launch orders, {len(night):,} night orders; P&L reconciles")

    allocation = read("night_store_night_allocation.csv")
    allocation["order_date"] = pd.to_datetime(allocation["order_date"])
    require(not allocation.duplicated(["store_id", "order_date"]).any(), "Duplicate store-night")
    close(len(allocation), pnl.expected_store_nights, "Store-nights", 0)
    close(allocation.store_id.nunique(), pnl.night_enabled_stores, "Enabled stores", 0)
    close(allocation.fixed_store_cost.sum(), pnl.fixed_store_cost, "Fixed costs")
    close((allocation.delivered_orders == 0).sum(),
          pnl.store_nights_with_zero_deliveries, "Zero-order store-nights", 0)
    observed = night.groupby(["store_id", "order_date"]).size()
    expected = allocation.set_index(["store_id", "order_date"]).delivered_orders
    require(observed.index.difference(expected.index).empty, "Night orders outside allocated stores/dates")
    require(observed.reindex(expected.index, fill_value=0).eq(expected).all(), "Store-night order mismatch")
    cities = read("night_economics_by_city.csv").set_index("city")
    for city, row in cities.iterrows():
        subset = night.loc[night.city.eq(city)]
        fixed = allocation.loc[allocation.city.eq(city), "fixed_store_cost"].sum()
        close(len(subset), row.delivered_orders, f"{city} orders", 0)
        close(subset.adjusted_gmv.sum(), row.adjusted_gmv, f"{city} adjusted GMV")
        close(subset.variable_contribution.sum(), row.variable_contribution, f"{city} variable contribution")
        close(fixed, row.allocated_fixed_cost, f"{city} fixed cost")
        close(subset.variable_contribution.sum() - fixed,
              row.fully_loaded_contribution, f"{city} fully loaded contribution")
    close(cities.fully_loaded_contribution.sum(), pnl.fully_loaded_contribution, "City contribution total")
    print("PASS: four city P&Ls and store-night allocation reconcile")

    history = read("night_weekly_trend.csv")
    week = night.order_date - pd.to_timedelta(night.order_date.dt.dayofweek, unit="D")
    weekly_actual = night.groupby(week).size()
    require(list(weekly_actual.index) == list(pd.to_datetime(history.week_start)),
            "Weekly period mismatch")
    require(list(weekly_actual.values) == list(history.night_orders), "Weekly night-order mismatch")
    customer = read("night_customer_daytime_summary.csv").set_index("metric").value
    daytime = regular.loc[regular.customer_id.isin(night.customer_id)]
    n_customers, cross = night.customer_id.nunique(), daytime.customer_id.nunique()
    close(n_customers, customer["Night Owl customers"], "Night customers", 0)
    close(cross, customer["Also ordered during daytime"], "Cross-time customers", 0)
    close(cross / n_customers * 100,
          customer["Daytime ordering share among Night Owl customers"], "Daytime share")
    close(len(daytime), customer["Daytime orders by Night Owl customers"], "Daytime orders", 0)
    close(daytime.gmv.sum(), customer["Daytime GMV by Night Owl customers"], "Daytime GMV")
    print("PASS: eight weekly counts and cross-time customer behaviour reconcile")

    experiment = read("experiment_group_summary.csv").set_index("experiment_group")
    require(set(experiment.index) == {"control", "free_delivery"}, "Experiment group labels")
    close(experiment.total_orders.sum(), len(launch), "Experiment total orders", 0)
    close(experiment.night_orders.sum(), len(night), "Experiment night orders", 0)
    close(experiment.night_variable_contribution.sum(), pnl.variable_contribution, "Experiment contribution")
    close(experiment.night_buyers.sum(), n_customers, "Experiment night buyers", 0)
    cohort = read("night_vs_non_night_daytime.csv").set_index("cohort")
    assigned = int(experiment.assigned_customers.sum())
    other_daytime = regular.loc[~regular.customer_id.isin(night.customer_id)]
    for name, users, day_orders in [
        ("Night users", n_customers, daytime),
        ("Non-night users", assigned - n_customers, other_daytime),
    ]:
        row = cohort.loc[name]
        buyers = day_orders.customer_id.nunique()
        close(row.assigned_users, users, f"{name} assigned users", 0)
        close(row.daytime_buyers, buyers, f"{name} daytime buyers", 0)
        close(row.daytime_orders, len(day_orders), f"{name} daytime orders", 0)
        close(row.daytime_orders_per_user, len(day_orders) / users, f"{name} daytime orders/user", 1e-9)
        close(row.daytime_buyer_pct, 100 * buyers / users, f"{name} daytime buyer share", 1e-9)
        close(row.daytime_orders_per_daytime_buyer, len(day_orders) / buyers, f"{name} daytime orders/buyer", 1e-9)
    print("PASS: night versus non-night daytime cohort comparison")
    weekly = read("experiment_weekly_trend.csv")
    require(not weekly.duplicated(["week_start", "experiment_group"]).any(), "Duplicate experiment weeks")
    effects = read("experiment_weekly_effects.csv")
    require(not effects.duplicated(["week_start", "metric"]).any(), "Duplicate adjusted effects")
    require(len(effects) == 16 and effects.p_value.between(0, 1).all()
            and effects.ci_lower.le(effects.adjusted_effect).all()
            and effects.ci_upper.ge(effects.adjusted_effect).all(), "Adjusted effect schema/intervals")
    for group, row in experiment.iterrows():
        subset = weekly.loc[weekly.experiment_group.eq(group)]
        require(len(subset) == 8 and subset.customers.eq(row.assigned_customers).all(),
                f"{group} weekly population")
        close(subset.night_orders.sum(), row.night_orders, f"{group} weekly night orders", 0)
        close(subset.total_orders.sum(), row.total_orders, f"{group} weekly total orders", 0)
        close(row.night_orders / row.assigned_customers,
              row.night_orders_per_assigned_customer, f"{group} night frequency", 1e-9)
        close(row.night_variable_contribution / row.assigned_customers,
              row.night_contribution_per_assigned_customer, f"{group} night contribution/customer", 1e-9)
    print("PASS: experiment totals, per-assigned-customer metrics, eight weeks and CI bounds reconcile")
    print("NOTE: adjusted regression coefficients were not refit (raw assignment/covariate data required)")

    forecast = read("night_demand_forecast.csv")
    y = history.night_orders.to_numpy(dtype=float)
    future_dates = pd.date_range(pd.Timestamp(history.week_start.iloc[-1]) + pd.Timedelta(days=7),
                                 periods=4, freq="7D")
    require(list(pd.to_datetime(forecast.week_start)) == list(future_dates), "Forecast dates")
    for column, values in [("full_period_trend_orders", y), ("recent_trend_orders", y[-4:])]:
        x = np.arange(len(values))
        fitted = np.polyval(np.polyfit(x, values, 1), np.arange(len(x), len(x) + 4))
        # Independent reproduction of the documented half-up rounding convention.
        prediction = np.maximum(0, np.floor(np.round(fitted, 9) + 0.5)).astype(int)
        require(np.array_equal(prediction, forecast[column].to_numpy()), f"Forecast {column}")
    print("PASS: both four-week forecast scenarios")
    validate_m3(orders_path)

    pdf = REPORTS / "Zippto_Night_Owl_Final_Report.pdf"
    require(pdf.read_bytes().startswith(b"%PDF-"), "Final PDF header invalid")
    try:
        from pypdf import PdfReader
    except ImportError:
        print("NOTE: PDF signature checked; install pypdf for page and text checks")
    else:
        reader = PdfReader(pdf)
        require(len(reader.pages) >= 10, "Final PDF unexpectedly short")
        text = " ".join(" ".join(page.extract_text().split()) for page in reader.pages)
        for token in ["29,343", "1,345,906.95", "2,060,800", "714,893.05", "86.31", "316,981", "85.72%", "102,224", "14.85%", "SQL query", "3.439", "3.437", "33,032"]:
            require(token in text, f"Missing report figure: {token}")
        pages = [" ".join(page.extract_text().split()) for page in reader.pages]
        memo_pages = [page for page in pages if "M6" in page and "CFO Decision Memo" in page]
        require(len(memo_pages) == 1, "Expected one dedicated CFO memo page")
        require("Decision requested:" in memo_pages[0] and "Recommended actions" in memo_pages[0]
                and "Key risks and limitations" in memo_pages[0], "CFO memo must fit on one page")
        print(f"PASS: {len(reader.pages)}-page PDF parses and includes headline, official M3 figures and one-page CFO memo")

    readme = (BASE / "README.md").read_text(encoding="utf-8-sig")
    require("zippto-night-owl-analytics-by-nagasai.streamlit.app/" in readme and
            "reports/Zippto_Night_Owl_Final_Report.pdf" in readme, "README deliverables missing")
    print("PASS: README contains dashboard and PDF references")
    print("Release checks completed successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders-csv", type=Path, default=DEFAULT_ORDERS,
                        help="Committed .csv.gz or full-period all-city dashboard export")
    args = parser.parse_args()
    validate(args.orders_csv)
