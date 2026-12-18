from src import extract_data, transformations
from validation import validate_data
import pandas as pd
from utils.file_paths import BRONZE_DIR, SILVER_DIR, SILVER_VALIDATED_DIR, SILVER_QUARANTINE_DIR

def validate_dataframe(table_name, *dataframes):
    validated_dataframe, quarantine_dataframe = dataframes
    validated_dataframe.to_parquet(SILVER_VALIDATED_DIR / f"{table_name}.parquet")
    if quarantine_dataframe is not None:
        quarantine_dataframe.to_parquet(SILVER_QUARANTINE_DIR / f"{table_name}.parquet")

if __name__ == "__main__":
    extract_data.extract_data()

    order_items_df, orders_df = transformations.clean_orders_data()
    # validating_orders_data(orders_df)
    validate_dataframe("orders", *validate_data.validate_orders(orders_df))
    validate_dataframe("order_items", *validate_data.validate_order_items(order_items_df))
    

    products_df = transformations.clean_products_data()
    validate_dataframe("products", *validate_data.validate_products(products_df))

    customers_df = transformations.clean_customers_data()
    validate_dataframe("customers", *validate_data.validate_customers(customers_df))



    
