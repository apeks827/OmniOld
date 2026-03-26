-- Migration: Stage 7 - Orchestration Integration for Adaptive Suggestions
-- Add orchestration visibility fields to daily_reviews table

ALTER TABLE daily_reviews ADD COLUMN last_suggestions_generated_at TEXT;
ALTER TABLE daily_reviews ADD COLUMN orchestration_run_id TEXT;

CREATE INDEX IF NOT EXISTS idx_daily_reviews_orchestration_run ON daily_reviews(orchestration_run_id);
