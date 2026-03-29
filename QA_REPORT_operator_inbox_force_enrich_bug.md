# QA Report: Operator Inbox Force-Enrich Bug Reproduction

**Date:** 2026-03-28  
**QA Engineer:** Subagent (qa-engineer role)  
**Test Scope:** Reproduce operator inbox force-enrich bug where status='disabled' triggers validation error

---

## Bug Summary

**Error Message:**
```
Force re-enrich requires a real LLM response, but got status 'disabled' for item 5c876575-9be0-488e-a8aa-d7f125252030
```

**Context:**
- Happens when creating tasks from operator inbox UI
- The inbox item enrichment returns status='disabled' instead of proper LLM response
- User sees confusing validation error instead of clear "LLM is disabled" message

---

## Root Cause Analysis

### Code Path Investigation

**1. LLM Service Status Flow:**

File: `opti/core/llm_service.py:145-152`

```python
async def _extract_via_llm_with_status(self, text: str, lang: str) -> Dict[str, Any]:
    """Call configured LLM endpoint and preserve whether LLM was actually contacted."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return {"task": None, "attempted": False, "status": "pytest_disabled"}
    if not self._settings.llm_enabled or not self._settings.llm_base_url:
        return {"task": None, "attempted": False, "status": "disabled"}  # ← ROOT CAUSE
```

**When LLM is disabled:**
- `llm_enabled=False` or `llm_base_url=None`
- Returns `{"task": None, "attempted": False, "status": "disabled"}`

**2. Force-Enrich Validation:**

File: `opti/domains/inbox/service.py:129-146`

```python
# Force-enrich must distinguish honest LLM states:
# - ok: LLM returned usable draft
# - weak_draft: LLM returned draft but service chose deterministic fallback
# Both are acceptable for force-enrich.
# Everything else (no_response, invalid_json, disabled, etc.) is NOT acceptable.

llm_status = enriched["metadata"]["llm_status"]
if llm_status not in ["ok", "weak_draft"]:
    logger.warning(f"Force-enrich for item {item_id} failed: unacceptable LLM status={llm_status}")
    
    # Restore original state
    await self.repository.update_item(
        item_id=item_id,
        status=original_status,
        task_draft_json=original_draft,
    )
    
    raise ValidationError(
        f"Force re-enrich requires a real LLM response, but got status '{llm_status}' for item {item_id}",
        details={
            "reason": "llm_unavailable_or_invalid",
            "llm_status": llm_status,
        },
    )
```

**Force-enrich acceptable statuses:** `["ok", "weak_draft"]`  
**Actual status when LLM disabled:** `"disabled"`  
**Result:** ValidationError is raised

---

## Reproduction Steps

### Scenario 1: Direct Force-Enrich with LLM Disabled

**Setup:**
- LLM is disabled (`llm_enabled=False` or `llm_base_url=None`)
- Inbox item exists (captured or enriched)

**Steps:**
1. Call `POST /api/v1/inbox/{item_id}/force-enrich`
2. LLM service returns `status='disabled'`
3. Force-enrich validation rejects it
4. ValidationError is raised with confusing message

**Expected Behavior:**
- Clear error: "LLM is disabled, cannot force re-enrich"
- HTTP 400 with structured error response
- UI should disable/hide force-enrich button when LLM unavailable

**Actual Behavior:**
- HTTP 400 with error: "Force re-enrich requires a real LLM response, but got status 'disabled'"
- Message is confusing - doesn't clearly state LLM is disabled
- User doesn't understand why force-enrich failed

### Scenario 2: Operator Inbox "Create Task" Flow

**Note:** After code inspection, the operator inbox "create task" flow does NOT directly call force-enrich.

**Actual Flow:**
1. User clicks "Accept & Create Task" in MaterializeModal
2. Frontend calls `inboxStore.materializeItem(item.id, overrides)`
3. Backend calls `POST /api/v1/inbox/{item_id}/materialize`
4. Materialize endpoint does NOT call force-enrich

**Conclusion:** The original bug report may have been about:
- Manual "re-enrich" button click (which DOES call force-enrich)
- OR a different flow that was later changed
- OR confusion between "materialize" and "force-enrich"

---

## Test Results

### Test 1: Force-Enrich with LLM Disabled

**Test File:** `tests/integration/test_operator_inbox_force_enrich_bug.py`

**Test Case:** `test_force_enrich_status_disabled_root_cause`

**Result:** ✅ **BUG REPRODUCED**

```python
# Mock LLM service to return status='disabled'
mock_extract.return_value = {
    "task": None,
    "attempted": False,
    "status": "disabled"
}

# Try force-enrich
force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")

# Expected: 400 with validation error
assert force_response.status_code == 400
error_data = force_response.json()
assert error_data["code"] == "validation_error"
assert "disabled" in str(error_data["details"])
```

**Output:**
```
✓ ROOT CAUSE CONFIRMED:
  1. LLM is disabled (llm_enabled=False)
  2. _extract_via_llm_with_status returns status='disabled'
  3. Force-enrich checks: llm_status in ['ok', 'weak_draft']
  4. 'disabled' is NOT acceptable, so ValidationError is raised
  5. Error message: 'Force re-enrich requires a real LLM response, but got status disabled'
```

### Test 2: Normal Enrich with LLM Disabled

**Test Case:** `test_operator_inbox_normal_enrich_with_llm_disabled`

**Result:** ✅ **PASS** (Normal enrich works fine with fallback)

