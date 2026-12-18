import re
import pandas as pd
import numpy as np
from datetime import date


def write_reason(dataframe:pd.DataFrame, mask, reasons:dict, reason: str):
    for idx in dataframe.index[mask]:
        pos = dataframe.index.get_loc(idx)
        reasons[pos].append(reason)

def review_reasoning(dataframe, reasons):
    has_error = pd.Series([len(r)>0 for r in reasons], index=dataframe.index)
    quarantine_df = dataframe.loc[has_error].copy()
    quarantine_df["failure_reason"] = ["; ".join(r) for r, err in zip(reasons, has_error) if err]
    clean_df = dataframe.loc[~has_error].copy()
    if quarantine_df.empty:
        quarantine_df = None
    return clean_df, quarantine_df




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


def validate_products (products_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    product_id_pattern = re.compile(r"^[A-Z]+-[A-Z]+-(0\.2|0\.5|1|2\.5)$")
    df = products_df.copy()
    reasons: list[list[str]] = [[] for _ in range(len(df))]
    # 0. Exact Duplicates
    df = df.drop_duplicates()
    # 1. Regex check on product_id
    id_str = df["product_id"].astype("string").str.strip()
    bad_id_mask = id_str.isna() | ~id_str.str.match(product_id_pattern, na=False)
    write_reason(df, bad_id_mask, reasons, 
                  f"Invalid product_id (expected_format) like A-L-0.2")
    # for idx in df.index[bad_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid product_id '{df.at[idx, 'product_id']}' (expected_format) like A-L-0.2"
    #     )

    # 2. Formula check: size * 10 * price_per_100g == unit_price
    expected_price = df["size"] * 10 * df["price_per_100g"]
    bad_price_mask = ~np.isclose(
        expected_price, df["unit_price"], rtol = 1e-5, atol = 1e-8, equal_nan=False
    )
    write_reason(df, bad_price_mask, reasons, 
                 f"unit_price does not match expected value"
                 f" from size and price_per 100g: size * 10 * price_per_100g"
                 )
    # for idx in df.index[bad_price_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"unit_price {df.at[idx, 'unit_price']} does not match expected"
    #         f"{expected_price.loc[idx]:.4f} from size {df.at[idx, 'size']} and "
    #         f"price_per_100g {df.at[idx, 'price_per_100g']}"
    #     )
    # 3. Conflicting duplicate (coffee_type, roast_type, size) keys
    key_cols = ["coffee_type", "roast_type", "size"]
    dup_mask = df.duplicated(subset=key_cols, keep=False)
    write_reason(df, dup_mask, reasons,             
            f"Duplicate variant combination ['coffee_type',"
            f"'roast_type','size']")
    
    # for idx in df.index[dup_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Duplicate variant combination ({df.at[idx, 'coffee_type']},)"
    #         f"{df.at[idx, 'roast_type']}, {df.at[idx, 'size']}"
    #     )
    # 4. Increasing price as the tuple (coffee_type, roast_type, size) increases on size.
    valid_order_mask = df[["coffee_type", "roast_type", "size", "unit_price"]].notna().all(axis=1)
    ordered_indices = (
        df.loc[valid_order_mask]
        .sort_values(["coffee_type", "roast_type", "size"], kind="mergesort").index
    )
    ordered_prices = df.loc[ordered_indices, "unit_price"]
    prev_prices = ordered_prices.groupby(
        [df.loc[ordered_indices, col] for col in ["coffee_type", "roast_type"]], sort=False
    ).shift(1)
    price_diff = ordered_prices - prev_prices
    is_price_drop = (price_diff < 0).reindex(df.index, fill_value=False)
    write_reason(df, is_price_drop, reasons, 
                  f"unit_price is lower than previous size")
    # for idx in drop_indices:
    #     reasons[idx].append(
    #         f"unit_price {df.at[idx, 'unit_price']} is lower than previous size's "
    #         f"unit_price {prev_prices.at[idx]} for ({df.at[idx, 'coffee_type']}, "
    #         f"{df.at[idx, 'roast_type']}) at size {df.at[idx, 'size']}"
    #     )
    # 5. product_id matches the characteristics of the other columns
    valid_id_mask = products_df.apply(
        lambda row: verify_product_id(
            row["product_id"],
            row["coffee_type"],
            row["roast_type"],
            row["size"]
        ),
        axis=1,
    )
    invalid_id_mask = ~valid_id_mask
    write_reason(df, invalid_id_mask, reasons,
                          f"ID does not match the required elements: "
                          f"[coffee_type, "
                          f"roast_type, "
                          f"size]" )
    # for idx in products_df.index[~valid_id_mask]:
    #     reasons[idx].append(
    #         f"ID does not match the required elements: "
    #         f"{df.at[idx, "coffee_type"]}, "
    #         f"{df.at[idx, "roast_type"]}, "
    #         f"{df.at[idx, "size"]}"
    #     )

    # has_error = pd.Series([len(r)>0 for r in reasons], index=df.index)
    # quarantine_df = df.loc[has_error].copy()
    # quarantine_df["failure_reason"] = ["; ".join(r) for r, err in zip(reasons, has_error) if err]
    # clean_df = df.loc[~has_error].copy()
    # if quarantine_df.empty:
    #     quarantine_df = None
    # return clean_df, quarantine_df
    return review_reasoning(df, reasons)


def validate_customers(customers_df: pd.DataFrame) -> tuple[pd.DataFrame]:
    df = customers_df.copy()
    reasons: list[list[str]] = [[] for _ in range(len(df))]
    patterns = {
         "customer_id": r"^\d{5}-\d{5}-[A-Z]{2}$",
         "email":  r"^[^\s@]+@[^\s@]+\.[a-zA-Z]{2,}$",
         "phone_number": r"^\+\d{1,3}\(\d{3}\)\d{3}-\d{4}$",
    }
    # 1. Verifying customer_id matches the given pattern
    id_str = df["customer_id"]
    bad_id_mask = id_str.isna() | ~id_str.str.match(patterns["customer_id"], na=False)
    write_reason(df, bad_id_mask, reasons,
                  f"Invalid customer_id (expected_format) like 24816-46483-WS" )
    # for idx in df.index[bad_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #             f"Invalid customer_id '{df.at[idx, 'product_id']}' (expected_format) like 24816-46483-WS"
    #         )
    # 2. Verifying email matches the given pattern
    emails_str = df["email"]
    bad_email_mask = ~emails_str.str.match(patterns["email"], na=True)
    write_reason(df, bad_email_mask, reasons,
                 f"Invalid email (expected_format) like something@sdomain.topdomain")
    # for idx in df.index[bad_email_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid email '{df.at[idx, 'product_id']} (expected_format) like something@sdomain.topdomain"
    #     )
    # 3. Verifying phone number matches the given pattern
    phone_numbers = df["phone_number"]
    bad_phone_number_mask = ~phone_numbers.str.match(patterns["phone_number"], na=True)
    write_reason(df, bad_phone_number_mask, reasons,
                 f"Invalid phone number (expected_format) like +1 (234) 567-8901" )
    # for idx in df.index[bad_phone_number_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #          f"Invalid phone number '{df.at[idx, 'phone_number']} (expected_format) like +1 (234) 567-8901"
    #                 )

    # has_error = pd.Series([len(r)>0 for r in reasons], index=df.index)
    # quarantine_df = df.loc[has_error].copy()
    # quarantine_df["failure_reason"] = ["; ".join(r) for r, err in zip(reasons, has_error) if err]
    # clean_df = df.loc[~has_error].copy()
    # if quarantine_df.empty:
    #     quarantine_df = None
    # return clean_df, quarantine_df
    return review_reasoning(df, reasons)


def validate_date(date_row, current_date_ts):
    if pd.isna(date_row):
        return False
    value = date_row.strip() if isinstance(date_row, str) else date_row
    parsed = pd.to_datetime(value, format="%d/%m/%Y", errors="coerce")
    if pd.isna(parsed):
        return False
    
    return parsed.normalize() <= current_date_ts

    


def validate_orders(orders_df: pd.DataFrame) -> tuple[pd.DataFrame]:
    df = orders_df.copy()
    reasons: list[list[str]] = [[] for _ in range(len(df))]
    patterns = {
        "order_id": r"^[A-Z]{3}-\d{5}-\d{3}$",
        "date": r"^\d{1,2}/\d{1,2}/\d{4}$",
        "customer_id": r"^\d{5}-\d{5}-[A-Z]{2}$",
    }

    # 1. Verifying order_id format
    id_str = df["order_id"]
    bad_id_mask = ~id_str.str.match(patterns["order_id"], na=False)
    write_reason(df, bad_id_mask, reasons, 
                 f"Invalid order_id (expected_format) like QLV-35421-863")
    # for idx in df.index[bad_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #          f"Invalid order_id '{df.at[idx, 'order_id']}' (expected_format) like QLV-35421-863"
    #     )
    # 2. Verifying customer_id format
    customer_id_str = df["customer_id"]
    bad_customer_id_mask = ~customer_id_str.str.match(patterns["customer_id"], na=False)
    write_reason(df, bad_customer_id_mask, reasons,
                 f"Invalid customer_id (expected_fromat) like 17570-53364-MN" )
    # for idx in df.index[bad_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid customer_id '{df.at[idx, 'order_id']}' (expected_fromat) like 17570-53364-MN"
    #     )
    # 3. Verify date format
    dates_str = df["order_date"].astype("string")
    bad_order_date_mask = ~dates_str.str.match(patterns["date"], na=True)
    write_reason(df, bad_order_date_mask, reasons, 
                  f"Invalid date format (expected_format) like DD/MM/YYYY")
    # for idx in df.index[bad_order_date_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid date format '{df.at[idx, 'order_date']}' (expected_format) like DD/MM/YYYY"
    #     )
    today_date_ts = pd.Timestamp.today().normalize()
    valid_dates_mask = df["order_date"].apply(
        lambda val, limit=today_date_ts: validate_date(val, current_date_ts=limit)
    )
    invalid_dates_mask = ~valid_dates_mask
    write_reason(df, invalid_dates_mask, reasons, 
                    f"Invalid order_date "
                    f"(invalid date or after {today_date_ts.date()})"
                            )
    # for idx in df.index[~valid_dates_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid order_date '{df.at[idx, 'order_date']}' "
    #         f"(invalid date or after {today_date_ts.date()})"
    #     )
    # has_error = pd.Series([len(r)>0 for r in reasons], index=df.index)
    # quarantine_df = df.loc[has_error].copy()
    # quarantine_df["failure_reason"] = ["; ".join(r) for r, err in zip(reasons, has_error) if err]
    # clean_df = df.loc[~has_error].copy()
    # if quarantine_df.empty:
    #     quarantine_df = None
    # return clean_df, quarantine_df
    return review_reasoning(df, reasons)

def validate_order_items(order_items_df: pd.DataFrame) -> tuple[pd.DataFrame]:
    df = order_items_df.copy()
    reasons: list[list[str]] = [[] for _ in range(len(df))]
    patterns = {
        "order_id": r"^[A-Z]{3}-\d{5}-\d{3}$",
        "product_id": r"^[A-Z]+-[A-Z]+-(0\.2|0\.5|1|2\.5)$",
    }
    # 1. Verify order_id format
    order_ids = df["order_id"]
    bad_order_id_mask = ~order_ids.astype("string").str.match(patterns["order_id"], na=False)
    write_reason(df, bad_order_id_mask, reasons, 
                  f"Invalid order_id format (expected_format) like QLV-35421-863")
    # for idx in df.index[bad_order_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Invalid order_id format '{df.at[idx, 'order_id']}' (expected_format) like QLV-35421-863"
    #     )
    # 2. Verify product_id format
    product_ids = df["product_id"]
    bad_product_id_mask = ~product_ids.astype("string").str.match(patterns["product_id"], na=False)
    write_reason(df, bad_product_id_mask, reasons, 
                 f"Invalid product_id format (expected_format) like  like A-L-0.2")
    # for idx in df.index[bad_product_id_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(f"Invalid product_id format '{df.at[idx, 'product_id']}' (expected_format) like  like A-L-0.2")
    # 3. Verify no duplicate values
    duplicate_mask_product_order = df.duplicated(
        subset = ["order_id", "product_id"],
        keep=False
    )
    write_reason(df, duplicate_mask_product_order, reasons, 
                 f"Duplicate product_id found within the same order_id")
    # for idx in df.index[duplicate_mask_product_order]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Duplicate product_id found within the same order_id"
    #     )
    # 4. Verify Quantity is integer
    quantity = pd.to_numeric(df["quantity"], errors="coerce")
    invalid_quantity_mask = (
        quantity.isna() | (quantity % 1 !=0)
    )
    write_reason(df, invalid_quantity_mask, reasons, 
                  f"Quantity must be an integer")
    # for idx in df.index[invalid_quantity_mask]:
    #     pos = df.index.get_loc(idx)
    #     reasons[pos].append(
    #         f"Quantity must be an integer"
    #     )
    # has_error = pd.Series([len(r)>0 for r in reasons], index=df.index)
    # quarantine_df = df.loc[has_error].copy()
    # quarantine_df["failure_reason"] = ["; ".join(r) for r, err in zip(reasons, has_error) if err]
    # clean_df = df.loc[~has_error].copy()
    # if quarantine_df.empty:
    #     quarantine_df = None
    # return clean_df, quarantine_df
    return review_reasoning(df, reasons)
    