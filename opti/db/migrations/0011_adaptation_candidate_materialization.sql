-- Migration: Adaptation Candidate Materialization Tracking
-- Adds columns to track structured action specs and applied mutations for adaptation candidates.

ALTER TABLE adaptation_candidates ADD COLUMN action_spec_json TEXT NULL;
ALTER TABLE adaptation_candidates ADD COLUMN applied_entity_type TEXT NULL;
ALTER TABLE adaptation_candidates ADD COLUMN applied_entity_id TEXT NULL;
ALTER TABLE adaptation_candidates ADD COLUMN applied_result_json TEXT NULL;
ALTER TABLE adaptation_candidates ADD COLUMN applied_at TEXT NULL;

CREATE INDEX IF NOT EXISTS idx_adaptation_candidates_applied_at ON adaptation_candidates(applied_at);
