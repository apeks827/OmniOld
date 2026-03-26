-- Migration: Task Tags
-- Adds tags column to tasks table for categorization support.

ALTER TABLE tasks ADD COLUMN tags TEXT NULL;
