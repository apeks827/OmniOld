-- Migration: Add tags column to task_candidates table
-- Adds tags column to task_candidates for Stage 11 enrichment support.

ALTER TABLE task_candidates ADD COLUMN tags TEXT NULL;
