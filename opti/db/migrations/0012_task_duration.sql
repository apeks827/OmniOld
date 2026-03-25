-- Migration: Task Duration Estimation
-- Adds estimated duration metadata used by adaptive suggestions and task materialization.

ALTER TABLE tasks ADD COLUMN estimated_duration_minutes INTEGER NULL;
ALTER TABLE task_candidates ADD COLUMN estimated_duration_minutes INTEGER NULL;
