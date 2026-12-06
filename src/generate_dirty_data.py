from pathlib import Path
import numpy as np
import pandas as pd


def main() -> None:
    rng = np.random.default_rng(42)
    out_dir = Path("data")
    out_dir.mkdir(parents=True, exist_ok=True)

    customers = pd.DataFrame({
        "customer_id": [f"CUST-{i:04d}" for i in range(1, 51)],
        "full_name": [f"Customer {i}" for i in range(1, 51)],
        "email": [f"user{i}@example.com" if i % 7 != 0 else None for i in range(1, 51)],
        "country_code": rng.choice(["MX", "US", "CA", "mx", "  US ", None], size=50),
        "signup_date": pd.date_range("2025-01-10", periods=50, freq="4D").strftime("%Y-%m-%d"),
    })
    customers = pd.concat([customers, customers.iloc[[2, 10, 25]]], ignore_index=True)
    customers.loc[5, "full_name"] = "  Customer 6  "
    customers.loc[12, "signup_date"] = "15/03/2025"

    products = pd.DataFrame({
        "product_id": [f"PROD-{i:03d}" for i in range(1, 16)],
        "product_name": [f"Product {i}" for i in range(1, 16)],
        "category": rng.choice(["Electronics", "Home", "Fitness", "Books"], size=15),
        "unit_price": np.round(rng.uniform(15.0, 450.0, size=15), 2),
    })
    products.loc[3, "unit_price"] = -25.00

    n_orders = 250
    orders = pd.DataFrame({
        "order_id": [f"ORD-{i:05d}" for i in range(1, n_orders + 1)],
        "customer_id": rng.choice([f"CUST-{i:04d}" for i in range(1, 55)], size=n_orders),
        "product_id": rng.choice([f"PROD-{i:03d}" for i in range(1, 18)], size=n_orders),
        "order_timestamp": rng.choice(
            [
                "2025-06-01T14:20:00Z",
                "2025/06/15 09:10:00",
                "2025-07-10 18:45:00",
                "invalid-date",
                None,
            ],
            size=n_orders,
            p=[0.30, 0.30, 0.28, 0.06, 0.06],
        ),
        "order_status": rng.choice(
            ["COMPLETED", "completed", "PAID", "CANCELLED", "REFUNDED", "UNKNOWN"],
            size=n_orders,
        ),
        "quantity": rng.choice([1, 2, 3, 4, 0, -1], size=n_orders, p=[0.40, 0.25, 0.15, 0.10, 0.05, 0.05]),
        "gross_amount": np.round(rng.uniform(10.0, 1200.0, size=n_orders), 2),
    })
    orders = pd.concat([orders, orders.iloc[[0, 1, 2, 3, 4]]], ignore_index=True)

    customers.to_csv(out_dir / "raw_customers.csv", index=False)
    products.to_csv(out_dir / "raw_products.csv", index=False)
    orders.to_csv(out_dir / "raw_orders.csv", index=False)
    print(f"CSVs sucios generados en {out_dir.resolve()}")


if __name__ == "__main__":
    main()
