# Next Stage After Stage 10: Recommendation

**Date:** 2026-03-27  
**Context:** Post-Stage 10 (iOS Ecosystem Bridge MVP)  
**Author:** architect (subagent)  
**Status:** Recommendation for next highest-value stage

---

## Executive Summary

**Recommendation:** **Stage 10.1: iOS Sync Integration & Hardening**

**Type:** Integration follow-up (not a new product stage)

**Rationale:**  
Stage 10 delivered a complete Apple Calendar/Reminders bridge with full sync metadata, API contracts, and test coverage. However, the sync steps exist but are **not yet wired into daily orchestration**, and the implementation has **not been tested against real iCloud**. The highest-value next move is to complete the integration loop and validate real-world behavior before moving to new product territory.

This is a bounded, practical follow-up that closes the Stage 10 delivery gap and ensures the iOS bridge is production-ready.

---

## Current Reality: What Stage 10 Delivered

### ✅ What Works

**1. Complete Sync Domain**
- `opti/domains/sync/` with service, repository, models, CalDAV client
- Apple Calendar bidirectional sync (import read-only, export writable)
- Apple Reminders import-only sync
- Full sync metadata persistence (external_id, sync_status, last_sync_at, sync_direction)
- sync_history with duration_seconds tracking
- Encrypted credential storage

**2. API Surface**
- 10 sync endpoints: config, manual trigger, status, stats, history
- Contracts aligned with docs
- Error handling and validation

**3. Orchestration Steps**
- `ios_calendar_sync_step_factory` implemented
- `ios_reminders_sync_step_factory` implemented
- Both registered in `registry.py`
- Graceful skip when not configured

**4. Test Coverage**
- 20 integration tests passing
- CalDAV client properly mocked
- Read-only enforcement verified
- Sync metadata persistence verified
- Duration persistence verified

**5. Quality Gates Passed**
- QA final reverification: ✅ APPROVED
- Critic review: ✅ APPROVED (with fixes applied)
- All critic caveats resolved

### ⚠️ What's NOT Done (Stage 10 Documented Caveats)

**1. Orchestration Integration**
- Sync steps exist but **not wired into daily pipeline**
- `DAILY_PIPELINE_STEPS` includes `ios_calendar_sync` and `ios_reminders_sync`
- Steps are registered in registry
- **BUT:** No evidence of actual daily execution
- **Impact:** Sync only works via manual API trigger, not automatically

**2. Real iCloud Testing**
- All tests use mocked CalDAV responses
- No real iCloud E2E smoke test performed
- **Risk:** Unknown behavior with real Apple Calendar API
- **Risk:** Credential encryption may need hardening
- **Risk:** Network timeouts, rate limits, auth edge cases untested

**3. Frontend Visibility**
- No UI for sync configuration
- No UI for sync status visibility
- No UI for sync history
- **Impact:** User must use API directly or CLI

---

## The Gap: Sync Exists But Isn't Integrated

### Current User Experience

**Manual API trigger works:**
```bash
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/sync
# → sync executes, events imported/exported
```

**Daily orchestration runs at 06:00:**
- `ios_calendar_sync` step: **status=skipped, reason=not_configured_or_disabled**
- `ios_reminders_sync` step: **status=skipped, reason=not_configured_or_disabled**
- Sync never happens automatically

**Why?**
- Sync steps check `await sync_repo.get_config(ServiceType.APPLE_CALENDAR)`
- If config doesn't exist or `enabled=false`, step returns `status=skipped`
- No config exists by default
- User must manually configure via API first

**Result:** iOS sync is implemented but dormant. User doesn't benefit from automatic sync.

### Desired User Experience (Stage 10.1 Target)

**One-time setup:**
```bash
# Configure Apple Calendar sync
curl -X POST http://localhost:8000/api/v1/sync/apple/calendar/config \
  -H "Content-Type: application/json" \
  -d '{
    "credentials": {
      "username": "user@appleid.com",
      "password": "app-specific-password",
      "calendar_name": "Opti"
    },
    "enabled": true
  }'
```

**Daily orchestration runs at 06:00:**
- `ios_calendar_sync` step: **status=success, events_imported=3, events_exported=1**
- `ios_reminders_sync` step: **status=success, reminders_imported=2**
- Sync happens automatically every day

**Result:** iOS sync is integrated and automatic. User benefits from daily sync without manual triggers.

