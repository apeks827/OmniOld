-- Error events storage migration
-- Creates error_events table for unified error tracking

CREATE TABLE IF NOT EXISTS error_events (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    level TEXT NOT NULL CHECK(level IN ('ERROR', 'CRITICAL', 'WARNING')),
    source TEXT NOT NULL CHECK(source IN ('backend', 'frontend')),
    correlation_id TEXT,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    context TEXT, -- JSON string
    stack_trace TEXT,
    user_id TEXT,
    session_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Index for efficient querying by timestamp and correlation_id
CREATE INDEX IF NOT EXISTS idx_error_events_timestamp ON error_events(timestamp);
CREATE INDEX IF NOT EXISTS idx_error_events_correlation_id ON error_events(correlation_id);
CREATE INDEX IF NOT EXISTS idx_error_events_level ON error_events(level);
CREATE INDEX IF NOT EXISTS idx_error_events_source ON error_events(source);
CREATE INDEX IF NOT EXISTS idx_error_events_error_type ON error_events(error_type);