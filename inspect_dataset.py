import os
import json
import pandas as pd

BASE = "data/raw/dataset"

print("\n========== DATASET FILES ==========")
for root, dirs, files in os.walk(BASE):
    for file in files:
        path = os.path.join(root, file)
        print(f"{file} | {os.path.getsize(path):,} bytes")

print("\n========== CSV SCHEMAS ==========")
for file in os.listdir(BASE):
    if file.endswith(".csv"):
        path = os.path.join(BASE, file)
        df = pd.read_csv(path, nrows=5)
        total = sum(1 for _ in open(path, encoding="utf-8")) - 1

        print(f"\nFILE: {file}")
        print("Rows:", total)
        print("Columns:", list(df.columns))
        print("\nSample:")
        print(df.head(3).to_string(index=False))

print("\n========== COST SHEET ==========")
with open(os.path.join(BASE, "cost_sheet.json"), "r") as f:
    print(json.dumps(json.load(f), indent=2))

print("\n========== INSPECTION COMPLETE ==========")