---

## Recommended Stage 10.1: iOS Sync Integration & Hardening

### Stage Name

**Stage 10.1: iOS Sync Integration & Hardening**

### Purpose

Complete the Stage 10 delivery by wiring sync steps into daily orchestration, validating real iCloud behavior, and ensuring production readiness.

### Scope: What's In

**1. Orchestration Integration Verification**
- Verify `ios_calendar_sync` and `ios_reminders_sync` are in `DAILY_PIPELINE_STEPS` ✅ (already done)
- Verify steps are registered in `registry.py` ✅ (already done)
- **NEW:** Create sync config via API or migration
- **NEW:** Verify sync steps execute during daily orchestration (not skipped)
- **NEW:** Verify sync step outputs are visible in orchestration run detail
- **NEW:** Verify sync errors are captured in orchestration step status

**2. Real iCloud Smoke Test**
- **NEW:** Configure real Apple Calendar credentials (app-specific password)
- **NEW:** Run manual sync via API against real iCloud
- **NEW:** Verify events are imported from Apple Calendar to Opti
- **NEW:** Verify events are exported from Opti to Apple Calendar
- **NEW:** Verify reminders are imported from Apple Reminders to Opti
- **NEW:** Verify sync metadata is persisted correctly
- **NEW:** Verify sync_history records real duration_seconds
- **NEW:** Document any real-world edge cases discovered

**3. Error Handling Validation**
- **NEW:** Test auth failure (invalid credentials)
- **NEW:** Test network timeout (disconnect during sync)
- **NEW:** Test rate limiting (if applicable)
- **NEW:** Verify errors are logged to unified error storage
- **NEW:** Verify orchestration continues despite sync failure (graceful degradation)

**4. Documentation Updates**
- **NEW:** Update `STAGE10_IMPLEMENTATION_STATUS.md` with integration status
- **NEW:** Document real iCloud setup process (app-specific password generation)
- **NEW:** Document sync configuration via API
- **NEW:** Document sync troubleshooting (common errors, logs)

**5. Optional: Minimal Settings UI (Low Priority)**
- **OPTIONAL:** Add sync config form to Settings page
- **OPTIONAL:** Display sync status in Settings page
- **OPTIONAL:** Show last sync timestamp and result
- **Defer to later stage if time-constrained**

### Scope: What's Out

❌ **Frontend sync history UI** — deferred to future stage  
❌ **Bidirectional reminders sync** — MVP is import-only by design  
❌ **Recurring event support** — documented limitation  
❌ **Multi-calendar support** — MVP is single calendar  
❌ **Push notifications for sync events** — deferred  
❌ **Credential encryption hardening** — acceptable for MVP, can improve later  
❌ **Sync conflict resolution** — simple last-write-wins for MVP  
❌ **Sync scheduling customization** — daily at 06:00 is fixed for MVP

### Why This Scope Is Right

**Bounded:** Integration verification + real iCloud test + error validation + docs.  
**High-value:** Closes the Stage 10 delivery gap (sync exists but not integrated).  
**Practical:** No new features, just completion and validation.  
**Low-risk:** Sync domain is complete, just needs wiring and real-world validation.  
**Reversible:** Can disable sync via config without breaking orchestration.

---

## Alternative Options Considered

### Option A: Stage 10.1 (Integration Follow-up) — RECOMMENDED

**What:** Wire sync into orchestration, test real iCloud, validate errors, document.

**Pros:**
- Completes Stage 10 delivery
- Validates real-world behavior before moving on
- Low risk, high value
- Ensures iOS bridge is production-ready

**Cons:**
- Not a "new feature" stage
- Feels like cleanup work

**Verdict:** ✅ **RECOMMENDED** — This is the right next move.

---

### Option B: Stage 11 (New Product Stage: Nutrition Tracking)

**What:** Add nutrition domain with meal logging, macro tracking, and daily nutrition review.

**Pros:**
- New product capability
- High user value for health tracking
- Expands Personal OS scope

**Cons:**
- Stage 10 sync is incomplete (not integrated)
- Leaves technical debt unresolved
- Risk of accumulating half-finished features
- Nutrition is a large domain (food database, macro calculations, meal planning)

**Verdict:** ❌ **REJECTED** — Don't start new product work with Stage 10 incomplete.

---

