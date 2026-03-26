# QA Report: Force-Enrich Failure Semantics Verification

**Date:** 2026-03-26  
**QA Engineer:** Subagent (qa-engineer role)  
**Test Scope:** Force-enrich error handling when LLM fails/unavailable  
**Repository:** `/home/claw/.openclaw/workspace/opti`

---

## Executive Summary

**FAIL** - Force-enrich failure semantics are **NOT** working as specified due to a critical bug in the service layer.

### Critical Bug Found

**Location:** `opti/domains/inbox/service.py:129`

**Issue:** AttributeError when checking LLM result type
```python
# Current (broken):
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"
# Error: 'dict' object has no attribute 'model'

# Should be:
is_llm_result = enriched_draft.metadata.get("model") != "deterministic-fallback"
```

**Impact:** 
- Force-enrich crashes with 500 error instead of returning proper validation error
- Original draft state is NOT preserved (item goes to `failed` status)
- Bulk force-enrich reports internal errors instead of honest LLM failure messages

---

## Test Results

### Test Environment
- **Method:** pytest with mocked LLM failure (via `PYTEST_CURRENT_TEST` env var)
- **LLM Simulation:** LLM service returns `None` when `PYTEST_CURRENT_TEST` is set, triggering deterministic fallback
- **Test Suite:** `tests/integration/test_force_enrich_strict_semantics.py`

### Test Case 1: Single Force-Enrich Error Handling
**Status:** ❌ **FAIL**

**Expected Behavior:**
- Endpoint returns 4xx or 5xx with clear error message mentioning LLM failure
- Original draft is preserved byte-for-byte
- Item status remains in original state (not marked as `failed`)

**Actual Behavior:**
```
ERROR opti.domains.inbox.service:service.py:251 Error enriching item <id>: 'dict' object has no attribute 'model'
Traceback (most recent call last):
  File "/home/claw/.openclaw/workspace/opti/opti/domains/inbox/service.py", line 129, in _run_enrichment
    is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"
                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'dict' object has no attribute 'model'
```

**Result:**
- ✅ Returns 500 error (but for wrong reason - AttributeError, not ValidationError)
- ❌ Item marked as `failed` status (should preserve original `captured` status)
- ❌ No clear error message about LLM unavailability
- ❌ Draft preservation untested due to crash

---

### Test Case 2: Draft Preservation on Failure
**Status:** ❌ **FAIL** (blocked by Test Case 1 bug)

**Expected Behavior:**
- When force-enrich fails, original `task_draft_json` is preserved exactly
- No fallback draft is written

**Actual Behavior:**
- Cannot verify due to AttributeError crash
- Item goes to `failed` status instead of preserving original state

---

### Test Case 3: Bulk Force-Enrich Honest Failure Reporting
**Status:** ❌ **FAIL**

**Expected Behavior:**
```json
{
  "enriched": [],
  "failed": [
    {"id": "item1", "error": "Force re-enrich requires LLM output, but LLM failed..."},
    {"id": "item2", "error": "Force re-enrich requires LLM output, but LLM failed..."}
  ],
  "summary": {
    "total": 2,
    "succeeded": 0,
    "failed": 2
  }
}
```

**Actual Behavior:**
```json
{
  "enriched": [],
  "failed": [
    {"id": "item1", "error": "'dict' object has no attribute 'model'"},
    {"id": "item2", "error": "'dict' object has no attribute 'model'"}
  ],
  "summary": {
    "total": 2,
    "succeeded": 0,
    "failed": 2
  }
}
```

**Result:**
- ✅ Both items go to `failed[]` (correct structure)
- ✅ Neither item goes to `enriched[]`
- ✅ Summary shows `succeeded: 0, failed: 2`
- ❌ Error messages are internal AttributeError, not user-facing LLM failure messages
- ❌ Items marked as `failed` status instead of preserving original state

---

### Test Case 4: Normal Enrich vs Force-Enrich Difference
**Status:** ⚠️ **PARTIAL FAIL**

**Expected Behavior:**
- Normal enrich: succeeds with fallback when LLM unavailable
- Force-enrich: fails and preserves original state

**Actual Behavior:**
- Normal enrich: ❌ Also crashes with same AttributeError
- Force-enrich: ❌ Crashes with AttributeError

**Note:** Both code paths hit the same bug, so neither works correctly.

---

## Root Cause Analysis

### The Bug

In `opti/domains/inbox/service.py`, line 129:

```python
enriched_draft = EnrichedTaskDraft.model_validate(enriched_draft_dict)

# Check if this is actually LLM output or fallback
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"  # ❌ BUG HERE
```

**Problem:** `EnrichedTaskDraft.metadata` is defined as `Dict` in the schema:

```python
# From opti/domains/inbox/schemas.py
class EnrichedTaskDraft(BaseModel):
    version: str = Field(default="1.1", ...)
    task: TaskDraft
    confidence: Confidence
    metadata: Dict = Field(default_factory=dict, ...)  # ← This is a dict, not a model
```

When Pydantic validates `enriched_draft_dict`, it keeps `metadata` as a plain `dict`, not a nested model. Therefore, accessing `.model` as an attribute fails.

### Why Tests Didn't Catch This Earlier

The bug only manifests when:
1. LLM returns a result (real or fallback)
2. Code tries to check if it's a fallback result

In normal operation with a working LLM, this code path is hit, but the bug was likely introduced recently or never properly tested with LLM failure scenarios.

---

## Fix Required

### File: `opti/domains/inbox/service.py`

**Line 129:** Change from:
```python
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"
```

To:
```python
is_llm_result = enriched_draft.metadata.get("model") != "deterministic-fallback"
```

**Line 176 (similar issue in normal enrich path):** Change from:
```python
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"
```

To:
```python
is_llm_result = enriched_draft.metadata.get("model") != "deterministic-fallback"
```

**Line 211 (similar issue in force_enrich_item):** Change from:
```python
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"
```

To:
```python
is_llm_result = enriched_draft.metadata.get("model") != "deterministic-fallback"
```

---

## Verification Plan (After Fix)

1. Re-run `pytest tests/integration/test_force_enrich_strict_semantics.py -v`
2. Verify all 4 test cases pass
3. Manually test with real backend:
   - Set invalid `OPENAI_API_KEY`
   - Call `POST /api/v1/inbox/{id}/force-enrich`
   - Verify 400/500 with clear error message
   - Verify original draft preserved
4. Test bulk force-enrich with 2 items under same condition
5. Restore valid API key and verify normal operation

---

## Conclusion

**Current Status:** Force-enrich failure semantics are **BROKEN** due to AttributeError bug.

**Severity:** **HIGH** - Core contract violation. Force-enrich is supposed to fail gracefully when LLM unavailable, but instead crashes with internal error.

**Recommendation:** Apply fix immediately and re-run full test suite.

---

## Appendix: Test Execution Log

```
$ cd /home/claw/.openclaw/workspace/opti && source .venv/bin/activate && pytest tests/integration/test_force_enrich_strict_semantics.py -v

test_normal_enrich_allows_deterministic_fallback FAILED
test_force_enrich_fails_when_llm_unavailable FAILED  
test_force_enrich_preserves_existing_enriched_state FAILED
test_bulk_force_enrich_reports_partial_failures_honestly PASSED (structure correct, but error messages wrong)
test_force_enrich_vs_normal_enrich_difference FAILED

ERROR opti.domains.inbox.service:service.py:251 Error enriching item: 'dict' object has no attribute 'model'
AttributeError: 'dict' object has no attribute 'model'
```

All failures trace back to the same root cause: `enriched_draft.metadata.model` attribute access on a dict.
