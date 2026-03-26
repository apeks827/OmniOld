-- Migration: 0020_create_sync_config.sql
-- Store sync configuration for Apple services (single-user system)

CREATE TABLE sync_config (
    id TEXT PRIMARY KEY,
    service_type TEXT NOT NULL UNIQUE,  -- One config per service type
    config_data TEXT NOT NULL,  -- JSON with encrypted credentials and settings
    enabled INTEGER NOT NULL DEFAULT 1,  -- Boolean: 0 or 1
    last_sync_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Index for enabled services
CREATE INDEX idx_sync_config_enabled 
ON sync_config(service_type, enabled) 
WHERE enabled = 1;

-- Service type constraint
-- Valid values: 'apple_calendar' | 'apple_reminders'
CREATE TRIGGER check_service_type_sync_config
BEFORE INSERT ON sync_config
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

CREATE TRIGGER check_service_type_sync_config_update
BEFORE UPDATE ON sync_config
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;
