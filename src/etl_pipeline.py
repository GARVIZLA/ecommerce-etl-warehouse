import os
from pathlib import Path
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

STATUS_MAP = {
    "completed": "COMPLETED",
    "paid": "PAID",
    "cancelled": "CANCELLED",
    "refunded": "REFUNDED",
}


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["customer_id"] = df["customer_id"].astype(str).str.strip().str.upper()
    df["full_name"] = df["full_name"].fillna("").astype(str).str.strip()
    df["email"] = df["email"].where(df["email"].notna(), None)
    df["email"] = df["email"].apply(lambda x: x.strip().lower() if isinstance(x, str) and x.strip() else None)

    df["country_code"] = df["country_code"].apply(
        lambda x: x.strip().upper() if isinstance(x, str) and x.strip() else "MX"
    )
    df["signup_date"] = pd.to_datetime(df["signup_date"], format="mixed", errors="coerce").dt.date

    df = df.dropna(subset=["customer_id", "full_name", "signup_date"])
    df = df[df["full_name"] != ""]
    df = df.drop_duplicates(subset=["customer_id"], keep="last")
    return df[["customer_id", "full_name", "email", "country_code", "signup_date"]]


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["product_id"] = df["product_id"].astype(str).str.strip().str.upper()
    df["product_name"] = df["product_name"].fillna("").astype(str).str.strip()
    df["category"] = df["category"].fillna("General").astype(str).str.strip().str.title()
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    df = df.dropna(subset=["product_id", "product_name", "unit_price"])
    df = df[(df["product_name"] != "") & (df["unit_price"] >= 0)]
    df["unit_price"] = df["unit_price"].round(2)
    df = df.drop_duplicates(subset=["product_id"], keep="last")
    return df[["product_id", "product_name", "category", "unit_price"]]


def clean_orders(
    df: pd.DataFrame,
    valid_customer_ids: set[str],
    valid_product_ids: set[str],
) -> tuple[pd.DataFrame, int]:
    raw_count = len(df)
    d = df.copy()

    d["order_id"] = d["order_id"].astype(str).str.strip().str.upper()
    d["customer_id"] = d["customer_id"].astype(str).str.strip().str.upper()
    d["product_id"] = d["product_id"].astype(str).str.strip().str.upper()
    d["order_timestamp"] = pd.to_datetime(d["order_timestamp"], format="mixed", utc=True, errors="coerce")

    d["order_status"] = (
        d["order_status"]
        .fillna("UNKNOWN")
        .astype(str)
        .str.strip()
        .str.lower()
        .map(STATUS_MAP)
        .fillna("UNKNOWN")
    )

    d["quantity"] = pd.to_numeric(d["quantity"], errors="coerce")
    d["gross_amount"] = pd.to_numeric(d["gross_amount"], errors="coerce")

    valid_mask = (
        d["order_id"].notna()
        & (d["order_id"] != "")
        & d["order_timestamp"].notna()
        & d["quantity"].notna()
        & (d["quantity"] > 0)
        & d["gross_amount"].notna()
        & (d["gross_amount"] >= 0)
        & d["customer_id"].isin(valid_customer_ids)
        & d["product_id"].isin(valid_product_ids)
    )

    clean = d[valid_mask].copy()
    clean["quantity"] = clean["quantity"].astype(int)
    clean["gross_amount"] = clean["gross_amount"].round(2)
    clean = clean.drop_duplicates(subset=["order_id"], keep="last")

    rejected_count = raw_count - len(clean)
    return clean[
        ["order_id", "customer_id", "product_id", "order_timestamp", "order_status", "quantity", "gross_amount"]
    ], rejected_count


