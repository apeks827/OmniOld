# Stage 10.1: Apple Sync Real-World Validation & Operator Integration

**Date:** 2026-03-27  
**Type:** Integration & Validation Follow-up  
**Parent Stage:** Stage 10 (Apple Calendar/Reminders Bridge MVP)  
**Status:** Design Complete

---

## Executive Summary

**Purpose:** Complete Stage 10 delivery by validating real iCloud behavior, establishing operator setup flow, and ensuring production readiness.

**Current Reality:**
- ✅ Sync domain fully implemented (service, repository, models, CalDAV client)
- ✅ Orchestration steps registered and wired into `DAILY_PIPELINE_STEPS`
- ✅ API endpoints complete (10 endpoints: config, trigger, status, stats, history)
- ✅ Test coverage passing (22 integration tests with mocked CalDAV)
- ⚠️ **NOT DONE:** Real iCloud validation
- ⚠️ **NOT DONE:** Operator setup documentation
- ⚠️ **NOT DONE:** Production smoke test

**The Gap:**  
Sync infrastructure exists and is orchestration-ready, but has never been tested against real Apple servers. Operator (Sergey) has no documented path from "I want sync" to "sync works daily."

**This Stage Closes That Gap.**

---

## Stage Name

**Stage 10.1: Apple Sync Real-World Validation & Operator Integration**

---

## In Scope

### 1. Real iCloud Validation Workflow

**What:**
- Configure real Apple Calendar credentials (app-specific password)
- Execute manual sync against real iCloud CalDAV/CardDAV servers
- Verify bidirectional calendar sync (import + export)
- Verify unidirectional reminders sync (import only)
- Document real-world behavior, edge cases, and performance characteristics

**Why:**
- All current tests use mocked CalDAV responses
- Real Apple servers may behave differently (auth, rate limits, timeouts, data formats)
- Need to validate encryption, credential handling, and error recovery in production context

**Acceptance Criteria:**
- [ ] Real Apple ID configured with app-specific password
- [ ] Manual calendar sync executes successfully via API
- [ ] Events imported from Apple Calendar → Opti `calendar_slots`
- [ ] Events exported from Opti `calendar_slots` → Apple Calendar
- [ ] Reminders imported from Apple Reminders → Opti `inbox_items`
- [ ] Sync metadata persisted correctly (`external_id`, `sync_status`, `last_sync_at`)
- [ ] `sync_history` records real `duration_seconds`
- [ ] No crashes, no credential leaks, no data corruption

---

### 2. Operator Setup/Config Flow

**What:**
- Document step-by-step setup process for Sergey
- Create setup script or CLI helper (optional, if valuable)
- Validate config persistence and retrieval
- Ensure operator can enable/disable sync without code changes

**Why:**
- Operator should not need to read source code to configure sync
- Setup should be repeatable and auditable
- Config should survive database migrations and service restarts

