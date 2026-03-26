# Stage 10 MVP - Critic Review Summary

**Date:** 2026-03-27 01:57 MSK  
**Reviewer:** Critic (subagent)  
**Full Review:** STAGE10_CRITIC_REVIEW.md

---

## Verdict

✅ **APPROVE WITH CAVEATS**

Stage 10 MVP is ready for commit with one 5-minute fix and documentation updates.

---

## Critical Findings

### 1. Missing `duration_seconds` in Sync History (Priority 1 - Fix Now)

**Issue:** `duration` is calculated but not passed to `update_history()`

**Location:** `opti/domains/sync/service.py` lines 324, 466

**Current code:**
```python
duration = int((datetime.now() - start_time).total_seconds())
await self.sync_repo.update_history(
    history.id,
    status=SyncHistoryStatus.SUCCESS,
    result_data=json.dumps({...}),
    # duration_seconds is missing here
)
```

**Fix:**
```python
await self.sync_repo.update_history(
    history.id,
    status=SyncHistoryStatus.SUCCESS,
    result_data=json.dumps({...}),
    duration_seconds=duration,  # Add this line
)
```

**Impact:** Without this, `avg_duration_seconds` stats will be NULL.

**Effort:** 5 minutes (2 locations: calendar sync success, reminders sync success)

---

### 2. Orchestration Steps Not Wired (Documentation Issue)

**Issue:** MVP doc claims "integration with daily orchestration" but steps are not wired into pipeline.

**Reality:**
- Step factories exist: `ios_calendar_sync_step_factory`, `ios_reminders_sync_step_factory`
- They are NOT registered in the daily pipeline definition
- Manual sync via API works fine

**Action:** Update `docs/STAGE10_IOS_ECOSYSTEM_BRIDGE_MVP.md` to say:
> "Orchestration step factories implemented (not yet wired into daily pipeline)"

**Follow-up task:** "Wire iOS sync steps into daily orchestration pipeline" (1-2 hours)

---

### 3. Reminders Import Missing Sync Metadata

**Issue:** Reminders are imported to inbox but `external_id` and `sync_status` are not set.

**Current code (line ~455 in service.py):**
```python
await self.inbox_repo.create_item(
    text=reminder["title"],
    source="apple_reminders",
)
```

**Missing:**
- `external_id` should be set to `reminder["uid"]`
- `sync_status` should be set to `'synced'`
- `sync_direction` should be set to `'from_external'`

**Impact:** 
- Cannot track which inbox items came from Apple Reminders
- Cannot prevent duplicate imports on subsequent syncs
- Read-only enforcement for reminders is not possible

**This is a BLOCKER** if reminders sync is part of MVP scope.

**Fix:**
```python
imported_item = await self.inbox_repo.create_item(
    text=reminder["title"],
    source="apple_reminders",
)
await self.inbox_repo.update_item(
    imported_item.id,
    external_id=reminder.get("uid"),
    sync_status='synced',
    last_sync_at=datetime.now(),
    sync_direction='from_external',
)
```

---

## Must-Document Truths

1. **Orchestration steps exist but not wired** → Update MVP doc
2. **No real iCloud E2E test** → Add to follow-up tasks
3. **Duplicate detection is simple** → Document as known limitation
4. **SHA256 credential encryption** → Document as acceptable for MVP
5. **`sync_direction` enum mismatch** → Document as technical debt

---

## High-Value Follow-Ups (Post-Commit)

1. **Fix `duration_seconds` population** (5 min) - DO NOW
2. **Fix reminders sync metadata** (10 min) - DO NOW if reminders in scope
3. **Wire orchestration steps** (1-2 hours)
4. **Manual iCloud smoke test** (30 min)
5. **Unify `sync_direction` enums** (1 hour)

---

## Final Recommendation

**Before commit:**
1. ✅ Fix `duration_seconds` in calendar sync (line 324)
2. ✅ Fix `duration_seconds` in reminders sync (line 466)
3. ⚠️ Fix reminders sync metadata (line ~455) - **BLOCKER if reminders in MVP scope**
4. ✅ Update STAGE10_IOS_ECOSYSTEM_BRIDGE_MVP.md (orchestration clarification)
5. ✅ Create follow-up tasks for the 5 must-document truths

**After commit:**
- Wire orchestration steps
- Manual iCloud smoke test
- Technical debt cleanup

---

**Critic Sign-Off:** ✅ APPROVED (with 2-3 quick fixes before commit)
