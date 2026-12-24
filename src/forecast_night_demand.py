import pandas as pd
import numpy as np
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
REPORTS = BASE / "reports"

history = pd.read_csv(REPORTS / "night_weekly_trend.csv")
history["week_start"] = pd.to_datetime(history["week_start"])

y = history["night_orders"].to_numpy(dtype=float)
x = np.arange(len(y))

# Full-period linear trend
full_model = np.polyfit(x, y, 1)

# Recent four-week linear trend
recent_y = y[-4:]
recent_x = np.arange(4)
recent_model = np.polyfit(recent_x, recent_y, 1)

future_x_full = np.arange(len(y), len(y) + 4)
future_x_recent = np.arange(4, 8)

full_forecast = np.polyval(full_model, future_x_full)
recent_forecast = np.polyval(recent_model, future_x_recent)

future_dates = pd.date_range(
    history["week_start"].iloc[-1] + pd.Timedelta(days=7),
    periods=4,
    freq="7D"
)

# Round half up after removing tiny floating-point regression noise.
# This preserves the published scenario when a fitted count is exactly x.5.
def round_order_counts(values):
    return np.maximum(0, np.floor(np.round(values, 9) + 0.5)).astype(int)


forecast = pd.DataFrame({
    "week_start": future_dates,
    "full_period_trend_orders": round_order_counts(full_forecast),
    "recent_trend_orders": round_order_counts(recent_forecast)
})

forecast.to_csv(REPORTS / "night_demand_forecast.csv", index=False)

print("\nHISTORICAL SUMMARY")
print("Weeks observed:", len(y))
print("Average weekly orders:", round(y.mean(), 1))
print("Recent four-week average:", round(recent_y.mean(), 1))
print("Full-period weekly trend:", round(full_model[0], 2))
print("Recent weekly trend:", round(recent_model[0], 2))

print("\nFOUR-WEEK DEMAND FORECAST")
print(forecast.to_string(index=False))

print("\nSaved: reports/night_demand_forecast.csv")