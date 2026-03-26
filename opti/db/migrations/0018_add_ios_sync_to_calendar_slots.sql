-- Migration: 0018_add_ios_sync_to_calendar_slots.sql
-- Add iOS sync fields to calendar_slots

-- Add sync metadata columns
ALTER TABLE calendar_slots ADD COLUMN external_id TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE calendar_slots ADD COLUMN last_sync_at TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_error TEXT;
ALTER TABLE calendar_slots ADD COLUMN sync_direction TEXT DEFAULT 'bidirectional';

-- Sync status constraint
-- Valid values: 'not_synced' | 'pending' | 'synced' | 'failed'
CREATE TRIGGER check_sync_status_calendar_slots
BEFORE INSERT ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

CREATE TRIGGER check_sync_status_calendar_slots_update
BEFORE UPDATE ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

-- Sync direction constraint
-- Valid values: 'bidirectional' | 'readonly' | 'writeonly'
CREATE TRIGGER check_sync_direction_calendar_slots
BEFORE INSERT ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('bidirectional', 'readonly', 'writeonly')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

CREATE TRIGGER check_sync_direction_calendar_slots_update
BEFORE UPDATE ON calendar_slots
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('bidirectional', 'readonly', 'writeonly')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

-- Indexes for sync queries
CREATE INDEX idx_calendar_slots_external_id 
ON calendar_slots(external_id) 
WHERE external_id IS NOT NULL;

CREATE INDEX idx_calendar_slots_sync_status 
ON calendar_slots(sync_status);

CREATE INDEX idx_calendar_slots_sync_pending 
ON calendar_slots(sync_status, last_sync_at) 
WHERE sync_status IN ('pending', 'failed');
