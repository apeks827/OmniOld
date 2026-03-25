-- Add inbox_item_id to tasks for lineage/audit trail
ALTER TABLE tasks ADD COLUMN inbox_item_id TEXT REFERENCES inbox_items(id);
CREATE INDEX IF NOT EXISTS idx_tasks_inbox_item_id ON tasks(inbox_item_id);
