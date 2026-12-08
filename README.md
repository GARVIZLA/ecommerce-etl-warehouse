# E-Commerce ETL Warehouse

Idempotent Python ETL pipeline connected to **Neon (PostgreSQL)** that cleans raw e-commerce CSV data and loads it into a star schema (`dw_ecommerce`) with data validation and audit logging.

## Architecture and Data Model

- **Extraction and cleaning (`src/etl_pipeline.py`):** reads `data/raw_customers.csv`, `data/raw_products.csv`, and `data/raw_orders.csv`, enforces validation rules, and separates valid records from rejected ones.
- **Star schema (`sql/01_schema_dw.sql`):**
  - `dw_ecommerce.dim_customers`: customer dimension.
  - `dw_ecommerce.dim_products`: product dimension.
  - `dw_ecommerce.fact_orders`: fact table for validated orders.
- **Audit logging (`dw_ecommerce.etl_audit_log`):** tracks every run (`raw_rows_read`, `valid_rows_loaded`, `rejected_rows`, `status`, `notes`, and timestamps).
- **Analytical queries (`sql/02_analytics_queries.sql`):** business intelligence queries for category revenue, top customers, monthly trends, and ETL rejection rates.

## Idempotency

Loads into dimension and fact tables use `ON CONFLICT ... DO UPDATE`, allowing repeated pipeline runs without duplicating records.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env # add your real Neon DATABASE_URL
python3 src/etl_pipeline.py
```
