-- Optional PostgreSQL schema (Appendix B.2 of the report). The demo app reads CSV
-- files, so the database is not required to run the project.
CREATE TABLE IF NOT EXISTS warehouses (
  warehouse_id VARCHAR(32) PRIMARY KEY,
  location_name VARCHAR(128) NOT NULL,
  state_code VARCHAR(8) NOT NULL,
  max_capacity_units INT NOT NULL,
  operating_cost_index NUMERIC(4,2) DEFAULT 1.00
);
CREATE TABLE IF NOT EXISTS products (
  item_id VARCHAR(64) PRIMARY KEY,
  dept_id VARCHAR(64) NOT NULL,
  cat_id VARCHAR(64) NOT NULL
);
CREATE TABLE IF NOT EXISTS daily_inventory_metrics (
  record_id BIGSERIAL PRIMARY KEY,
  warehouse_id VARCHAR(32) NOT NULL REFERENCES warehouses(warehouse_id),
  item_id VARCHAR(64) NOT NULL REFERENCES products(item_id),
  record_date DATE NOT NULL,
  units_sold INT DEFAULT 0 CHECK (units_sold >= 0),
  sell_price NUMERIC(10,2) NOT NULL,
  on_hand_stock INT NOT NULL CHECK (on_hand_stock >= 0),
  is_stockout_flag BOOLEAN DEFAULT FALSE,
  CONSTRAINT unique_daily_inventory UNIQUE (warehouse_id, item_id, record_date)
);
CREATE TABLE IF NOT EXISTS demand_forecasts (
  forecast_id BIGSERIAL PRIMARY KEY,
  warehouse_id VARCHAR(32) NOT NULL REFERENCES warehouses(warehouse_id),
  item_id VARCHAR(64) NOT NULL REFERENCES products(item_id),
  forecast_date DATE NOT NULL,
  horizon_days INT NOT NULL,
  predicted_demand NUMERIC(10,2) NOT NULL CHECK (predicted_demand >= 0),
  model_version VARCHAR(64) NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS rebalance_recommendations (
  transfer_id BIGSERIAL PRIMARY KEY,
  source_warehouse_id VARCHAR(32) NOT NULL REFERENCES warehouses(warehouse_id),
  target_warehouse_id VARCHAR(32) NOT NULL REFERENCES warehouses(warehouse_id),
  item_id VARCHAR(64) NOT NULL REFERENCES products(item_id),
  recommended_units INT NOT NULL CHECK (recommended_units > 0),
  estimated_freight_cost NUMERIC(10,2) NOT NULL,
  solver_status VARCHAR(32) NOT NULL,
  is_executed BOOLEAN DEFAULT FALSE,
  generation_date DATE NOT NULL DEFAULT CURRENT_DATE
);
CREATE INDEX IF NOT EXISTS idx_inventory_lookup ON daily_inventory_metrics (record_date, warehouse_id, item_id);
CREATE INDEX IF NOT EXISTS idx_forecast_lookup ON demand_forecasts (forecast_date, warehouse_id, item_id);
