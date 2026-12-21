import pandas as pd

all_orders = pd.read_csv("data/processed/orders_cleaned_all.csv")
non_test = pd.read_csv("data/processed/orders_non_test.csv")
economics = pd.read_csv("data/processed/order_economics.csv")

print("CLEANED ALL REFUNDS")
r1 = all_orders[all_orders["status"] == "REFUNDED"]
print("Rows:", len(r1))
print("Refund GMV:", round(r1["gmv"].sum(), 2))

print("\nNON-TEST REFUNDS")
r2 = non_test[non_test["status"] == "REFUNDED"]
print("Rows:", len(r2))
print("Refund GMV:", round(r2["gmv"].sum(), 2))

print("\nORDER ECONOMICS")
print("Refund adjustments:", round(economics["refund_gmv"].sum(), 2))
print("Refund-linked orders:", (economics["refund_gmv"] != 0).sum())

print("\nDIFFERENCE")
print("Non-test refund GMV minus attached adjustments:",
      round(r2["gmv"].sum() - economics["refund_gmv"].sum(), 2))
