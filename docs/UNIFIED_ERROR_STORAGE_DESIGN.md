# Unified Error Storage Design

## Purpose
Centralized storage for all application errors (backend + frontend) to enable comprehensive analysis and pattern detection.

## Components

### 1. Backend Error Events Table
- `error_events` table in SQLite
- Fields: id, timestamp, level, source, correlation_id, error_type, message, context, stack_trace, user_id, session_id
- Indexed by timestamp and error_type for efficient querying

### 2. Frontend Error Reporting Endpoint
- `POST /api/v1/errors/frontend`
- Accepts structured error reports from browser
- Validates and stores in error_events table
- Includes correlation_id for cross-reference

### 3. Frontend Error Reporter
- Global Vue error handler
- Captures unhandled promise rejections
- Reports errors to backend endpoint
- Maintains correlation_id from requests

### 4. Error Analysis Cron
- Reads from unified error_events table
- Detects patterns across frontend/backend
- Generates consolidated reports
- Extracts lessons from cross-layer failures

## Benefits
- Single source of truth for all errors
- Cross-layer pattern detection
- Correlation between frontend/backend issues
- Historical analysis and trend detection
- Automated lesson extraction