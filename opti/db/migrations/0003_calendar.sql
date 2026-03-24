-- Calendar domain schema migration

CREATE TABLE IF NOT EXISTS calendar_slots (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    location TEXT,
    all_day INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (all_day IN (0, 1))
);

-- Index for common queries
CREATE INDEX IF NOT EXISTS idx_calendar_slots_start_time ON calendar_slots(start_time);
CREATE INDEX IF NOT EXISTS idx_calendar_slots_end_time ON calendar_slots(end_time);
CREATE INDEX IF NOT EXISTS idx_calendar_slots_all_day ON calendar_slots(all_day);