def run_etl() -> None:
    load_dotenv()
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        raise RuntimeError("Falta DATABASE_URL en .env")

    data_dir = Path("data")
    raw_customers = pd.read_csv(data_dir / "raw_customers.csv")
    raw_products = pd.read_csv(data_dir / "raw_products.csv")
    raw_orders = pd.read_csv(data_dir / "raw_orders.csv")

    customers_clean = clean_customers(raw_customers)
    products_clean = clean_products(raw_products)

    valid_cust_ids = set(customers_clean["customer_id"])
    valid_prod_ids = set(products_clean["product_id"])
    orders_clean, rejected_orders = clean_orders(raw_orders, valid_cust_ids, valid_prod_ids)

    conn = psycopg2.connect(db_url)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dw_ecommerce.etl_audit_log (raw_rows_read, status, notes)
                    VALUES (%s, 'RUNNING', 'Iniciando carga ETL de clientes, productos y órdenes')
                    RETURNING run_id;
                    """,
                    (len(raw_orders),),
                )
                run_id = cur.fetchone()[0]

                execute_values(
                    cur,
                    """
                    INSERT INTO dw_ecommerce.dim_customers
                        (customer_id, full_name, email, country_code, signup_date, updated_at)
                    VALUES %s
                    ON CONFLICT (customer_id) DO UPDATE SET
                        full_name = EXCLUDED.full_name,
                        email = EXCLUDED.email,
                        country_code = EXCLUDED.country_code,
                        signup_date = EXCLUDED.signup_date,
                        updated_at = NOW();
                    """,
                    [
                        (r.customer_id, r.full_name, r.email, r.country_code, r.signup_date, None)
                        for r in customers_clean.itertuples(index=False)
                    ],
                    template="(%s, %s, %s, %s, %s, COALESCE(%s, NOW()))",
                )

                execute_values(
                    cur,
                    """
                    INSERT INTO dw_ecommerce.dim_products
                        (product_id, product_name, category, unit_price, updated_at)
                    VALUES %s
                    ON CONFLICT (product_id) DO UPDATE SET
                        product_name = EXCLUDED.product_name,
                        category = EXCLUDED.category,
                        unit_price = EXCLUDED.unit_price,
                        updated_at = NOW();
                    """,
                    [
                        (r.product_id, r.product_name, r.category, float(r.unit_price), None)
                        for r in products_clean.itertuples(index=False)
                    ],
                    template="(%s, %s, %s, %s, COALESCE(%s, NOW()))",
                )

                execute_values(
                    cur,
                    """
                    INSERT INTO dw_ecommerce.fact_orders
                        (order_id, customer_id, product_id, order_timestamp, order_status, quantity, gross_amount, loaded_at)
                    VALUES %s
                    ON CONFLICT (order_id) DO UPDATE SET
                        customer_id = EXCLUDED.customer_id,
                        product_id = EXCLUDED.product_id,
                        order_timestamp = EXCLUDED.order_timestamp,
                        order_status = EXCLUDED.order_status,
                        quantity = EXCLUDED.quantity,
                        gross_amount = EXCLUDED.gross_amount,
                        loaded_at = NOW();
                    """,
                    [
                        (
                            r.order_id,
                            r.customer_id,
                            r.product_id,
                            r.order_timestamp.to_pydatetime(),
                            r.order_status,
                            int(r.quantity),
                            float(r.gross_amount),
                            None,
                        )
                        for r in orders_clean.itertuples(index=False)
                    ],
                    template="(%s, %s, %s, %s, %s, %s, %s, COALESCE(%s, NOW()))",
                )

                cur.execute(
                    """
                    UPDATE dw_ecommerce.etl_audit_log
                    SET finished_at = NOW(),
                        valid_rows_loaded = %s,
                        rejected_rows = %s,
                        status = 'SUCCESS',
                        notes = %s
                    WHERE run_id = %s;
                    """,
                    (
                        len(orders_clean),
                        rejected_orders,
                        f"Clientes cargados: {len(customers_clean)} | Productos cargados: {len(products_clean)}",
                        run_id,
                    ),
                )

        print(
            f"ETL completado | Órdenes crudas: {len(raw_orders)} | "
            f"Cargadas: {len(orders_clean)} | Rechazadas: {rejected_orders}"
        )
    except Exception as exc:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE dw_ecommerce.etl_audit_log
                    SET finished_at = NOW(), status = 'FAILED', notes = %s
                    WHERE status = 'RUNNING';
                    """,
                    (str(exc),),
                )
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    run_etl()
