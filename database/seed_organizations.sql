BEGIN;

INSERT INTO organizations (org_id, org_name, legal_form)
VALUES
    (1, 'ООО Ромашка', 'ООО'),
    (2, 'ИП Иванов', 'ИП'),
    (3, 'ООО Продукты', 'ООО')
ON CONFLICT (org_id)
DO UPDATE SET
    org_name = EXCLUDED.org_name,
    legal_form = EXCLUDED.legal_form;

-- Синхронизируем последовательность автоматических ID
SELECT setval(
    pg_get_serial_sequence('organizations', 'org_id'),
    (SELECT MAX(org_id) FROM organizations)
);

COMMIT;