-- Migration for explanation domain

-- Create day_explanations table
CREATE TABLE IF NOT EXISTS day_explanations (
    day_key TEXT PRIMARY KEY NOT NULL,
    summary_text TEXT NOT NULL,
    primary_bottleneck TEXT NOT NULL,
    contributing_factors TEXT, -- JSON array of strings
    adaptation_suggestions TEXT, -- JSON array of strings
    evidence_refs TEXT, -- JSON array of strings
    created_at TEXT NOT NULL
);

-- Create replan_explanations table
CREATE TABLE IF NOT EXISTS replan_explanations (
    replan_id TEXT PRIMARY KEY NOT NULL,
    plan_before_ref TEXT,
    plan_after_ref TEXT,
    summary_text TEXT NOT NULL,
    primary_reason TEXT,
    evidence_refs TEXT, -- JSON array of strings
    created_at TEXT NOT NULL
);
