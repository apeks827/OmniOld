-- Users table (multi-user foundation)
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL,
    timezone TEXT NOT NULL DEFAULT 'Europe/Moscow',
    language_preference TEXT NOT NULL DEFAULT 'ru',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
);

-- Tasks table
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'captured',
    priority INTEGER NOT NULL DEFAULT 3,
    estimated_duration INTEGER,
    actual_duration INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    due_date TEXT,
    source TEXT NOT NULL,
    source_ref TEXT,
    ownership_class TEXT NOT NULL DEFAULT 'user_direct',
    parent_task_id TEXT,
    project_id TEXT,
    tags TEXT,  -- JSON array
    metadata TEXT,  -- JSON object
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (parent_task_id) REFERENCES tasks(id),
    CHECK (status IN ('captured', 'planned', 'in_progress', 'completed', 'cancelled', 'delegated')),
    CHECK (priority BETWEEN 1 AND 5),
    CHECK (ownership_class IN ('system_owned', 'user_direct'))
);

-- Calendar slots table
CREATE TABLE IF NOT EXISTS calendar_slots (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    slot_type TEXT NOT NULL DEFAULT 'event',
    priority INTEGER NOT NULL DEFAULT 3,
    status TEXT NOT NULL DEFAULT 'scheduled',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    CHECK (start_time < end_time),
    CHECK (slot_type IN ('meeting', 'task_execution', 'break', 'focus_block', 'event')),
    CHECK (priority BETWEEN 1 AND 5),
    CHECK (status IN ('scheduled', 'in_progress', 'completed', 'cancelled', 'rescheduled'))
);

-- Suggestions table
CREATE TABLE IF NOT EXISTS suggestions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    trigger_context TEXT NOT NULL,  -- JSON
    suggested_task TEXT,  -- JSON
    suggested_slot TEXT,  -- JSON
    reasoning TEXT NOT NULL,
    confidence REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    responded_at TEXT,
    response_action TEXT,
    metadata TEXT,  -- JSON
    FOREIGN KEY (user_id) REFERENCES users(id),
    CHECK (status IN ('pending', 'accepted', 'rejected', 'expired')),
    CHECK (confidence >= 0.0 AND confidence <= 1.0)
);

-- Action decisions (audit trail)
CREATE TABLE IF NOT EXISTS action_decisions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    action_kind TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    input_context TEXT,  -- JSON
    output_result TEXT,  -- JSON
    agent_version TEXT,
    execution_time_ms INTEGER,
    success INTEGER NOT NULL,
    error_message TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_tasks_user_status ON tasks(user_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_calendar_slots_user_time ON calendar_slots(user_id, start_time, end_time);
CREATE INDEX IF NOT EXISTS idx_suggestions_user_status ON suggestions(user_id, status);
CREATE INDEX IF NOT EXISTS idx_action_decisions_user_created ON action_decisions(user_id, created_at);

-- Insert default placeholder user for development (only if not exists)
INSERT OR IGNORE INTO users (id, username, display_name, timezone, language_preference, created_at, updated_at, is_active)
VALUES ('placeholder_user_id', 'placeholder', 'Placeholder User', 'Europe/Moscow', 'ru', datetime('now'), datetime('now'), 1);