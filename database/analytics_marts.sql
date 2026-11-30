
CREATE TABLE IF NOT EXISTS analytics_summary (
    id SMALLINT PRIMARY KEY CHECK (id = 1),
    total_revenue NUMERIC(14, 2) NOT NULL DEFAULT 0,
    receipt_count BIGINT NOT NULL DEFAULT 0,
    average_receipt NUMERIC(14, 2) NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO analytics_summary (id)
VALUES (1)
ON CONFLICT (id) DO NOTHING;


CREATE TABLE IF NOT EXISTS product_sales (
    product_name VARCHAR(255) PRIMARY KEY,
    total_quantity NUMERIC(14, 3) NOT NULL DEFAULT 0,
    total_sales NUMERIC(14, 2) NOT NULL DEFAULT 0
);


CREATE TABLE IF NOT EXISTS spark_processed_batches (
    batch_id BIGINT PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
