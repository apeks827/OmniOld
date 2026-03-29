# Stage 13 Phase 1: DayContext Honesty Cleanup

**Date:** 2026-03-28  
**Status:** ✅ COMPLETE

## Summary

Cleaned up generation context to ensure all DayContext fields passed to LLM are truthful or omitted, and eliminated contradictory workload signals.

## Changes Applied

### 1. Removed `high_priority_pending_count` from generation context

**File:** `opti/domains/suggestions/service.py`

**Reason:** `_assemble_day_context_for_generation()` reconstructs Task objects from limited evidence with hardcoded `priority=TaskPriority.MEDIUM`, making `high_priority_pending_count` always 0 in generation context. This is dishonest data.

**Action:** Omitted field from `enriched_evidence["day_context"]` dict with inline comment explaining why.

### 2. Eliminated dual workload signals in generation context

**File:** `opti/domains/suggestions/service.py`

**Problem:** Both `metrics["workload_ratio"]` (legacy heuristic) and `day_context.workload_ratio` (overlap-safe) could be present simultaneously, creating contradictory signals.

**Action:** When `day_context` exists, remove `metrics["workload_ratio"]` from prompt payload via `prompt_metrics.pop("workload_ratio", None)`. Generation context now uses one authoritative workload signal: the overlap-safe DayContext value.

**Note:** Legacy `metrics.workload_ratio` is still computed and kept for deterministic fallback path, which does not use DayContext.

### 3. Added focused unit test

**File:** `tests/unit/test_stage13_phase1_generation_context.py`

**Purpose:** Lock the prompt-context contract. Verifies:
- `metrics["workload_ratio"]` is removed from prompt when DayContext exists
- `day_context.workload_ratio` is present and uses overlap-safe value
- `high_priority_pending_count` is omitted from `day_context` dict

## Verification Results

### Syntax Check
```
✅ uv run python -m py_compile opti/domains/suggestions/service.py
```

### Unit Tests
```
✅ 15/15 passed: tests/unit/test_stage13_phase1_day_context.py
✅ 1/1 passed: tests/unit/test_stage13_phase1_generation_context.py
```

### Integration Tests
```
✅ 11/11 passed: tests/integration/test_stage12_phase1_dedup.py
```

### Aggregate Test Run
```
✅ 27/27 passed (Stage 13 Phase 1 + generation context + Stage 12 Phase 1 dedup)
```

### Lint Check
```
⚠️ ruff check: 49 non-blocking issues remain
   - E402: import placement (due to logger/lock setup before domain imports)
   - E501: line length in prompt strings and Russian text
   - W293: trailing whitespace in docstrings
   
   72 auto-fixable issues were fixed (import sorting, trailing whitespace).
   Remaining issues are acceptable for this bounded cleanup.
```

## Contract Honesty Status

### Before Cleanup
- ❌ `high_priority_pending_count` in generation context was always 0 (dishonest)
- ❌ Two contradictory `workload_ratio` values could coexist in prompt

### After Cleanup
- ✅ `high_priority_pending_count` omitted (honest: we don't have truthful data)
- ✅ One authoritative `workload_ratio` in generation context (DayContext overlap-safe value)
- ✅ Legacy `metrics.workload_ratio` preserved for deterministic fallback only

## Phase 2 Readiness

✅ **Phase 2 can now build on truthful DayContext propagation.**

All DayContext fields in generation context are either:
1. Truthfully sourced from overlap-safe computation, or
2. Omitted because we cannot source them truthfully in the current bounded scope.

No contradictory workload signals remain in LLM prompt context.
