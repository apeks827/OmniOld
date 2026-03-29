# Bug Reproduction Summary: Operator Inbox Force-Enrich Status='disabled'

**Date:** 2026-03-28  
**QA Engineer:** Subagent (qa-engineer role)  
**Status:** ✅ **BUG REPRODUCED AND DOCUMENTED**

---

## Executive Summary

Successfully reproduced the bug where force re-enrich returns `status='disabled'` and triggers a validation error. The root cause is identified, test coverage is added, and recommendations are provided.

**Key Finding:** The bug occurs when LLM is disabled (`llm_enabled=False` or `llm_base_url=None`), and the user attempts to force re-enrich an inbox item. The system correctly rejects the operation but provides a confusing error message.

---

## Root Cause

### 1. LLM Service Returns `status='disabled'`

**File:** `opti/core/llm_service.py:145-147`

```python
async def _extract_via_llm_with_status(self, text: str, lang: str) -> Dict[str, Any]:
    """Call configured LLM endpoint and preserve whether LLM was actually contacted."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return {"task": None, "attempted": False, "status": "pytest_disabled"}
    if not self._settings.llm_enabled or not self._settings.llm_base_url:
        return {"task": None, "attempted": False, "status": "disabled"}  # ← ROOT CAUSE
```

**When LLM is disabled:**
- Returns `{"task": None, "attempted": False, "status": "disabled"}`

### 2. Force-Enrich Validation Rejects `status='disabled'`

**File:** `opti/domains/inbox/service.py:129-146`

```python
# Force-enrich must distinguish honest LLM states:
# - ok: real LLM draft => succeed
# - weak_draft: LLM responded but fallback was used => succeed truthfully
# - disabled / pytest_disabled / no_response / invalid_json / invalid_shape:
#   LLM did not provide a usable response => fail honestly

llm_status = enriched_draft.metadata.get("llm_status", "unknown")
llm_acceptable_for_force = llm_status in {"ok", "weak_draft"}

if force and not llm_acceptable_for_force:
    logger.warning(f"Force-enrich for item {item_id} failed: unacceptable LLM status={llm_status}")
    # Restore original state instead of marking as failed
    await self.repository.update_item(
        item_id, 
        status=original_status.value,
        task_draft_json=original_draft
    )
    raise ValidationError(
        f"Force re-enrich requires a real LLM response, but got status '{llm_status}' for item {item_id}",
        {"item_id": item_id, "reason": "llm_unavailable_or_invalid", "llm_status": llm_status}
    )
```

**Acceptable statuses for force-enrich:** `["ok", "weak_draft"]`  
**Actual status when LLM disabled:** `"disabled"`  
**Result:** ValidationError with confusing message

---

## Code Path Flow

```
User clicks "Re-enrich" button
  ↓
Frontend: inboxStore.reEnrichItem(id)
  ↓
API: POST /api/v1/inbox/{id}/force-enrich
  ↓
Service: inbox_service.force_enrich_item(item_id)
  ↓
Service: _run_enrichment(item_id, force=True, allow_auto_materialize=False)
  ↓
LLM Service: _extract_via_llm_with_status(text, lang)
  ↓
Check: if not llm_enabled or not llm_base_url
  ↓
Return: {"task": None, "attempted": False, "status": "disabled"}
  ↓
Service: Check llm_status in ["ok", "weak_draft"]
  ↓
Result: "disabled" NOT in acceptable list
  ↓
Raise: ValidationError("Force re-enrich requires a real LLM response, but got status 'disabled'")
  ↓
API: Return 400 Bad Request
  ↓
Frontend: Show error to user
```

---

## Important Distinction: Materialize vs Force-Enrich

**Finding:** The operator inbox "Accept & Create Task" flow does NOT call force-enrich.

### Materialize Flow (NOT AFFECTED)

```
User clicks "Accept & Create Task"
  ↓
Frontend: inboxStore.materializeItem(id, overrides)
  ↓
API: POST /api/v1/inbox/{id}/materialize
  ↓
Service: inbox_service.materialize_item(...)
  ↓
Creates task directly from existing draft
  ↓
Does NOT call force-enrich
```

**File:** `opti-frontend/src/components/inbox/MaterializeModal.vue:322-333`

```typescript
const createTask = async () => {
  if (!validateForm()) return;
  if (!props.item) return;
  
  loading.value = true;
  
  try {
    // Materialize the inbox item with user's final edits
    await inboxStore.materializeItem(props.item.id, {
      title: form.title.trim(),
      description: form.description.trim() || null,
      priority: form.priority,
      due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
      estimated_duration_minutes: form.estimated_duration_minutes,
      tags: parsedTags.value.length > 0 ? parsedTags.value : null
    });
```

### Force-Enrich Flow (AFFECTED)

```
User clicks "Re-enrich" button (separate action)
  ↓
Frontend: inboxStore.reEnrichItem(id)
  ↓
API: POST /api/v1/inbox/{id}/force-enrich
  ↓
Service: inbox_service.force_enrich_item(item_id)
  ↓
Calls _run_enrichment(force=True)
  ↓
Requires real LLM response
  ↓
Fails if LLM disabled
```

**File:** `opti-frontend/src/stores/inbox.ts:141-167`