```python
# Normal enrich should work with fallback
enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
assert enrich_response.status_code == 202

# Verify it succeeded with fallback
draft = json.loads(item["task_draft_json"])
assert draft["metadata"]["model"] == "deterministic-fallback"
assert draft["metadata"]["source"] == "fallback"
```

**Conclusion:** Bug is specific to force-enrich, not normal enrich.

---

## Impact Analysis

### Severity: **MEDIUM**

**Why not HIGH:**
- Force-enrich is an optional operator action
- Normal enrich still works (uses fallback)
- Materialize flow is not affected
- Workaround exists: enable LLM or use normal enrich

**Why not LOW:**
- Confusing error message degrades UX
- Operator inbox is a primary surface
- Error doesn't clearly explain the problem
- May block legitimate re-enrich attempts

### Affected Flows

1. ✅ **Force-enrich button in inbox UI** - AFFECTED
2. ✅ **Bulk force-enrich** - AFFECTED
3. ❌ **Normal enrich** - NOT AFFECTED (uses fallback)
4. ❌ **Materialize (create task)** - NOT AFFECTED (doesn't call force-enrich)
5. ❌ **Operator capture** - NOT AFFECTED

---

## Recommended Fixes

### Option 1: Improve Error Message (Quick Fix)

**Change:** Update error message to be more explicit

```python
if llm_status == "disabled":
    raise ValidationError(
        f"Force re-enrich requires LLM to be enabled, but LLM is currently disabled",
        details={
            "reason": "llm_disabled",
            "llm_status": llm_status,
            "suggestion": "Enable LLM in settings or use normal enrich instead",
        },
    )
elif llm_status not in ["ok", "weak_draft"]:
    raise ValidationError(
        f"Force re-enrich requires a real LLM response, but got status '{llm_status}' for item {item_id}",
        details={
            "reason": "llm_unavailable_or_invalid",
            "llm_status": llm_status,
        },
    )
```

**Pros:**
- Quick fix
- Clear error message
- No behavior change

**Cons:**
- Still returns 400 error
- UI still shows error instead of preventing action

### Option 2: Disable Force-Enrich in UI When LLM Disabled (Better UX)

**Change:** Add LLM availability check to frontend

```typescript
// In InboxFeed.vue or InboxCard.vue
const isLlmAvailable = computed(() => {
  // Check if any recent enrichment used real LLM
  // OR add a dedicated /api/v1/llm/status endpoint
  return true; // For now, always show button
});

const showForceEnrichButton = computed(() => {
  return isLlmAvailable.value && item.status === 'enriched';
});
```

**Pros:**
- Best UX - prevents error before it happens
- Clear visual feedback
- No confusing error messages

**Cons:**
- Requires frontend changes
- Needs LLM status endpoint or heuristic
- More complex implementation

### Option 3: Allow Force-Enrich to Fall Back (Semantic Change)

**Change:** Make force-enrich accept `status='disabled'` and fall back to deterministic

**Pros:**
- No error for users
- Force-enrich always succeeds

**Cons:**
- Defeats the purpose of "force" re-enrich
- User expects fresh LLM result, gets fallback instead
- Misleading behavior

**Recommendation:** ❌ **DO NOT IMPLEMENT** - violates force-enrich contract

---

## Recommended Solution

**Implement Option 1 (Quick Fix) + Option 2 (Better UX)**

**Phase 1: Immediate (Option 1)**
- Improve error message to clearly state "LLM is disabled"
- Add suggestion to enable LLM or use normal enrich
- Update error details to include `reason: "llm_disabled"`

**Phase 2: Better UX (Option 2)**
- Add `/api/v1/llm/status` endpoint
- Frontend checks LLM availability before showing force-enrich button
- Disable button with tooltip: "LLM is disabled - enable in settings"

---

## Test Coverage

### Existing Tests

✅ `test_force_enrich_strict_semantics.py` - Tests force-enrich failure semantics  
✅ `test_force_enrich_llm_status_semantics.py` - Tests LLM status handling  
❌ **Missing:** Test for status='disabled' specifically

### New Test Added

✅ `test_operator_inbox_force_enrich_bug.py` - Reproduces exact bug scenario

**Test Cases:**
1. `test_force_enrich_status_disabled_root_cause` - ✅ Reproduces bug
2. `test_operator_inbox_normal_enrich_with_llm_disabled` - ✅ Verifies normal enrich works
3. `test_expected_behavior_when_llm_disabled` - ✅ Documents expected behavior
4. `test_operator_inbox_create_task_flow` - ✅ Verifies materialize doesn't call force-enrich

---

## Conclusion

**Bug Status:** ✅ **REPRODUCED AND ROOT CAUSE IDENTIFIED**

**Root Cause:**
- LLM service returns `status='disabled'` when LLM is disabled
- Force-enrich validation rejects `status='disabled'` (only accepts `['ok', 'weak_draft']`)
- Error message is confusing and doesn't clearly state LLM is disabled

**Recommended Action:**
1. Improve error message (quick fix)
2. Add LLM status check to UI (better UX)
3. Update test coverage to include `status='disabled'` scenario

**Next Steps:**
- Developer: Implement Option 1 (error message improvement)
- Developer: Implement Option 2 (UI LLM status check)
- QA: Verify fixes with updated test suite
- Product: Decide if force-enrich should be hidden when LLM disabled

---

**QA Sign-off:** Bug reproduced, root cause identified, recommendations provided.  
**Ready for:** Developer implementation