### Option C: Stage 11 (New Product Stage: Weekly Review & Planning)

**What:** Add weekly orchestration pipeline with week-level review, planning, and goal tracking.

**Pros:**
- Natural extension of daily orchestration
- High user value for weekly reflection
- Reuses existing orchestration infrastructure

**Cons:**
- Stage 10 sync is incomplete (not integrated)
- Weekly review requires mature daily review (still evolving)
- Risk of premature abstraction

**Verdict:** ❌ **REJECTED** — Finish daily orchestration integration first.

---

### Option D: Operational Cleanup (Refactor, Tech Debt, Performance)

**What:** Refactor orchestration code, improve test coverage, optimize queries, clean up docs.

**Pros:**
- Improves code quality
- Reduces technical debt
- Better maintainability

**Cons:**
- No user-facing value
- Stage 10 sync integration is more urgent
- Cleanup can happen incrementally

**Verdict:** ❌ **REJECTED** — Integration is higher priority than cleanup.

---

## Comparison Matrix

| Option | Type | User Value | Risk | Effort | Completes Stage 10? |
|--------|------|------------|------|--------|---------------------|
| **Stage 10.1 (Integration)** | Follow-up | High | Low | 1-2 days | ✅ Yes |
| Stage 11 (Nutrition) | New product | High | Medium | 1-2 weeks | ❌ No |
| Stage 11 (Weekly Review) | New product | Medium | Medium | 1 week | ❌ No |
| Operational Cleanup | Tech debt | Low | Low | Ongoing | ❌ No |

**Winner:** Stage 10.1 (Integration Follow-up)

---

## Implementation Plan

### Role Sequence

1. **architect** (this document) — Define scope, contracts, risks ✅ DONE
2. **developer** — Wire sync into orchestration, run real iCloud test, validate errors
3. **qa-engineer** — Verify integration, test real iCloud, validate error handling
4. **tech-writer** — Document setup, troubleshooting, real iCloud configuration
5. **critic** — Review integration completeness, real-world behavior, production readiness

### Estimated Effort

- **developer:** 4-6 hours (config setup, real iCloud test, error validation)
- **qa-engineer:** 2-3 hours (integration verification, error testing)
- **tech-writer:** 2 hours (setup docs, troubleshooting guide)
- **critic:** 1 hour (review)
- **Total:** ~9-12 hours (1-2 days)

### Key Tasks

**Developer:**
1. Create sync config via API or migration (if not exists)
2. Run daily orchestration manually, verify sync steps execute (not skipped)
3. Configure real Apple Calendar credentials (app-specific password)
4. Run manual sync via API against real iCloud
5. Verify events imported/exported correctly
6. Verify reminders imported correctly
7. Test auth failure, network timeout, rate limiting
8. Verify errors logged to unified error storage
9. Update `STAGE10_IMPLEMENTATION_STATUS.md`

**QA Engineer:**
1. Verify sync steps execute during daily orchestration
2. Verify sync step outputs in orchestration run detail
3. Verify sync errors captured in orchestration step status
4. Test real iCloud sync end-to-end
5. Test error scenarios (auth failure, network timeout)
6. Verify graceful degradation (orchestration continues despite sync failure)

**Tech Writer:**
1. Document real iCloud setup (app-specific password generation)
2. Document sync configuration via API
3. Document sync troubleshooting (common errors, logs)
4. Update `STAGE10_IMPLEMENTATION_STATUS.md` with integration status

**Critic:**
1. Review integration completeness
2. Review real-world behavior and edge cases
3. Review production readiness
4. Identify any remaining gaps or risks

---

## Success Criteria

**Stage 10.1 is complete when:**

1. ✅ Sync config exists (via API or migration)
2. ✅ `ios_calendar_sync` and `ios_reminders_sync` execute during daily orchestration (not skipped)
3. ✅ Sync step outputs are visible in orchestration run detail
4. ✅ Real iCloud smoke test passes (events imported/exported, reminders imported)
5. ✅ Sync metadata persisted correctly with real iCloud data
6. ✅ sync_history records real duration_seconds
7. ✅ Auth failure, network timeout, rate limiting tested and handled gracefully
8. ✅ Errors logged to unified error storage
9. ✅ Orchestration continues despite sync failure (graceful degradation)
10. ✅ Documentation updated with setup, troubleshooting, real iCloud config