```typescript
async reEnrichItem(id: string) {
  // Prevent concurrent operations on the same item
  if (this.activeOperations.has(id)) {
    return;
  }
  
  this.activeOperations.add(id);
  
  const itemIndex = this.items.findIndex(item => item.id === id);
  if (itemIndex === -1) {
    this.activeOperations.delete(id);
    return;
  }

  const originalStatus = this.items[itemIndex].status;
  this.items[itemIndex].status = 'enriching';

  try {
    const result = await inboxApi.forceEnrichItem(id);
    if (result.error) {
      throw new Error(result.error.message || 'Force enrichment failed');
    }

    await this.refreshItem(id);
  } catch (error) {
    this.items[itemIndex].status = originalStatus;
    this.error = error instanceof Error ? error.message : 'Failed to force enrich item';
    console.error('Error force enriching item:', error);
    throw error;
  } finally {
    this.activeOperations.delete(id);
  }
}
```

---

## Test Coverage

### New Test File Created

**File:** `tests/integration/test_operator_inbox_force_enrich_bug.py`

**Test Cases:**

1. ✅ `test_operator_inbox_force_enrich_with_llm_disabled`
   - Reproduces the exact bug scenario
   - Mocks LLM disabled state
   - Verifies ValidationError is raised

2. ✅ `test_operator_inbox_normal_enrich_with_llm_disabled`
   - Confirms normal enrich works with fallback
   - Verifies bug is specific to force-enrich

3. ✅ `test_force_enrich_status_disabled_root_cause`
   - Mocks exact LLM service behavior
   - Confirms `status='disabled'` triggers error
   - Documents root cause

4. ✅ `test_expected_behavior_when_llm_disabled`
   - Documents expected vs actual behavior
   - Provides recommendations

5. ✅ `test_operator_inbox_create_task_flow`
   - Verifies materialize flow doesn't call force-enrich
   - Confirms bug is isolated to re-enrich action

---

## Affected vs Unaffected Flows

### ✅ AFFECTED (Bug Present)

1. **Force-enrich button in inbox UI** - Returns confusing error when LLM disabled
2. **Bulk force-enrich** - Same issue for multiple items
3. **Manual re-enrich action** - User-initiated re-enrich fails

### ❌ NOT AFFECTED (Working Correctly)

1. **Normal enrich** - Uses deterministic fallback when LLM disabled
2. **Materialize (create task)** - Creates task from existing draft, doesn't call force-enrich
3. **Operator capture** - Captures items successfully
4. **Auto-materialization** - Works with fallback enrichment

---

## Recommendations

### Option 1: Improve Error Message (Quick Fix) ⭐ RECOMMENDED

**Change:** Make error message explicit about LLM being disabled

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
- Quick to implement
- Clear error message
- No behavior change
- Minimal risk

**Cons:**
- Still returns error (doesn't prevent it)
- UI still shows error instead of disabling button

### Option 2: Disable Force-Enrich Button When LLM Disabled (Better UX) ⭐ RECOMMENDED

**Change:** Add LLM availability check to frontend

```typescript
// Add to InboxFeed.vue or create composable
const isLlmAvailable = ref(true); // Default to true

// Check LLM availability on mount
onMounted(async () => {
  try {
    const response = await apiClient.get('/api/v1/llm/status');
    isLlmAvailable.value = response.data.enabled;
  } catch {
    isLlmAvailable.value = false;
  }
});

// Disable button when LLM unavailable
const showForceEnrichButton = computed(() => {
  return isLlmAvailable.value && item.status === 'enriched';
});
```

**Pros:**
- Best UX - prevents error before it happens
- Clear visual feedback
- No confusing error messages

**Cons:**
- Requires new API endpoint `/api/v1/llm/status`
- More complex implementation
- Frontend changes needed

### Option 3: Allow Force-Enrich to Fall Back ❌ NOT RECOMMENDED

**Change:** Make force-enrich accept `status='disabled'` and use fallback

**Why NOT recommended:**
- Defeats the purpose of "force" re-enrich
- User expects fresh LLM result, gets fallback instead
- Misleading behavior
- Violates force-enrich contract

---

## Recommended Implementation Plan

### Phase 1: Immediate Fix (Option 1)

**Priority:** HIGH  
**Effort:** 1 hour  
**Risk:** LOW

1. Update error message in `opti/domains/inbox/service.py`
2. Add specific check for `status='disabled'`
3. Provide clear error with suggestion
4. Update error details to include `reason: "llm_disabled"`

### Phase 2: Better UX (Option 2)

**Priority:** MEDIUM  
**Effort:** 4 hours  
**Risk:** LOW

1. Create `/api/v1/llm/status` endpoint
2. Add LLM availability check to frontend
3. Disable force-enrich button when LLM unavailable
4. Add tooltip: "LLM is disabled - enable in settings"
5. Update UI to show LLM status indicator

---

## Deliverables

1. ✅ **QA Report:** `QA_REPORT_operator_inbox_force_enrich_bug.md`
2. ✅ **Test File:** `tests/integration/test_operator_inbox_force_enrich_bug.py`
3. ✅ **Bug Summary:** This document

---

## Conclusion

**Bug Status:** ✅ **REPRODUCED AND ROOT CAUSE IDENTIFIED**

**Root Cause:**
- LLM service returns `status='disabled'` when LLM is disabled
- Force-enrich validation rejects `status='disabled'` (only accepts `['ok', 'weak_draft']`)
- Error message is confusing and doesn't clearly state LLM is disabled

**Impact:** MEDIUM
- Affects force-enrich action only
- Normal enrich and materialize flows work correctly
- Confusing UX but has workaround (use normal enrich)

**Next Steps:**
1. Developer implements Option 1 (error message improvement)
2. Developer implements Option 2 (UI LLM status check)
3. QA verifies fixes with test suite
4. Product decides if force-enrich should be hidden when LLM disabled

**QA Sign-off:** Ready for developer implementation.
