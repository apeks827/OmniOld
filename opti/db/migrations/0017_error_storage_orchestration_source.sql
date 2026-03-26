-- Add orchestration as a valid error source
-- Extends error_events table to support orchestration failures

-- SQLite doesn't support ALTER TABLE ... MODIFY COLUMN with CHECK constraints
-- We need to recreate the table with the new constraint

-- Step 1: Create new table with updated constraint
CREATE TABLE IF NOT EXISTS error_events_new (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    level TEXT NOT NULL CHECK(level IN ('ERROR', 'CRITICAL', 'WARNING')),
    source TEXT NOT NULL CHECK(source IN ('backend', 'frontend', 'orchestration')),
    correlation_id TEXT,
    error_type TEXT NOT NULL,
    message TEXT NOT NULL,
    context TEXT, -- JSON string
    stack_trace TEXT,
    user_id TEXT,
    session_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Step 2: Copy existing data
INSERT INTO error_events_new 
SELECT * FROM error_events;

-- Step 3: Drop old table
DROP TABLE error_events;

-- Step 4: Rename new table
ALTER TABLE error_events_new RENAME TO error_events;

-- Step 5: Recreate indexes
CREATE INDEX IF NOT EXISTS idx_error_events_timestamp ON error_events(timestamp);
CREATE INDEX IF NOT EXISTS idx_error_events_correlation_id ON error_events(correlation_id);
CREATE INDEX IF NOT EXISTS idx_error_events_level ON error_events(level);
CREATE INDEX IF NOT EXISTS idx_error_events_source ON error_events(source);
CREATE INDEX IF NOT EXISTS idx_error_events_error_type ON error_events(error_type);
