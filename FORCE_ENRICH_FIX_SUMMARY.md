# Force Re-Enrich Strict Semantics Fix

## Problem Statement

Force-enrich was silently accepting deterministic fallback and reporting success, which violated the explicit contract of "force re-enrich with AI".

**QA Findings:**
- Single force-enrich: item remained `metadata.model = deterministic-fallback`
- Bulk force-enrich: endpoint returned success for all items, but at least one item still ended as fallback
- Report: `/home/claw/.openclaw/workspace/opti/QA_REPORT_FORCE_REENRICH.md`

## Root Cause

The shared `_run_enrichment()` method treated normal enrich and force-enrich identically:
- Both allowed deterministic fallback when LLM failed
- Both reported success regardless of whether LLM actually ran
- No distinction between "LLM succeeded" vs "fallback was used"

## Solution

### 1. Split Enrichment Semantics

**Normal `/enrich`:**
- Allows deterministic fallback when LLM fails
- Reports success with `metadata.model = "deterministic-fallback"`
- Behavior unchanged

**Force `/force-enrich`:**
- Requires real LLM output
- Fails if LLM returns None, invalid output, or fallback
- Preserves original item state on failure (does not clobber with fallback)
- Raises `ValidationError` with clear reason

### 2. Implementation Changes

**File: `opti/domains/inbox/service.py`**

#### Added `force` parameter to `_run_enrichment()`:
```python
async def _run_enrichment(
    self,
    item_id: str,
    *,
    force: bool,
    allow_auto_materialize: bool,
) -> InboxItem:
```

#### Preserve original state for rollback:
```python
# Preserve original state for force-enrich rollback
original_status = item.status
original_draft = item.task_draft_json
```

#### Check if LLM actually succeeded:
```python
# Check if this is actually LLM output or fallback
is_llm_result = enriched_draft.metadata.model != "deterministic-fallback"

# Force-enrich semantic: MUST have real LLM result
if force and not is_llm_result:
    logger.warning(f"Force-enrich for item {item_id} failed: LLM returned fallback")
    # Restore original state instead of marking as failed
    await self.repository.update_item(
        item_id, 
        status=original_status.value,
        task_draft_json=original_draft
    )
    raise ValidationError(
        f"Force re-enrich requires LLM output, but LLM failed for item {item_id}",
        {"item_id": item_id, "reason": "llm_unavailable_or_invalid"}
    )
```

#### Handle LLM returning None:
```python
else:
    # LLM returned None
    if force:
        # Force-enrich: fail hard when LLM unavailable, restore original state
        logger.warning(f"Force-enrich for item {item_id} failed: LLM returned None")
        await self.repository.update_item(
            item_id, 
            status=original_status.value,
            task_draft_json=original_draft
        )
        raise ValidationError(
            f"Force re-enrich requires LLM output, but LLM returned None for item {item_id}",
            {"item_id": item_id, "reason": "llm_returned_none"}
        )
    
    # Normal enrich: fallback to deterministic
    logger.info(f"LLM enrichment failed for item {item_id}, using deterministic fallback.")
    # ... fallback logic ...
```

#### Handle validation errors:
```python
except PydanticValidationError as e:
    logger.warning(f"LLM output validation failed for item {item_id}: {e}")
    
    # Force-enrich: fail hard on validation failure, restore original state
    if force:
        await self.repository.update_item(
            item_id, 
            status=original_status.value,
            task_draft_json=original_draft
        )
        raise ValidationError(
            f"Force re-enrich requires valid LLM output, but validation failed for item {item_id}",
            {"item_id": item_id, "reason": "llm_output_invalid", "validation_error": str(e)}
        )
    
    # Normal enrich: fallback to deterministic on validation failure
    # ... fallback logic ...
```

### 3. Bulk Force-Enrich Honest Reporting

**File: `opti/domains/inbox/service.py`**

Updated `force_bulk_enrich()` to:
- Catch `ValidationError` from individual force-enrich calls
- Move failed items to `failed[]` array instead of `enriched[]`
- Check `metadata.model` to ensure only real LLM results go to `enriched[]`
- Report partial failures honestly in summary

