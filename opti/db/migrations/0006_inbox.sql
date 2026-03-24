-- Inbox items table for raw task capture
CREATE TABLE IF NOT EXISTS inbox_items (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    task_draft_json TEXT, -- Draft task data after enrichment
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Index for status filtering and sorting
CREATE INDEX IF NOT EXISTS idx_inbox_items_status ON inbox_items(status);
CREATE INDEX IF NOT EXISTS idx_inbox_items_created_at ON inbox_items(created_at);
