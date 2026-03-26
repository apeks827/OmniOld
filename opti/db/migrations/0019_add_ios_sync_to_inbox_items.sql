-- Migration: 0019_add_ios_sync_to_inbox_items.sql
-- Add iOS sync fields to inbox_items

-- Add sync metadata columns
ALTER TABLE inbox_items ADD COLUMN external_id TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_status TEXT DEFAULT 'not_synced';
ALTER TABLE inbox_items ADD COLUMN last_sync_at TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_error TEXT;
ALTER TABLE inbox_items ADD COLUMN sync_direction TEXT DEFAULT 'from_external';

-- Sync status constraint
-- Valid values: 'not_synced' | 'pending' | 'synced' | 'failed'
CREATE TRIGGER check_sync_status_inbox_items
BEFORE INSERT ON inbox_items
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

CREATE TRIGGER check_sync_status_inbox_items_update
BEFORE UPDATE ON inbox_items
FOR EACH ROW
WHEN NEW.sync_status NOT IN ('not_synced', 'pending', 'synced', 'failed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_status value');
END;

-- Sync direction constraint
-- Valid values: 'from_external' | 'to_external' | 'bidirectional'
CREATE TRIGGER check_sync_direction_inbox_items
BEFORE INSERT ON inbox_items
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('from_external', 'to_external', 'bidirectional')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

CREATE TRIGGER check_sync_direction_inbox_items_update
BEFORE UPDATE ON inbox_items
FOR EACH ROW
WHEN NEW.sync_direction NOT IN ('from_external', 'to_external', 'bidirectional')
BEGIN
    SELECT RAISE(ABORT, 'Invalid sync_direction value');
END;

-- Indexes for sync queries
CREATE INDEX idx_inbox_items_external_id 
ON inbox_items(external_id) 
WHERE external_id IS NOT NULL;

CREATE INDEX idx_inbox_items_sync_status 
ON inbox_items(sync_status);

CREATE INDEX idx_inbox_items_sync_pending 
ON inbox_items(sync_status, last_sync_at) 
WHERE sync_status IN ('pending', 'failed');
