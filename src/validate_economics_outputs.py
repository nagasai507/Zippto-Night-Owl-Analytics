import pandas as pd

orders = pd.read_csv("data/processed/order_economics.csv")
city_hour = pd.read_csv("reports/economics_by_city_hour_band.csv")
night_city = pd.read_csv("reports/night_economics_by_city.csv")
allocation = pd.read_csv("reports/night_store_night_allocation.csv")
pnl = pd.read_csv("reports/night_pnl_summary.csv").iloc[0]

print("========== OUTPUT RECONCILIATION ==========")

print("\n1. Delivered order count")
print("Order-level file:", len(orders))
print("City/hour report:", city_hour["delivered_orders"].sum())
print("Match:", len(orders) == city_hour["delivered_orders"].sum())

print("\n2. Refund reconciliation")
print("Refund adjustment in order-level file:",
      round(orders["refund_gmv"].sum(), 2))
print("Refund records represented:",
      (orders["refund_gmv"] != 0).sum())

print("\n3. Night delivered orders")
print("Night P&L:", int(pnl["delivered_night_orders"]))
print("Night city report:", int(night_city["delivered_orders"].sum()))

print("\n4. Fixed-cost reconciliation")
print("Expected fixed cost:", round(pnl["fixed_store_cost"], 2))
print("Store-night allocation total:",
      round(allocation["fixed_store_cost"].sum(), 2))
print("Allocated across orders:",
      round(night_city["allocated_fixed_cost"].sum(), 2))

print("\n5. P&L arithmetic")
calculated_variable = (
    pnl["net_revenue"]
    - pnl["rider_cost"]
    - pnl["packaging_cost"]
)

calculated_fully_loaded = (
    calculated_variable - pnl["fixed_store_cost"]
)

print("Calculated variable contribution:",
      round(calculated_variable, 2))
print("Reported variable contribution:",
      round(pnl["variable_contribution"], 2))
print("Calculated fully loaded contribution:",
      round(calculated_fully_loaded, 2))
print("Reported fully loaded contribution:",
      round(pnl["fully_loaded_contribution"], 2))

print("\n6. City-level reconciliation")
print("City variable contribution:",
      round(night_city["variable_contribution"].sum(), 2))
print("City fully loaded contribution:",
      round(night_city["fully_loaded_contribution"].sum(), 2))

print("\n========== VALIDATION COMPLETE ==========")
