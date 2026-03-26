# Daily Explanation Scope Parsing Fix Report

## Problem Summary

**Error reported:**
- Step: `daily_explanation` (Дневное объяснение)
- Message: `validation_error: Invalid day_key format: run. Expected YYYY-MM-DD`
- Code: `step_execution_error`

**Root cause:**
The orchestration step was receiving `"run"` instead of a valid date like `"2026-03-26"`.

## Investigation Findings

### 1. Bad scope_key in database
```sql
SELECT run_id, scope_key, status FROM orchestration_runs 
WHERE scope_key LIKE 'day:run%';
-- Result: scope_key = 'day:run' (invalid)
```

### 2. Two sources of the bug

**Source A: CLI accepts any argument**
```bash
python -m opti.cli.orchestration_cli run
# Created scope_key = "day:run" ❌
```

**Source B: Step preferred polluted context over scope_key**
```python
# OLD (vulnerable):
date_str = context.get("date_str") or _get_date_str_from_scope(scope_key)
# If context["date_str"] = "run", step would fail even with valid scope_key
```

## Fixes Applied

### Fix 1: CLI Input Validation
**File:** `opti/cli/orchestration_cli.py`

Added date format validation before creating scope_key:

```python
async def run_daily_orchestration(date_str: Optional[str] = None):
    if not date_str:
        date_str = datetime.now().date().isoformat()
    
    # Validate date format before creating scope_key
    import re
    pattern = r'^\d{4}-\d{2}-\d{2}$'
    if not re.match(pattern, date_str):
        print(f"❌ Invalid date format: {date_str}. Expected YYYY-MM-DD.")
        return None
    
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        print(f"❌ Invalid date: {date_str}. Must be a valid date in YYYY-MM-DD format.")
        return None
    
    scope_key = f"day:{date_str}"
```

**Result:**
```bash
$ python -m opti.cli.orchestration_cli run
❌ Invalid date format: run. Expected YYYY-MM-DD.

$ python -m opti.cli.orchestration_cli --help
❌ Invalid date format: --help. Expected YYYY-MM-DD.

$ python -m opti.cli.orchestration_cli 2026-03-26
✅ Daily orchestration completed successfully
```

### Fix 2: Step Robustness - daily_explanation
**File:** `opti/domains/orchestration/registry.py`

Changed to always extract date from `scope_key`, never from context:

```python
async def daily_explanation(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    # Extract date from scope_key, never from context["date_str"]
    # This prevents pollution from invalid CLI arguments or metadata
    date_str = _get_date_str_from_scope(scope_key)
    
    explanation = await explanation_service.explain_day_execution(date_str, orchestration_context=context)
    # ...
```

### Fix 3: Step Robustness - adaptive_suggestions
**File:** `opti/domains/orchestration/registry.py`

Applied the same fix:

```python
async def adaptive_suggestions(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    # Extract date from scope_key, never from context["date_str"]
    date_str = _get_date_str_from_scope(scope_key)
    payload = await suggestions_service.generate_for_review(date_str, orchestration_run_id=run_id)
    # ...
```

## Verification

### 1. CLI validation works
```bash
$ cd /home/claw/.openclaw/workspace/opti
$ .venv/bin/python -m opti.cli.orchestration_cli run
❌ Invalid date format: run. Expected YYYY-MM-DD.

$ .venv/bin/python -m opti.cli.orchestration_cli 2026-03-26
✅ Daily orchestration 3a674b39-552a-4ef7-882f-34ec0afaed9f finished with status: OrchestrationStatus.COMPLETED
📊 Progress: 7/7 steps completed
```

### 2. Step completed successfully
```sql
SELECT run_id, step_name, status, error_message 
FROM orchestration_step_attempts 
WHERE run_id = '3a674b39-552a-4ef7-882f-34ec0afaed9f' 
  AND step_name = 'daily_explanation';

-- Result: status = 'completed', error_message = NULL ✅
```

### 3. Regression tests added
**File:** `tests/integration/orchestration/test_daily_explanation_scope_parsing.py`

Two new tests ensure steps never use polluted context:

```python
async def test_daily_explanation_uses_scope_key_not_context_date_str():
    """daily_explanation must derive day_key from scope_key, not polluted context metadata."""
    # Passes polluted context["date_str"] = "run"
    # Verifies step extracts correct date from scope_key = "day:2026-03-26"
    # ✅ PASSED

async def test_adaptive_suggestions_uses_scope_key_not_context_date_str():
    """adaptive_suggestions must derive target date from scope_key, not polluted context metadata."""
    # Passes polluted context["date_str"] = "run"
    # Verifies step extracts correct date from scope_key = "day:2026-03-26"
    # ✅ PASSED
```

Test results:
```
tests/integration/orchestration/test_daily_explanation_scope_parsing.py::test_daily_explanation_uses_scope_key_not_context_date_str PASSED
tests/integration/orchestration/test_daily_explanation_scope_parsing.py::test_adaptive_suggestions_uses_scope_key_not_context_date_str PASSED
======================== 2 passed, 6 warnings in 1.98s =========================
```

## Manual Verification Steps

To verify the fix manually:

1. **Test CLI validation:**
   ```bash
   cd /home/claw/.openclaw/workspace/opti
   .venv/bin/python -m opti.cli.orchestration_cli run
   # Should print: ❌ Invalid date format: run. Expected YYYY-MM-DD.
   ```

2. **Test valid orchestration:**
   ```bash
   .venv/bin/python -m opti.cli.orchestration_cli 2026-03-26
   # Should complete all 7 steps successfully
   ```

3. **Check database:**
   ```bash
   sqlite3 opti.db "SELECT run_id, step_name, status FROM orchestration_step_attempts WHERE step_name = 'daily_explanation' ORDER BY started_at DESC LIMIT 1;"
   # Should show status = 'completed'
   ```

## Summary

**What was the exact bug:**
1. CLI accepted any string as date argument (e.g., `"run"`, `"--help"`) and created invalid `scope_key = "day:run"`
2. Orchestration steps preferred `context["date_str"]` over `scope_key`, allowing polluted metadata to override valid scope

**How it was fixed:**
1. Added CLI input validation to reject non-date arguments before creating scope_key
2. Changed `daily_explanation` and `adaptive_suggestions` steps to always extract date from `scope_key`, never from context
3. Added regression tests to prevent future pollution

**Impact:**
- CLI now rejects invalid date inputs immediately
- Steps are immune to context pollution
- Existing bad runs in database won't be created again
- Future orchestration runs will always have valid scope_key and date extraction

**Files changed:**
- `opti/cli/orchestration_cli.py` (CLI validation)
- `opti/domains/orchestration/registry.py` (step robustness)
- `tests/integration/orchestration/test_daily_explanation_scope_parsing.py` (regression tests)
