import pandas as pd

from utils.file_paths import BRONZE_DIR

def extract_data():
    """
    Extracts data from the raw data in excel format and upload the tables in .csv format.
    """
    raw_data_path = BRONZE_DIR / "raw_data.xlsx"
    orders_df = pd.read_excel(raw_data_path, sheet_name="orders", engine="openpyxl")
    orders_df.to_csv(BRONZE_DIR / "orders.csv", index=False)
    customers_df = pd.read_excel(raw_data_path, sheet_name="customers", engine="openpyxl")
    customers_df.to_csv(BRONZE_DIR / "customers.csv", index=False)
    products_df = pd.read_excel(raw_data_path, sheet_name="products", engine="openpyxl")
    products_df.to_csv(BRONZE_DIR / "products.csv", index=False)

if __name__ == "__main__":
    extract_data()