**User Flow (Sergey's Perspective):**

```bash
# Step 1: Generate Apple app-specific password
# (Manual step via appleid.apple.com)

# Step 2: Configure Apple Calendar sync
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/config \
  -H "Content-Type: application/json" \
  -d '{
    "username": "sergey@example.com",
    "password": "xxxx-xxxx-xxxx-xxxx",
    "calendar_name": "Opti",
    "sync_time_range_days": 90,
    "enabled": true
  }'

# Step 3: Configure Apple Reminders sync
curl -X POST http://localhost:8000/api/v1/sync/apple/reminders/config \
  -H "Content-Type: application/json" \
  -d '{
    "username": "sergey@example.com",
    "password": "xxxx-xxxx-xxxx-xxxx",
    "reminders_list": "Inbox",
    "enabled": true
  }'

# Step 4: Verify config
curl http://localhost:8000/api/v1/sync/apple/config

# Step 5: Trigger manual sync (test)
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
curl -X POST http://localhost:8000/api/v1/sync/apple/reminders/sync

# Step 6: Check sync status
curl http://localhost:8000/api/v1/sync/apple/status

# Step 7: Wait for next daily orchestration (06:00 Moscow time)
# Sync should run automatically as part of daily pipeline
```

**Acceptance Criteria:**
- [x] Setup flow documented in `docs/apple_sync_setup.md`
- [ ] Operator can configure sync via API without reading code
- [ ] Config persists across service restarts
- [ ] Operator can enable/disable sync via API
- [ ] Operator can verify sync status via API

---

### 3. Minimal Status Surface / Operability

**What:**
- Ensure operator can answer: "Is sync working?"
- Ensure operator can answer: "When did sync last run?"
- Ensure operator can answer: "Did sync fail? Why?"
- Minimal visibility via existing API endpoints (no new UI required)

**Status Surface (API-based):**

```bash
# Quick health check
curl http://localhost:8000/api/v1/sync/apple/status
# Returns: enabled, last_sync_at, sync_status, stats, last_error

# Recent sync history
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
# Returns: last 10 sync runs with status, duration, errors

# Orchestration integration check
curl http://localhost:8000/api/v1/orchestration/runs?limit=1
# Returns: latest daily run with step details including ios_calendar_sync, ios_reminders_sync
```

**Acceptance Criteria:**
- [ ] Operator can check sync health via `/sync/apple/status`
- [ ] Operator can view sync history via `/sync/apple/history`
- [ ] Operator can see sync step results in orchestration run detail
- [ ] Sync errors are visible in API responses (not buried in logs)

---

### 4. Failure Handling and Troubleshooting Expectations

**What:**
- Document expected failure modes
- Validate graceful degradation (orchestration continues despite sync failure)
- Provide troubleshooting guide for common errors

**Expected Failure Modes:**

| Failure | Cause | Behavior | Recovery |
|---------|-------|----------|----------|
| **Auth failure** | Invalid credentials, expired app-specific password | Sync step returns `status=failed`, orchestration continues | Operator reconfigures credentials via API |
| **Network timeout** | iCloud unreachable, slow connection | Sync step returns `status=failed` after timeout, orchestration continues | Retry on next daily run |
| **Rate limiting** | Too many requests to iCloud | Sync step returns `status=failed`, orchestration continues | Retry on next daily run |
| **Duplicate detection** | Event/reminder already imported | Skipped (not an error), counted in `events_skipped` | No action needed |
| **CalDAV protocol error** | Malformed response from iCloud | Sync step returns `status=failed`, orchestration continues | Log error, retry on next run |

**Graceful Degradation:**
- Sync failure does NOT block other orchestration steps
- `inbox_batch`, `daily_explanation`, `task_scoring` continue normally
- Sync errors logged to `sync_history` and unified error storage
- Operator notified via orchestration run status (if monitoring enabled)

**Troubleshooting Guide (to be documented):**

```
Problem: Sync step shows status=skipped
Solution: Check sync config exists and enabled=true via /sync/apple/config

Problem: Sync fails with "authentication failed"
Solution: Regenerate app-specific password at appleid.apple.com, reconfigure via API

Problem: Sync fails with "calendar not found"
Solution: Verify calendar_name matches actual calendar in Apple Calendar app

Problem: Sync succeeds but no events imported
Solution: Check sync_time_range_days, verify events exist in Apple Calendar within range

Problem: Sync duration_seconds > 30
Solution: Normal for first sync (large dataset), subsequent syncs should be faster
```

**Acceptance Criteria:**
- [ ] Auth failure tested and handled gracefully
- [ ] Network timeout tested (simulated or real)
- [ ] Orchestration continues despite sync failure (verified)
- [ ] Sync errors logged to `sync_history` with `error_code` and `error_message`
- [x] Troubleshooting guide documented in `docs/apple_sync_troubleshooting.md`

---

### 5. Acceptance Criteria for Stage 10.1 Complete

**Stage 10.1 is complete when ALL of the following are true:**

#### Real iCloud Validation
- [ ] Real Apple ID configured with app-specific password
- [ ] Manual calendar sync executed successfully against real iCloud
- [ ] Events imported from Apple Calendar → Opti (verified in database)
- [ ] Events exported from Opti → Apple Calendar (verified in Apple Calendar app)
- [ ] Reminders imported from Apple Reminders → Opti (verified in database)
- [ ] Sync metadata persisted correctly (`external_id`, `sync_status`, `last_sync_at`, `sync_direction`)
- [ ] `sync_history` records real `duration_seconds` (not null, not zero)
- [ ] No crashes, no credential leaks, no data corruption observed

#### Orchestration Integration
- [ ] Daily orchestration executed with sync steps enabled (not skipped)
- [ ] `ios_calendar_sync` step output visible in orchestration run detail
- [ ] `ios_reminders_sync` step output visible in orchestration run detail
- [ ] Sync step outputs include `events_imported`, `events_exported`, `reminders_imported`, `duration_seconds`
- [ ] Orchestration continues normally when sync succeeds
- [ ] Orchestration continues normally when sync fails (graceful degradation verified)

#### Operator Setup
- [x] Setup documentation exists: `docs/apple_sync_setup.md`
- [x] Troubleshooting documentation exists: `docs/apple_sync_troubleshooting.md`
- [ ] Operator can configure sync via API without reading source code
- [ ] Operator can enable/disable sync via API
- [ ] Operator can verify sync status via API
- [ ] Config persists across service restarts (verified)

#### Error Handling
- [ ] Auth failure tested and handled gracefully (sync fails, orchestration continues)
- [ ] Network timeout tested (simulated or real, sync fails, orchestration continues)
- [ ] Sync errors logged to `sync_history` with `error_code` and `error_message`
- [ ] Sync errors visible in `/sync/apple/status` response
- [ ] Sync errors visible in orchestration run detail

#### Documentation
- [x] `docs/apple_sync_setup.md` written (step-by-step setup guide)
- [x] `docs/apple_sync_troubleshooting.md` written (common errors and solutions)
- [ ] `STAGE10.1_VALIDATION_REPORT.md` written (real iCloud test results, edge cases discovered)
- [ ] `STAGE10_IMPLEMENTATION_STATUS.md` updated (mark Stage 10.1 complete)

---

## Out of Scope

**Explicitly NOT in Stage 10.1:**

❌ **Frontend sync UI** — Deferred to future stage (Stage 11+)  
❌ **Sync history visualization** — API exists, UI deferred  
❌ **Bidirectional reminders sync** — MVP is import-only by design  
❌ **Recurring event support** — Documented limitation, deferred  
❌ **Multi-calendar support** — MVP is single calendar, deferred  
❌ **Push notifications for sync events** — Deferred  
❌ **Credential encryption hardening** — Current Fernet + SHA256 acceptable for MVP  
❌ **Sync conflict resolution** — Simple last-write-wins for MVP  
❌ **Sync scheduling customization** — Daily at 06:00 is fixed for MVP  
❌ **Sync performance optimization** — Acceptable if <60s, optimize later if needed  
❌ **Sync retry logic** — Manual retry via API or next daily run is sufficient  
❌ **Sync webhook/callback support** — Not needed for MVP  

---

## Required Backend/Frontend Changes

### Backend Changes

**None required.** All sync infrastructure is already implemented:
- ✅ Sync domain complete (`opti/domains/sync/`)
- ✅ Orchestration steps registered (`opti/domains/sync/orchestration_steps.py`)
- ✅ API endpoints complete (`opti/api/v1/sync.py`)
- ✅ Database schema complete (`sync_config`, `sync_history`)
- ✅ Credential encryption implemented (Fernet + SHA256)

**Possible minor additions (if discovered during validation):**
- Additional error codes for real-world edge cases
- Timeout configuration (if default is too short/long)
- Logging improvements (if troubleshooting is difficult)

### Frontend Changes

**None required for Stage 10.1.**

Sync is fully operational via API. Frontend integration deferred to future stage.

**Optional (low priority):**
- Add sync status card to Settings page (show enabled/disabled, last_sync_at)
- Add sync config form to Settings page (alternative to API)
- Defer to Stage 11+ if time-constrained

---

## How Orchestration Should Be Validated in Real Use

### Validation Method: Manual Daily Run + Observation

**Step 1: Configure Sync**
```bash
# Configure both services via API (see Operator Setup Flow above)
```

**Step 2: Trigger Manual Orchestration Run**
```bash
# Trigger daily orchestration manually (don't wait for 06:00 cron)
curl -X POST http://localhost:8000/api/v1/orchestration/trigger \
  -H "Content-Type: application/json" \
  -d '{"pipeline_type": "daily_orchestration", "scope_key": "day:2026-03-27"}'
```

**Step 3: Verify Sync Steps Executed**
```bash
# Get latest orchestration run
curl http://localhost:8000/api/v1/orchestration/runs?limit=1

# Expected output includes:
# - ios_calendar_sync: status=success, events_imported=N, events_exported=M, duration_seconds=X
# - ios_reminders_sync: status=success, reminders_imported=N, duration_seconds=X
```

**Step 4: Verify Data Imported**
```bash
# Check calendar_slots for imported events
sqlite3 opti.db "SELECT id, title, start_time, external_id, sync_status, sync_direction FROM calendar_slots WHERE sync_direction='from_external' LIMIT 10;"

# Check inbox_items for imported reminders
sqlite3 opti.db "SELECT id, text, source, external_id, sync_status, sync_direction FROM inbox_items WHERE source='apple_reminders' LIMIT 10;"
```

**Step 5: Verify Data Exported**
```bash
# Check Apple Calendar app manually:
# - Open Apple Calendar
# - Look for "Opti" calendar
# - Verify events created in Opti appear in Apple Calendar
```

**Step 6: Verify Sync History**
```bash
# Check sync_history table
sqlite3 opti.db "SELECT id, service_type, started_at, completed_at, duration_seconds, status, result_data FROM sync_history ORDER BY started_at DESC LIMIT 5;"

# Or via API
curl http://localhost:8000/api/v1/sync/apple/history?limit=5
```

**Step 7: Test Failure Scenario**
```bash
# Disable sync
curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
  -H "Content-Type: application/json" \
  -d '{"service_type": "apple_calendar", "enabled": false}'

# Trigger orchestration again
curl -X POST http://localhost:8000/api/v1/orchestration/trigger \
  -H "Content-Type: application/json" \
  -d '{"pipeline_type": "daily_orchestration", "scope_key": "day:2026-03-27"}'

# Verify sync step shows status=skipped, reason=not_configured_or_disabled
curl http://localhost:8000/api/v1/orchestration/runs?limit=1

# Verify orchestration continues normally (other steps succeed)
```

**Step 8: Wait for Real Daily Run**
```bash
# Wait for next 06:00 Moscow time
# Check orchestration runs the next morning
curl http://localhost:8000/api/v1/orchestration/runs?limit=1

# Verify sync ran automatically as part of daily pipeline
```

---

## What Manual Smoke Tests Are Mandatory

### Mandatory Smoke Tests (Before Stage 10.1 Sign-off)

#### Test 1: Real iCloud Calendar Sync (Bidirectional)

**Setup:**
- Configure Apple Calendar sync with real credentials
- Create 2-3 test events in Apple Calendar
- Create 2-3 test events in Opti (via API or UI)

**Execute:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
```

**Verify:**
- [ ] Apple Calendar events imported to Opti `calendar_slots`
- [ ] Opti events exported to Apple Calendar (visible in app)
- [ ] `external_id` populated for all synced events
- [ ] `sync_status='synced'` for all synced events
- [ ] `sync_direction='from_external'` for imported events
- [ ] `sync_direction='to_external'` or `'bidirectional'` for exported events
- [ ] No duplicate events created
- [ ] `sync_history` record created with `status='success'`
- [ ] `duration_seconds` is reasonable (<60s for small dataset)

---

#### Test 2: Real iCloud Reminders Sync (Import Only)

**Setup:**
- Configure Apple Reminders sync with real credentials
- Create 2-3 test reminders in Apple Reminders (incomplete)

**Execute:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/reminders/sync
```

**Verify:**
- [ ] Apple Reminders imported to Opti `inbox_items`
- [ ] `source='apple_reminders'` for imported items
- [ ] `external_id` populated for all synced reminders
- [ ] `sync_status='synced'` for all synced reminders
- [ ] `sync_direction='from_external'` for imported reminders
- [ ] Completed reminders NOT imported (skipped)
- [ ] No duplicate reminders created
- [ ] `sync_history` record created with `status='success'`

---

#### Test 3: Orchestration Integration (Sync Enabled)

**Setup:**
- Ensure sync config exists and `enabled=true`

**Execute:**
```bash
# Trigger daily orchestration manually
curl -X POST http://localhost:8000/api/v1/orchestration/trigger \
  -H "Content-Type: application/json" \
  -d '{"pipeline_type": "daily_orchestration", "scope_key": "day:2026-03-27"}'
```

**Verify:**
- [ ] Orchestration run completes successfully
- [ ] `ios_calendar_sync` step shows `status=success` (not skipped)
- [ ] `ios_reminders_sync` step shows `status=success` (not skipped)
- [ ] Step outputs include `events_imported`, `events_exported`, `reminders_imported`, `duration_seconds`
- [ ] Other orchestration steps continue normally (inbox_batch, daily_explanation, etc.)

---

#### Test 4: Orchestration Integration (Sync Disabled)

**Setup:**
- Disable sync via API

**Execute:**
```bash
curl -X PATCH http://localhost:8000/api/v1/sync/apple/config \
  -H "Content-Type: application/json" \
  -d '{"service_type": "apple_calendar", "enabled": false}'

curl -X POST http://localhost:8000/api/v1/orchestration/trigger \
  -H "Content-Type: application/json" \
  -d '{"pipeline_type": "daily_orchestration", "scope_key": "day:2026-03-27"}'
```

**Verify:**
- [ ] Orchestration run completes successfully
- [ ] `ios_calendar_sync` step shows `status=skipped`, `reason=not_configured_or_disabled`
- [ ] `ios_reminders_sync` step shows `status=skipped` (if also disabled)
- [ ] Other orchestration steps continue normally

---

#### Test 5: Auth Failure Handling

**Setup:**
- Configure sync with invalid credentials (wrong password)

**Execute:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
```

**Verify:**
- [ ] Sync fails with `status=failed`
- [ ] `error_code='sync_failed'` or similar
- [ ] `error_message` contains useful info (e.g., "authentication failed")
- [ ] `sync_history` record created with `status='failed'`
- [ ] No crash, no credential leak in logs
- [ ] Orchestration continues normally (if triggered as part of daily run)

---

#### Test 6: Network Timeout Handling (Optional, if feasible)

**Setup:**
- Simulate network timeout (disconnect network, or use firewall rule)

**Execute:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
```

**Verify:**
- [ ] Sync fails with `status=failed` after timeout
- [ ] `error_code` and `error_message` indicate timeout
- [ ] `sync_history` record created with `status='failed'`
- [ ] No crash, no hanging process
- [ ] Orchestration continues normally (if triggered as part of daily run)

---

#### Test 7: Config Persistence Across Restart

**Setup:**
- Configure sync via API
- Restart Opti backend service

**Execute:**
```bash
# After restart
curl http://localhost:8000/api/v1/sync/apple/config
```

**Verify:**
- [ ] Config still exists (not lost)
- [ ] `enabled` state preserved
- [ ] Credentials still encrypted and retrievable
- [ ] Sync still works after restart

---

## What Should Be Documented for Setup/Troubleshooting

### Documentation Deliverables

#### 1. `docs/apple_sync_setup.md`

**Contents:**
- Prerequisites (Apple ID, app-specific password)
- Step-by-step setup guide (with curl examples)
- How to generate app-specific password (link to appleid.apple.com)
- How to verify setup (status checks)
- How to enable/disable sync
- How to reconfigure credentials
- How to check sync history

**Target Audience:** Sergey (operator)

**Tone:** Practical, step-by-step, no jargon

---

#### 2. `docs/apple_sync_troubleshooting.md`

**Contents:**
- Common error scenarios (auth failure, network timeout, calendar not found, etc.)
- How to diagnose each error (API endpoints, logs, database queries)
- How to fix each error (reconfigure, retry, check config)
- How to verify fix worked
- When to escalate (bugs vs. config issues)

**Target Audience:** Sergey (operator)

**Tone:** Diagnostic, solution-oriented

---

#### 3. `STAGE10.1_VALIDATION_REPORT.md`

**Contents:**
- Real iCloud test results (what was tested, what worked, what didn't)
- Edge cases discovered (if any)
- Performance characteristics (sync duration, data volume)
- Known limitations (recurring events, multi-calendar, etc.)
- Recommendations for future improvements

**Target Audience:** Development team (for future stages)

**Tone:** Technical, factual, forward-looking

---

#### 4. Update `STAGE10_IMPLEMENTATION_STATUS.md`

**Add Section:**
```markdown
## Stage 10.1: Real-World Validation & Operator Integration

**Status:** ✅ COMPLETE

**Completed:**
- Real iCloud validation (calendar + reminders)
- Orchestration integration verified
- Operator setup documented
- Troubleshooting guide written
- Error handling validated

**Acceptance Criteria Met:**
- [x] Real iCloud sync tested and working
- [x] Orchestration integration verified
- [x] Operator setup documented
- [x] Error handling validated
- [x] Documentation complete

**Known Limitations:**
- Recurring events not supported (documented)
- Multi-calendar not supported (single calendar MVP)
- Bidirectional reminders not supported (import-only MVP)

**Next Stage:** Stage 11 (TBD: Weekly Review, Nutrition, or Habit Enhancements)
```

---

## Suggested Role Sequence After This Design

### Role Sequence for Stage 10.1 Implementation

**1. developer** (4-6 hours)
- Configure real Apple Calendar credentials (app-specific password)
- Execute manual sync against real iCloud
- Verify bidirectional calendar sync (import + export)
- Verify unidirectional reminders sync (import only)
- Test auth failure, network timeout (if feasible)
- Verify orchestration integration (sync enabled + disabled)
- Verify config persistence across restart
- Document any edge cases discovered
- Update `STAGE10_IMPLEMENTATION_STATUS.md`

**2. qa-engineer** (2-3 hours)
- Execute all 7 mandatory smoke tests
- Verify sync metadata persisted correctly
- Verify orchestration continues despite sync failure
- Verify sync errors logged to `sync_history`
- Verify sync errors visible in API responses
- Document test results in `STAGE10.1_VALIDATION_REPORT.md`

**3. tech-writer** (2 hours)
- Write `docs/apple_sync_setup.md` (step-by-step setup guide)
- Write `docs/apple_sync_troubleshooting.md` (common errors and solutions)
- Review and polish `STAGE10.1_VALIDATION_REPORT.md`
- Update `STAGE10_IMPLEMENTATION_STATUS.md` (mark Stage 10.1 complete)

**4. critic** (1 hour)
- Review real iCloud test results
- Review operator setup flow (is it actually usable?)
- Review troubleshooting guide (does it cover real scenarios?)
- Review production readiness (any remaining gaps?)
- Identify any remaining risks or improvements

**5. Pulse** (commit + report)
- Review all deliverables
- Commit changes (docs only, no code changes expected)
- Update memory with Stage 10.1 completion
- Report to Sergey

**Total Estimated Effort:** 9-12 hours (1-2 days)

---

## Constraints Honored

✅ **Keep it small and practical** — No new features, just validation and docs  
✅ **No big dashboard project** — API-only status surface, no UI  
✅ **No multi-provider abstraction** — Apple-only, no generic sync framework  
✅ **No recurring-event complexity** — Documented limitation, deferred  
✅ **Avoid enterprise-style process overhead** — Minimal docs, practical focus  

---

## Success Metrics

**Stage 10.1 is successful when:**

1. **Sergey can set up sync in <10 minutes** using only the setup doc
2. **Sync runs automatically every day** as part of daily orchestration
3. **Sergey can diagnose sync issues** using the troubleshooting doc
4. **No sync-related crashes or data corruption** observed in production
5. **Sync errors are visible and actionable** (not buried in logs)

---

## What Comes After Stage 10.1

Once Stage 10.1 is complete, Stage 10 is fully closed and production-ready.

**Next recommended stages (in priority order):**

### Option A: Stage 11 — Weekly Review & Planning (HIGHEST VALUE)
- Weekly orchestration pipeline (runs Sunday evening)
- Week-level execution analysis (7-day aggregation)
- Weekly goal tracking (progress, streaks, trends)
- Weekly planning suggestions (based on patterns)

### Option B: Stage 11 — Nutrition Tracking (MEDIUM VALUE)
- Nutrition domain (meals, macros, daily targets)
- Meal logging API and UI
- Daily nutrition review (calories, protein, carbs, fats)
- Integration with daily orchestration

### Option C: Stage 11 — Habit Tracking Enhancements (LOWER VALUE)
- Habit streak visualization
- Habit templates (common habits with defaults)
- Habit suggestions based on execution patterns

**Recommendation:** Weekly Review & Planning (natural extension of daily orchestration, high user value)

---

## End of Design

**Next Steps:**
1. Pulse reviews and approves this design
2. Spawn developer to execute real iCloud validation
3. Spawn qa-engineer to execute mandatory smoke tests
4. Spawn tech-writer to write setup and troubleshooting docs
5. Spawn critic to review production readiness
6. Pulse commits docs and reports completion to Sergey

**Deliverable:** This design document is complete and ready for implementation.
