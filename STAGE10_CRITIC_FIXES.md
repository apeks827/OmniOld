# Stage 10 Critic Fixes - Implementation Report

**Date:** 2025-03-27  
**Developer:** Subagent (developer role)  
**Status:** ✅ Complete, tested, ready for commit

---

## Summary

Fixed two high-value gaps identified by critic in Stage 10 MVP:

1. **Reminders import missing sync metadata** - now persists full sync identity
2. **duration_seconds not persisted to sync_history** - now stored for observability

---

## Gap 1: Reminders Import Sync Metadata

### Problem
- Reminders imported with only `text` + `source="apple_reminders"`
- Missing: `external_id`, `sync_status`, `last_sync_at`, `sync_direction`
- Impact: no per-item sync identity, weak duplicate detection, docs promised more than delivered

### Solution
**Files changed:**
- `opti/domains/sync/service.py` (sync_reminders method)
- `opti/domains/inbox/repository.py` (create_item signature)

**Changes:**
1. Extended `InboxRepository.create_item()` to accept sync metadata parameters:
   - `external_id: Optional[str] = None`
   - `sync_status: str = 'not_synced'`
   - `last_sync_at: Optional[datetime] = None`
   - `sync_direction: str = 'from_external'`

2. Updated `sync_reminders()` to persist full metadata:
   ```python
   await self.inbox_repo.create_item(
       text=reminder["title"],
       source="apple_reminders",
       external_id=reminder.get("uid"),
       sync_status='synced',
       last_sync_at=datetime.now(),
       sync_direction='from_external',
   )
   ```

3. Improved duplicate detection:
   - Primary: check `external_id` match (strong identity)
   - Fallback: check title match for legacy rows without `external_id`
   - Allows same title with different `external_id` (correct behavior)

4. Removed unused `inbox_service = InboxService(...)` instantiation

---

## Gap 2: duration_seconds Not Persisted

### Problem
- `duration_seconds` calculated but only returned in API response
- Not stored in `sync_history` table
- Impact: weak observability, can't compute `avg_duration_seconds` stats from DB

### Solution
**Files changed:**
- `opti/domains/sync/repository.py` (update_history method)
- `opti/domains/sync/service.py` (sync_calendar, sync_reminders methods)

**Changes:**
1. Extended `SyncRepository.update_history()` signature:
   ```python
   async def update_history(
       self,
       history_id: str,
       status: Optional[SyncHistoryStatus] = None,
       result_data: Optional[str] = None,
       details_data: Optional[str] = None,
       error_code: Optional[str] = None,
       error_message: Optional[str] = None,
       duration_seconds: Optional[int] = None,  # NEW
   ) -> SyncHistory:
   ```

2. Updated both `sync_calendar()` and `sync_reminders()` success paths:
   ```python
   await self.sync_repo.update_history(
       history.id,
       status=SyncHistoryStatus.SUCCESS,
       duration_seconds=duration,  # NOW PERSISTED
       result_data=json.dumps({...}),
   )
   ```

3. Updated both failure paths to persist duration:
   ```python
   await self.sync_repo.update_history(
       history.id,
       status=SyncHistoryStatus.FAILED,
       error_code="sync_failed",
       error_message=str(e),
       duration_seconds=duration,  # NOW PERSISTED
   )
   ```

**Note:** The `sync_history` table already had the `duration_seconds INTEGER` column from migration `0021_create_sync_history.sql`. No schema change needed.

---

## Test Coverage

### New Tests Added
**File:** `tests/integration/test_sync_integration.py`

1. **test_sync_reminders_imports_incomplete_reminders** (enhanced)
   - Verifies `external_id`, `sync_status`, `last_sync_at`, `sync_direction` persisted
   - Checks `source="apple_reminders"`

2. **test_sync_reminders_allows_same_title_with_different_external_ids** (new)
   - Verifies duplicate detection uses `external_id`, not title-only
   - Confirms two reminders with same title but different UIDs both import

3. **test_sync_reminders_skips_existing_external_id_even_if_title_matches** (new)
   - Verifies idempotency keyed by `external_id`
   - Confirms same UID skipped, different UID imported

4. **test_sync_reminders_is_idempotent** (enhanced)
   - Verifies sync metadata persisted after first import
   - Confirms second sync skips based on `external_id`

5. **test_sync_history_tracking** (enhanced)
   - Verifies `duration_seconds` persisted to DB
   - Checks value is non-null and >= 0

6. **test_sync_history_persists_duration_for_reminders** (new)
   - Verifies reminders sync also persists duration
   - Confirms DB value matches API response value

### Test Results
```
13 passed, 9 warnings in 8.77s
```

All existing tests remain green. New assertions explicitly cover both critic findings.

---

## Files Changed

1. **opti/domains/sync/service.py**
   - Updated `sync_reminders()`: persist full sync metadata
   - Updated `sync_calendar()`: persist `duration_seconds` on success/failure
   - Updated `sync_reminders()`: persist `duration_seconds` on success/failure
   - Removed unused `inbox_service` instantiation

2. **opti/domains/inbox/repository.py**
   - Extended `create_item()` signature with sync metadata parameters
   - Updated INSERT to use provided values instead of hardcoded defaults

3. **opti/domains/sync/repository.py**
   - Extended `update_history()` signature with `duration_seconds` parameter
   - Added `duration_seconds` to UPDATE statement

4. **tests/integration/test_sync_integration.py**
   - Enhanced 2 existing tests with sync metadata assertions
   - Added 4 new tests for external_id-based deduplication and duration persistence

---

## Validation

### Reminders Metadata Verification
✅ `external_id` persisted from Apple reminder UID  
✅ `sync_status='synced'` set on import  
✅ `last_sync_at` set to current timestamp  
✅ `sync_direction='from_external'` set  
✅ Duplicate detection uses `external_id` (primary)  
✅ Fallback title-based check for legacy rows  
✅ Same title + different UID = both import (correct)  
✅ Same UID = skip (idempotent)

### Duration Persistence Verification
✅ `duration_seconds` column exists in schema (migration 0021)  
✅ `update_history()` accepts and persists `duration_seconds`  
✅ Calendar sync success path persists duration  
✅ Calendar sync failure path persists duration  
✅ Reminders sync success path persists duration  
✅ Reminders sync failure path persists duration  
✅ DB value matches API response value  
✅ Stats queries can now compute `avg_duration_seconds`

---

## Caveats

1. **Backward compatibility:** Legacy inbox items without `external_id` will continue to work. Fallback duplicate check by title still exists for them.

2. **Migration not needed:** The `sync_history.duration_seconds` column already existed. Only the application code needed updating.

3. **No commit performed:** As instructed, changes are staged but not committed.

---

## Next Steps

Ready for:
- Code review
- Commit with message referencing Stage 10 critic findings
- Deployment

No further action required from developer role.
