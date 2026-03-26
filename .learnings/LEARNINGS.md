# LEARNINGS.md

This file tracks corrections, knowledge gaps, and best practices for the Opti project.

## [LRN-20260326-001] backend-frontend-reload-after-dev-changes

**Logged**: 2026-03-26T13:18:00
**Priority**: medium
**Status**: captured
**Area**: dev-workflow

### Summary
After developer implements backend/frontend code changes, the running processes may not reflect the updates until manually restarted.

### Details
During UX polish implementation for duration estimation and theme consistency, backend continued serving old `deterministic-fallback` responses (`priority: medium`, `duration: null`) even after code changes were saved. This occurred because live uvicorn processes don't automatically reload all code changes, especially in production-style deployments vs dev-mode reloads.

Frontend also showed stale behavior when multiple vite instances were running simultaneously, causing inconsistent state.

### Suggested Action
After backend/frontend code changes from developer subagent:
1. Kill all running uvicorn processes: `pkill -9 -f "uvicorn"`
2. Kill all running vite processes: `pkill -9 -f "vite"`
3. Restart backend: `uv run uvicorn opti.app:app --host 127.0.0.1 --port 8000 --reload`
4. Restart frontend: `cd opti-frontend && npm run dev`

### Metadata
- Source: user-feedback
- Related Files: opti/app:app, opti-frontend/vite.config.ts
- Tags: dev-workflow, reload, staging
- Pattern-Key: dev-server-stale-process

---