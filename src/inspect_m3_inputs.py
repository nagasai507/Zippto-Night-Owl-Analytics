import pandas as pd

files = {
    "Orders": "data/processed/orders_non_test.csv",
    "Order Economics": "data/processed/order_economics.csv",
    "Customers": "data/raw/dataset/customers.csv",
    "Experiment": "data/raw/dataset/experiment_assignment.csv",
    "Stores": "data/raw/dataset/stores.csv"
}

for name, path in files.items():
    df = pd.read_csv(path)
    print(f"\n{'='*55}")
    print(name)
    print("Rows:", len(df))
    print("Columns:", df.columns.tolist())

    if name == "Orders":
        print("Statuses:", df["status"].value_counts().to_dict())
    elif name == "Order Economics":
        print("Sample:")
        print(df.head(2).to_string(index=False))
    elif name == "Experiment":
        print("Groups:", df["experiment_group"].value_counts().to_dict())
    elif name == "Stores":
        print("Night-enabled stores:", df["night_enabled"].value_counts().to_dict())

