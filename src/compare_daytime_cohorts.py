"""Compare daytime use among night and non-night experiment-assigned users.

The published aggregate reports reconcile to the launch-period delivered
orders. All assigned users, including zero-order users, form the denominator.
This is a descriptive comparison, not a causal or statistical significance test.
"""
from pathlib import Path
import pandas as pd

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def calculate():
    summary = pd.read_csv(REPORTS / "night_customer_daytime_summary.csv").set_index("metric").value
    experiment = pd.read_csv(REPORTS / "experiment_group_summary.csv")
    assert set(experiment.experiment_group) == {"control", "free_delivery"}
    total_users = int(experiment.assigned_customers.sum())
    buyers = int(experiment.buyers.sum())
    total_night_orders = int(experiment.night_orders.sum())
    total_day_orders = int(experiment.total_orders.sum()) - total_night_orders
    night_users = int(summary["Night Owl customers"])
    cross_time = int(summary["Also ordered during daytime"])
    night_users_day_orders = int(summary["Daytime orders by Night Owl customers"])
    assert night_users == int(experiment.night_buyers.sum())
    assert total_night_orders == int(summary["Night orders by Night Owl customers"])
    assert 0 < cross_time <= night_users <= buyers <= total_users
    assert 0 < night_users_day_orders <= total_day_orders
    # Everyone who bought but did not order at night is a daytime buyer.
    rows = [
        ("Night users", night_users, cross_time, night_users_day_orders),
        ("Non-night users", total_users-night_users, buyers-night_users,
         total_day_orders-night_users_day_orders),
    ]
    result = pd.DataFrame(rows, columns=["cohort", "assigned_users", "daytime_buyers", "daytime_orders"])
    assert result.assigned_users.sum() == total_users
    assert result.daytime_orders.sum() == total_day_orders
    result["daytime_orders_per_user"] = result.daytime_orders / result.assigned_users
    result["daytime_buyer_pct"] = 100 * result.daytime_buyers / result.assigned_users
    result["daytime_orders_per_daytime_buyer"] = result.daytime_orders / result.daytime_buyers
    return result


if __name__ == "__main__":
    comparison = calculate()
    comparison.to_csv(REPORTS / "night_vs_non_night_daytime.csv", index=False)
    print(comparison.to_string(index=False))
