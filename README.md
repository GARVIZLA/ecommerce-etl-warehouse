# E-Commerce ETL Warehouse

Pipeline ETL en Python conectado a **Neon (PostgreSQL)** para limpiar datos crudos de e-commerce y cargarlos en un esquema en estrella (`dw_ecommerce`) con control de idempotencia y registro de auditoría.

## Arquitectura y modelo de datos

- **Extracción y limpieza (`src/etl_pipeline.py`):** lee `data/raw_customers.csv`, `data/raw_products.csv` y `data/raw_orders.csv`, aplica reglas de validación y separa registros válidos de rechazados.
- **Esquema en estrella (`sql/01_schema_dw.sql`):**
  - `dw_ecommerce.dim_customers`: dimensión de clientes.
  - `dw_ecommerce.dim_products`: dimensión de productos.
  - `dw_ecommerce.fact_orders`: tabla de hechos de órdenes válidas.
- **Auditoría (`dw_ecommerce.etl_audit_log`):** registra cada ejecución (`raw_rows_read`, `valid_rows_loaded`, `rejected_rows`, `status`, `notes` y marcas de tiempo).

## Idempotencia

Las cargas sobre dimensiones y hechos utilizan `ON CONFLICT ... DO UPDATE`, permitiendo reejecutar el pipeline sin duplicar registros.

## Uso rápido

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env # agrega tu DATABASE_URL real de Neon
python3 src/etl_pipeline.py

