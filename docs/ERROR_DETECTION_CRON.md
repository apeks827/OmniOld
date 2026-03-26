# Error Detection and Learning Cron Job

This cron job periodically analyzes application logs to detect errors and extract lessons for prevention.

## Purpose
- Detect recurring error patterns in backend/frontend logs
- Identify operational anomalies
- Extract actionable lessons from failures
- Generate learning summaries to prevent repetition

## Schedule
Currently disabled by default - must be enabled manually via OpenClaw cron API

## Behavior
- Runs log analysis on demand
- Generates error reports in docs/error_reports/
- Identifies patterns and suggests preventive measures
- Updates MEMORY.md with extracted lessons

## Configuration
- Frequency: adjustable via cron schedule when enabled
- Log sources: backend logs, frontend console logs, systemd journal
- Output: structured reports with pattern analysis