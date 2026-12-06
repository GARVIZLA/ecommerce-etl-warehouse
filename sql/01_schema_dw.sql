CREATE SCHEMA IF NOT EXISTS dw_ecommerce;

CREATE TABLE IF NOT EXISTS dw_ecommerce.dim_customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150),
    country_code VARCHAR(10) NOT NULL DEFAULT 'MX',
    signup_date DATE NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dw_ecommerce.dim_products (
    product_id VARCHAR(32) PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(80) NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dw_ecommerce.fact_orders (
    order_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES dw_ecommerce.dim_customers(customer_id),
    product_id VARCHAR(32) NOT NULL REFERENCES dw_ecommerce.dim_products(product_id),
    order_timestamp TIMESTAMPTZ NOT NULL,
    order_status VARCHAR(32) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    gross_amount NUMERIC(12, 2) NOT NULL CHECK (gross_amount >= 0),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dw_ecommerce.etl_audit_log (
    run_id SERIAL PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ,
    raw_rows_read INTEGER NOT NULL DEFAULT 0,
    valid_rows_loaded INTEGER NOT NULL DEFAULT 0,
    rejected_rows INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL,
    notes TEXT
);
