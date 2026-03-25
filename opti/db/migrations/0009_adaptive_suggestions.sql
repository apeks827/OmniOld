-- Migration: Adaptive Suggestions (Phase 7 Foundation)
-- This migration creates tables for daily reviews, adaptation candidates, and task candidates.

CREATE TABLE IF NOT EXISTS daily_reviews (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL UNIQUE, -- YYYY-MM-DD
    summary_text TEXT NOT NULL,
    primary_bottleneck TEXT NOT NULL,
    contributing_factors_json TEXT, -- JSON array of strings (BottleneckType)
    evidence_refs_json TEXT, -- JSON array of strings
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS adaptation_candidates (
    id TEXT PRIMARY KEY,
    review_id TEXT NOT NULL,
    candidate_kind TEXT NOT NULL,
    target_ref TEXT, -- Optional reference to task, block, etc.
    proposed_change TEXT NOT NULL,
    reason_summary TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending, accepted, dismissed
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (review_id) REFERENCES daily_reviews(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS task_candidates (
    id TEXT PRIMARY KEY,
    review_id TEXT NOT NULL,
    text TEXT NOT NULL,
    priority TEXT NOT NULL, -- low, medium, high
    reason_summary TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending, accepted, dismissed
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (review_id) REFERENCES daily_reviews(id) ON DELETE CASCADE
);

-- Indices for performance and constraints
CREATE INDEX IF NOT EXISTS idx_daily_reviews_date ON daily_reviews(date);
CREATE INDEX IF NOT EXISTS idx_adaptation_candidates_review_id ON adaptation_candidates(review_id);
CREATE INDEX IF NOT EXISTS idx_task_candidates_review_id ON task_candidates(review_id);
CREATE INDEX IF NOT EXISTS idx_adaptation_candidates_status ON adaptation_candidates(status);
CREATE INDEX IF NOT EXISTS idx_task_candidates_status ON task_candidates(status);
