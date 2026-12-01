CREATE TABLE IF NOT EXISTS invoices (
    invoice_id INT PRIMARY KEY,
    invoice_type INTEGER,
    invoice_sum NUMERIC(10, 2),
    user_id INT REFERENCES users(user_id),
    org_id INT REFERENCES organizations(org_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO invoices (
    invoice_id,
    invoice_type,
    invoice_sum,
    user_id,
    org_id
)
SELECT DISTINCT ON (invoice_id)
    invoice_id,
    invoice_type,
    invoice_sum,
    user_id,
    org_id
FROM checks
WHERE invoice_id IS NOT NULL
ON CONFLICT (invoice_id) DO NOTHING;