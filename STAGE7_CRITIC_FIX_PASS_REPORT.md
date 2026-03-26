# Stage 7 Critic Fix Pass - Developer Report

## Summary

Completed PRE-COMMIT FIX PASS for Stage 7 Adaptive Suggestions after critic review.

**Verdict:** All three high-value critic issues have been fixed. Tests pass. Ready for QA re-check.

---

## Fixes Applied

### 1. Dashboard Truthfulness Fix ✅

**Problem:**
Dashboard widget showed "Just refreshed by orchestration" based only on recency (<5 min), even for manual generation.

**Fix:**
- `AdaptiveSuggestionsWidget.vue` now checks `dailyReview.orchestration_run_id` presence
- Orchestration-specific wording only appears when `orchestration_run_id != null`
- Manual refreshes use neutral wording: "Just refreshed" / "Только что обновлено"

**Files changed:**
- `opti-frontend/src/components/dashboard/AdaptiveSuggestionsWidget.vue`

**Result:**
Product copy is now truthful and does not falsely imply orchestration linkage.

---

### 2. Same-Date Generation Coordination ✅

**Problem:**
Concurrent generation requests for the same date could race through:
- load existing review
- delete pending candidates
- regenerate payload
- persist new candidates

This created risk of duplicate or corrupted pending candidate state.

**Fix:**
- Added in-process async lock keyed by `target_date` in `opti/domains/suggestions/service.py`
- `generate_for_review()` now runs under bounded same-date request coordination
- Solution is intentionally monolith/SQLite-appropriate (no distributed locking complexity)
- Lock implementation uses `asyncio.Lock` with dict-based per-date coordination

**Files changed:**
- `opti/domains/suggestions/service.py`

**Result:**
Same-date concurrent generation requests are serialized within the app process, preventing the known race during regeneration.

---

### 3. Atomic Persistence ✅

**Problem:**
Suggestion persistence could leave partially written state if a failure occurred mid-write.

**Fix:**
- `_persist_suggestions()` now wraps the full persistence flow in an explicit transaction
- Repository write helpers updated to support `commit=False` parameter
- Service layer controls single transaction boundary across:
  - review create/update
  - pending candidate deletion
  - new candidate creation
- Regeneration semantics preserved:
  - pending candidates are replaced
  - accepted/dismissed history is preserved

**Files changed:**
- `opti/domains/suggestions/service.py`
- `opti/domains/suggestions/repository.py`

**Result:**
Daily review update + pending-candidate replacement now commits atomically or rolls back as a unit.

---

## Product Direction Adjustment: In-Progress Behavior

**User clarification received:**
Long LLM processing is acceptable as long as the UI honestly shows that generation is still in progress. Do NOT optimize by forcing premature 3s fallback just to make requests fast.

**Action taken:**
- Removed aggressive 3-second `asyncio.wait_for(...)` timeout from `_try_llm_generation()`
- LLM generation now completes naturally when backend is functioning
- Fallback only occurs on genuine failure/invalid output
- Timing logs retained for diagnosis without turning them into aggressive fallback policy

**Files changed:**
- `opti/domains/suggestions/service.py` (reverted premature timeout)
- `docs/STAGE7_ADAPTIVE_SUGGESTIONS_CONSOLIDATION_IMPLEMENTATION.md` (updated with product direction)

**Product implication:**
If generation takes longer because the LLM is still working, the correct product response is to surface that generation is still in progress rather than pretending it failed quickly.

---

## Validation Added

**New test file:**
- `tests/integration/api/test_stage7_critic_fixes.py`

**Test coverage:**
1. `test_concurrent_generation_for_same_date_is_safe` - validates same-date coordination
2. `test_persistence_is_atomic_on_failure` - validates atomic transaction behavior
3. `test_regeneration_preserves_accepted_and_dismissed_candidates` - validates regeneration semantics
4. `test_orchestration_run_id_is_preserved_correctly` - validates truthful orchestration linkage

**All tests pass:**
```
tests/integration/api/test_stage7_critic_fixes.py::test_concurrent_generation_for_same_date_is_safe PASSED
tests/integration/api/test_stage7_critic_fixes.py::test_persistence_is_atomic_on_failure PASSED
tests/integration/api/test_stage7_critic_fixes.py::test_regeneration_preserves_accepted_and_dismissed_candidates PASSED
tests/integration/api/test_stage7_critic_fixes.py::test_orchestration_run_id_is_preserved_correctly PASSED
```

**Existing tests still pass:**
```
tests/integration/api/test_adaptive_suggestions_contract.py - 9 passed
```

**Frontend type-check:**
```
npm run type-check - PASSED
```

---

## Files Changed (Critic Fix Pass Only)

### Backend
- `opti/domains/suggestions/service.py` - added lock coordination, atomic persistence, removed aggressive timeout
- `opti/domains/suggestions/repository.py` - added `commit=False` support to write methods

### Frontend
- `opti-frontend/src/components/dashboard/AdaptiveSuggestionsWidget.vue` - truthful orchestration wording

### Tests
- `tests/integration/api/test_stage7_critic_fixes.py` - NEW

### Documentation
- `docs/STAGE7_ADAPTIVE_SUGGESTIONS_CONSOLIDATION_IMPLEMENTATION.md` - added critic fix pass section

---

## QA Re-Check Focus

QA should specifically verify:

### 1. Dashboard Copy Truthfulness
- **Manual generation** must NOT say "by orchestration"
- **Orchestration-linked generation** should say "by orchestration"
- Test by:
  - Manually triggering generation via UI
  - Checking dashboard widget wording within 5 minutes
  - Running orchestration and checking dashboard widget wording

### 2. Concurrent Same-Date Generation
- **Repeated fast refresh/generate actions** should not create duplicate pending candidates
- Test by:
  - Opening suggestions page
  - Clicking "Regenerate" multiple times rapidly
  - Verifying no duplicate candidates appear
  - Checking database for duplicate pending candidate IDs

### 3. Regeneration Semantics
- **Pending candidates are replaced**
- **Accepted/dismissed candidates remain in history**
- **No partially empty/corrupted review state** appears after regeneration
- Test by:
  - Generating suggestions
  - Accepting one candidate
  - Dismissing another candidate
  - Regenerating suggestions
  - Verifying accepted/dismissed candidates still exist
  - Verifying new pending candidates appear
  - Verifying no orphaned/corrupted state

---

## Scope Boundaries Maintained

This fix pass stayed within Stage 7 scope and did NOT introduce:
- ❌ Analytics/event systems
- ❌ New suggestion taxonomies
- ❌ Architectural redesign
- ❌ Distributed locking infrastructure
- ❌ Aggressive product-facing timeouts

---

## Ready for Commit

All critic-identified issues have been fixed.
All tests pass.
Product direction incorporated.
Documentation updated.

**Next step:** QA re-check, then commit.
