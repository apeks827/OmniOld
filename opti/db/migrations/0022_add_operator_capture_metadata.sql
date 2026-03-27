-- Migration: 0022_add_operator_capture_metadata.sql
-- Dedicated metadata path for operator ingress idempotency and actor context

ALTER TABLE inbox_items ADD COLUMN operator_source_ref TEXT;
ALTER TABLE inbox_items ADD COLUMN operator_idempotency_key TEXT;
ALTER TABLE inbox_items ADD COLUMN operator_actor_json TEXT;

CREATE UNIQUE INDEX IF NOT EXISTS idx_inbox_items_operator_source_ref_unique
ON inbox_items(operator_source_ref)
WHERE operator_source_ref IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS idx_inbox_items_operator_idempotency_key_unique
ON inbox_items(operator_idempotency_key)
WHERE operator_idempotency_key IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_inbox_items_operator_created_at
ON inbox_items(source, created_at DESC)
WHERE source LIKE 'operator:%';
