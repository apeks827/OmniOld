-- Core schema migration
-- Creates schema_migrations table and any shared infrastructure

-- Schema migrations tracking table
-- (created by migrate.py if not exists, but included here for completeness)
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Core application metadata table
CREATE TABLE IF NOT EXISTS app_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Insert initial metadata
INSERT OR IGNORE INTO app_metadata (key, value) VALUES ('schema_version', '0001_core');
INSERT OR IGNORE INTO app_metadata (key, value) VALUES ('created_at', datetime('now'));
