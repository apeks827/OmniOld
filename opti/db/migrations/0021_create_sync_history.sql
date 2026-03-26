-- Migration: 0021_create_sync_history.sql
-- Track sync execution history for observability

CREATE TABLE sync_history (
    id TEXT PRIMARY KEY,
    service_type TEXT NOT NULL,
    sync_type TEXT NOT NULL,  -- 'scheduled' | 'manual'
    started_at TEXT NOT NULL,
    completed_at TEXT,
    duration_seconds INTEGER,
    status TEXT NOT NULL,  -- 'running' | 'success' | 'failed' | 'cancelled'
    result_data TEXT,  -- JSON with sync results
    details_data TEXT,  -- JSON with sync details
    error_code TEXT,
    error_message TEXT,
    correlation_id TEXT,  -- For linking to unified error storage
    created_at TEXT NOT NULL
);

-- Indexes for history queries
CREATE INDEX idx_sync_history_service 
ON sync_history(service_type, started_at DESC);

CREATE INDEX idx_sync_history_status 
ON sync_history(status, started_at DESC);

CREATE INDEX idx_sync_history_correlation 
ON sync_history(correlation_id) 
WHERE correlation_id IS NOT NULL;

CREATE INDEX idx_sync_history_service_started 
ON sync_history(service_type, started_at DESC);

-- Status constraint
CREATE TRIGGER check_status_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.status NOT IN ('running', 'success', 'failed', 'cancelled')
BEGIN
    SELECT RAISE(ABORT, 'Invalid status value');
END;

CREATE TRIGGER check_status_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.status NOT IN ('running', 'success', 'failed', 'cancelled')
BEGIN
    SELECT RAISE(ABORT, 'Invalid status value');
END;

-- Service type constraint
CREATE TRIGGER check_service_type_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

CREATE TRIGGER check_service_type_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.service_type NOT IN ('apple_calendar', 'apple_reminders')
BEGIN
    SELECT RAISE(ABORT, 'Invalid service_type value');
END;

-- Sync type constraint
CREATE TRIGGER check_sync_type_sync_history
BEFORE INSERT ON sync_history
FOR EACH ROW
WHEN NEW.sync_type NOT IN ('scheduled', 'manual')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_type value');
END;

CREATE TRIGGER check_sync_type_sync_history_update
BEFORE UPDATE ON sync_history
FOR EACH ROW
WHEN NEW.sync_type NOT IN ('scheduled', 'manual')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_type value');
END;
