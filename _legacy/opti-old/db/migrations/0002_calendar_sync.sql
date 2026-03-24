-- Migration 0002: CalDAV Sync Support
-- Add sync fields to calendar_slots and create sync-related tables

-- ============================================================================
-- 1. Add CalDAV sync fields to calendar_slots
-- ============================================================================

-- Add columns (will be caught by execute_script if they exist)
ALTER TABLE calendar_slots ADD COLUMN remote_id TEXT;
ALTER TABLE calendar_slots ADD COLUMN remote_etag TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE calendar_slots ADD COLUMN last_synced_at TEXT;

-- Sync status values: 'not_synced' | 'synced' | 'pending' | 'conflict' | 'error'

-- Indexes for sync queries (idempotent)
CREATE INDEX IF NOT EXISTS idx_calendar_slots_sync_status ON calendar_slots(user_id, sync_status);
CREATE INDEX IF NOT EXISTS idx_calendar_slots_remote_id ON calendar_slots(remote_id) WHERE remote_id IS NOT NULL;

-- ============================================================================
-- 2. Create calendar_sync_state table
-- ============================================================================

CREATE TABLE IF NOT EXISTS calendar_sync_state (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    calendar_url TEXT NOT NULL,
    sync_token TEXT,
    last_pull_at TEXT,
    last_push_at TEXT,
    sync_enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sync_state_user ON calendar_sync_state(user_id);
CREATE INDEX IF NOT EXISTS idx_sync_state_enabled ON calendar_sync_state(sync_enabled) WHERE sync_enabled = 1;

-- ============================================================================
-- 3. Create sync_conflicts table
-- ============================================================================

CREATE TABLE IF NOT EXISTS sync_conflicts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    slot_id TEXT NOT NULL,
    conflict_type TEXT NOT NULL,
    local_snapshot TEXT NOT NULL,
    remote_snapshot TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    resolved_at TEXT,
    resolution TEXT,
    resolution_metadata TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (slot_id) REFERENCES calendar_slots(id) ON DELETE CASCADE,
    CHECK (conflict_type IN ('concurrent_modification', 'delete_update', 'etag_mismatch')),
    CHECK (resolution IS NULL OR resolution IN ('use_local', 'use_remote', 'merge'))
);

CREATE INDEX IF NOT EXISTS idx_sync_conflicts_user ON sync_conflicts(user_id, detected_at);
CREATE INDEX IF NOT EXISTS idx_sync_conflicts_unresolved ON sync_conflicts(user_id) WHERE resolved_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_sync_conflicts_slot ON sync_conflicts(slot_id);
