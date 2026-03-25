-- Migration: Task Candidate Materialization Tracking
-- Adds a column to track which task was created from an accepted task candidate.

ALTER TABLE task_candidates ADD COLUMN materialized_task_id TEXT REFERENCES tasks(id);

CREATE INDEX IF NOT EXISTS idx_task_candidates_materialized_task_id ON task_candidates(materialized_task_id);
