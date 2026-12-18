import pandas as pd

from utils.file_paths import BRONZE_DIR, SILVER_DIR
def clean_orders_data():
    """
    Cleans the orders data by removing duplicates and handling missing values.
    """
    orders_path = BRONZE_DIR / "orders.csv"
    orders_df = pd.read_csv(orders_path)
    ## Rename columns
    orders_df = orders_df.rename(
    columns={
        "Order ID": "order_id",
        "Order Date": "order_date",
        "Customer ID": "customer_id",
        "Product ID": "product_id",
        "Quantity": "quantity"
        }
    )

    ## Modify quantity
    orders_df['quantity'] = pd.to_numeric(orders_df['quantity'], errors='coerce')

    ## Keep only necessary columns
    transformed_orders_df = orders_df.drop_duplicates().dropna(subset=['order_id', 'order_date', 'customer_id'])

    # Group by order_id and product_id to sum the quantity
    transformed_item_df = (
        orders_df[["order_id", "product_id", "quantity"]]
        .groupby(["order_id", "product_id"], as_index=False, dropna=False)["quantity"].sum()
    )
    # transformed_item_df = orders_df[["order_id", "product_id", "quantity"]]

    parsed = pd.to_datetime(orders_df["order_date"], errors="coerce")
    transformed_orders_df["order_date"] = parsed.dt.strftime("%d/%m/%Y").astype("string")
    # Return the data
    return transformed_item_df, transformed_orders_df


def clean_customers_data() -> pd.DataFrame:
    """
    Cleans the customers data
    """
    customers_path = BRONZE_DIR / "customers.csv"
    customers_df = pd.read_csv(customers_path)
    ## Renaming columns to snake_case
    customers_df = customers_df.rename(
        columns={
            "Customer ID": "customer_id",
            "Customer Name": "customer_name",
            "Email": "email",
            "Phone Number": "phone_number",
            "Address Line 1": "address_line",
            "City": "city",
            "Country": "country",
            "Postcode": "postcode",
            "Loyalty Card": "loyalty_card"
        }
    )
    ## Removing any duplicates
    customers_df = customers_df.drop_duplicates()

    # Customer ID
    ## Removing any whitespace and converting to string
    customers_df["customer_id"] = (
        customers_df["customer_id"].astype("string")
        .str.replace(r"\s+", "", regex=True)
        )

    # Customer Name
    ## Removing leading and trailing whitespace
    customers_df["customer_name"] = customers_df["customer_name"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)

    # Email
    ## Removing leading and trailing whitespace and converting to lowercase
    customers_df["email"] = customers_df["email"].astype("string").str.strip().str.lower().str.replace(r"\s+", "", regex=True)
    # Phone Number
    ## Removing any whitespace and converting to string
    customers_df["phone_number"] = (
        customers_df["phone_number"].astype("string")
        .str.replace(r"\s+", "", regex=True)
        )
    # Address Line
    ## Removing leading and trailing whitespace
    customers_df["address_line"] = customers_df["address_line"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    # City
    customers_df["city"] = customers_df["city"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    # Country
    customers_df["country"] = customers_df["country"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    # Postcode
    ## Removing any whitespace and converting to string
    customers_df["postcode"] = (
        customers_df["postcode"].astype("string")
        .str.replace(r"\s+", "", regex=True)
        )
    ## Cleaning loyalty_card column by removing leading and trailing whitespace and converting to lowercase
    customers_df["loyalty_card"] = customers_df["loyalty_card"].astype("string").str.strip().str.lower().str.replace(r"\s+", " ", regex=True)
    ## Converting yes to True and no to False in the loyalty_card column
    customers_df["loyalty_card"] = customers_df["loyalty_card"].map({"yes": True, "no": False})

    ## Save the cleaned customers data to a new parquet file in the silver directory
    # customers_df.to_parquet(SILVER_DIR / "customers.parquet", index=False)
    return customers_df

def verify_product_id(product_id, coffee_type, roast_type, size) -> bool:
    if (
        pd.isna(product_id)
        or pd.isna(coffee_type)
        or pd.isna(roast_type)
        or pd.isna(size)
    ):
        return False

    parts = str(product_id).strip().split("-")
    if len(parts) != 3:
        return False

    coffee_str = str(coffee_type).strip()
    roast_str = str(roast_type).strip()
    if not coffee_str or not roast_str:
        return False

    if parts[0].upper() != coffee_str[0].upper():
        return False
    if parts[1].upper() != roast_str[0].upper():
        return False

    try:
        id_size = float(parts[2])
        expected_size = float(size)
    except (ValueError, TypeError):
        return False

    return id_size == expected_size

def clean_products_data() -> pd.DataFrame:
    """
    Cleans the product
    """
    products_path = BRONZE_DIR / "products.csv"
    products_df = pd.read_csv(products_path)
    ## Renaming products_df columns to match snake_case convention
    products_df = products_df.rename(
    columns={
        "Product ID": "product_id",
        "Coffee Type": "coffee_type",
        "Roast Type": "roast_type",
        "Size": "size",
        "Unit Price": "unit_price",
        "Price per 100g": "price_per_100g",
        "Profit": "profit",
    }
)
    ## Cleaning ID
    products_df["product_id"] = products_df["product_id"].astype("string").str.replace(r"\s+", "", regex=True)
    ## Cleaing coffee type
    products_df["coffee_type"] = products_df["coffee_type"].astype("string").str.replace(r"\s+", "", regex=True)
    ## Roast Type
    products_df["roast_type"] = products_df["roast_type"].astype("string").str.replace(r"\s+", "", regex=True)
    ## Size
    products_df["size"] = products_df["size"].astype("float")
    ## Unit Price
    products_df["unit_price"] = products_df["unit_price"].astype("float64")
    ## Price per 100g
    products_df["price_per_100g"] = products_df["price_per_100g"].astype("float64")
    ## Profit
    products_df["profit"] = products_df["profit"].astype("float64")

    # products_df.to_parquet(SILVER_DIR / "products.parquet", index=False)
    return products_df