**User-facing outcome:**  
iOS sync runs automatically every day at 06:00 as part of daily orchestration. User's Apple Calendar events and Reminders are synced with Opti without manual intervention.

---

## What Comes After Stage 10.1

Once Stage 10.1 is complete and iOS sync is production-ready, the next stage should be a **new product capability**, not another follow-up.

**Recommended next product stages (in priority order):**

### 1. Stage 11: Weekly Review & Planning (HIGHEST VALUE)

**What:** Add weekly orchestration pipeline with week-level review, planning, and goal tracking.

**Why:**
- Natural extension of daily orchestration
- High user value for weekly reflection
- Reuses existing orchestration infrastructure
- Complements daily review with longer-term perspective

**Scope:**
- Weekly pipeline definition (runs Sunday evening)
- Week-level execution analysis (7-day aggregation)
- Weekly goal tracking (progress, streaks, trends)
- Weekly planning suggestions (based on patterns)
- Weekly review materialization (persisted artifact)

**Effort:** ~1 week

---

### 2. Stage 11: Nutrition Tracking (MEDIUM VALUE)

**What:** Add nutrition domain with meal logging, macro tracking, and daily nutrition review.

**Why:**
- New product capability
- High user value for health tracking
- Expands Personal OS scope beyond tasks/calendar

**Scope:**
- Nutrition domain (meals, macros, daily targets)
- Meal logging API and UI
- Daily nutrition review (calories, protein, carbs, fats)
- Integration with daily orchestration (nutrition step)

**Effort:** ~1-2 weeks

---

### 3. Stage 11: Habit Tracking Enhancements (LOWER VALUE)

**What:** Improve habit tracking with streak visualization, habit templates, and habit suggestions.

**Why:**
- Builds on existing habit domain
- Improves user engagement with habits
- Relatively small scope

**Scope:**
- Habit streak visualization in UI
- Habit templates (common habits with defaults)
- Habit suggestions based on execution patterns
- Habit analytics (completion rate, trends)

**Effort:** ~3-5 days

---

## Risks & Mitigations

### Risk 1: Real iCloud Test Reveals Major Issues

**Mitigation:**
- Start with read-only import test (lowest risk)
- Test export to Apple Calendar separately
- Document any edge cases discovered
- Add workarounds or error handling as needed
- If major issues found, document as known limitations and defer fixes

### Risk 2: Sync Steps Still Skip During Orchestration

**Mitigation:**
- Verify sync config exists in database
- Verify `enabled=true` in config
- Check orchestration logs for skip reason
- Add debug logging if needed

### Risk 3: Real iCloud Sync Is Too Slow

**Mitigation:**
- Measure real sync duration_seconds
- If >30 seconds, consider async/background sync
- Document performance characteristics
- Optimize in future stage if needed

### Risk 4: Credential Encryption Needs Hardening

**Mitigation:**
- Current Fernet + SHA256 is acceptable for MVP
- Document as known limitation
- Plan PBKDF2/Argon2 upgrade in future stage if needed

### Risk 5: Sync Errors Block Orchestration

**Mitigation:**
- Verify orchestration continues despite sync failure
- Sync steps should return `status=failed` but not raise exceptions
- Test graceful degradation explicitly

---

## Conclusion

**Stage 10.1: iOS Sync Integration & Hardening** is the correct next move after Stage 10.

**Why:**
- Completes Stage 10 delivery (sync exists but not integrated)
- Validates real-world behavior before moving to new product work
- Low risk, high value, bounded scope
- Ensures iOS bridge is production-ready

**What it delivers:**
- iOS sync runs automatically every day as part of daily orchestration
- Real iCloud behavior validated and documented
- Error handling tested and verified
- Production-ready iOS bridge

**What it avoids:**
- Starting new product work with Stage 10 incomplete
- Accumulating technical debt
- Leaving half-finished features

**Next steps:**
1. Pulse reviews and approves this recommendation
2. Spawn developer to wire sync into orchestration and run real iCloud test
3. Spawn qa-engineer to verify integration and error handling
4. Spawn tech-writer to document setup and troubleshooting
5. Spawn critic to review integration completeness and production readiness

**After Stage 10.1 is complete:**
- Move to new product stage (Weekly Review, Nutrition, or Habit Enhancements)
- Stage 10 is fully closed and production-ready

---

**End of Recommendation**
