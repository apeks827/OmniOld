-- Migration: Add placement_json column to task_candidates table
-- Stage 12 Phase 3: Accept-time placement recommendation

ALTER TABLE task_candidates ADD COLUMN placement_json TEXT NULL;