```python
async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
    """Force re-enrich multiple inbox items with partial failure handling."""
    if not item_ids:
        raise ValidationError("item_ids cannot be empty")

    enriched: List[Dict[str, Any]] = []
    failed: List[Dict[str, str]] = []

    for item_id in item_ids:
        try:
            item = await self.force_enrich_item(item_id)

            # Only include in 'enriched' if it has real LLM result
            parsed_draft = None
            metadata: Dict[str, Any] = {}
            if item.task_draft_json:
                try:
                    parsed_draft = json.loads(item.task_draft_json)
                    if isinstance(parsed_draft, dict):
                        metadata = parsed_draft.get("metadata", {}) or {}
                except json.JSONDecodeError:
                    parsed_draft = item.task_draft_json

            # Check if this is a real LLM result (not fallback)
            is_llm_result = metadata.get("model") != "deterministic-fallback"
            
            if is_llm_result:
                enriched.append({
                    "id": item.id,
                    "task_draft_json": parsed_draft,
                    "metadata": metadata,
                })
            else:
                # Force-enrich succeeded but LLM was unavailable, so treat as failure
                failed.append({
                    "id": item_id, 
                    "error": f"Force re-enrich succeeded but LLM unavailable, item remains as fallback model"
                })
        except ValidationError as e:
            # ValidationError from force_enrich means LLM failed, add to failed
            failed.append({"id": item_id, "error": str(e)})
        except Exception as e:
            # Other exceptions also go to failed
            failed.append({"id": item_id, "error": str(e)})

    return {
        "enriched": enriched,
        "failed": failed,
        "summary": {
            "total": len(item_ids),
            "succeeded": len(enriched),
            "failed": len(failed),
        },
    }
```

### 4. API Error Handling

Force-enrich endpoints now properly bubble `ValidationError` (which is an `AppError`), so:
- Single `/force-enrich`: returns 400 with structured error when LLM fails
- Bulk `/bulk/force-enrich`: returns 200 with partial failure details in response body

The global `AppError` handler in `opti/api/router.py` converts these to proper JSON responses.

### 5. Tests Added

**File: `tests/integration/test_force_enrich_strict_semantics.py`**

New targeted tests:
1. `test_normal_enrich_allows_deterministic_fallback` - verifies normal enrich still works with fallback
2. `test_force_enrich_fails_when_llm_unavailable` - verifies force-enrich fails and preserves state
3. `test_force_enrich_preserves_existing_enriched_state` - verifies no clobbering of existing drafts
4. `test_bulk_force_enrich_reports_partial_failures_honestly` - verifies bulk reports failures correctly
5. `test_force_enrich_vs_normal_enrich_difference` - verifies the key semantic difference

### 6. Unrelated Fix

**File: `opti/core/lang/prompts.py`**

Fixed syntax error in USER_PROMPTS dictionary (triple-quote string formatting issue).

## Validation

### Python Compilation
```bash
python3 -m compileall opti tests
```
✅ All files compile successfully

### Test Execution
Tests require full test environment setup (pytest-asyncio, aiosqlite, etc.). 
The test file is ready and will validate:
- Normal enrich allows fallback
- Force-enrich rejects fallback
- Force-enrich preserves original state on failure
- Bulk force-enrich reports partial failures honestly

## Files Changed

1. **opti/domains/inbox/service.py** - Core enrichment logic split
2. **opti/core/lang/prompts.py** - Fixed syntax error (unrelated)
3. **tests/integration/test_force_enrich_strict_semantics.py** - New contract tests

## Behavior Summary

| Scenario | Normal Enrich | Force Enrich |
|----------|---------------|--------------|
| LLM succeeds | ✅ Enriched with LLM | ✅ Enriched with LLM |
| LLM returns None | ✅ Enriched with fallback | ❌ Fails, preserves state |
| LLM returns invalid | ✅ Enriched with fallback | ❌ Fails, preserves state |
| LLM returns fallback | ✅ Enriched with fallback | ❌ Fails, preserves state |
| Auto-materialize | ✅ If high confidence | ❌ Never (prevent duplicates) |
| Status preserved on failure | N/A (always succeeds) | ✅ Original state restored |

## Next Steps

1. Run full test suite in proper test environment
2. Manual QA verification with real LLM endpoint
3. Verify frontend handles 400 errors from force-enrich gracefully
4. Update API documentation if needed
