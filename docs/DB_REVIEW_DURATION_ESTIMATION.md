# DB Review: Task Duration Estimation & Chunking Schema

**Reviewer:** db-engineer  
**Date:** 2026-03-26  
**Design Doc:** `docs/ADAPTIVE_SUGGESTIONS_DURATION_CHUNKING.md`  
**Status:** ✅ APPROVED with minor recommendations

---

## Executive Summary

The proposed schema changes for task duration estimation are **safe, minimal, and well-aligned** with the existing SQLite-first architecture. The migration approach follows established patterns in this repo and maintains idempotency guarantees.

**Verdict:** Ready for implementation. No blocking issues found.

---

## Schema Review

### Proposed Changes

```sql
-- Migration: 0012_task_duration.sql
ALTER TABLE tasks ADD COLUMN estimated_duration_minutes INTEGER NULL;
ALTER TABLE task_candidates ADD COLUMN estimated_duration_minutes INTEGER NULL;
```

### ✅ Safety Assessment

| Aspect | Status | Notes |
|--------|--------|-------|
| **Column type** | ✅ Safe | `INTEGER NULL` is correct for SQLite; supports range 1-1440 (validation in app layer) |
| **Nullability** | ✅ Safe | Nullable design allows graceful degradation; existing tasks remain valid |
| **Constraints** | ✅ Safe | No DB-level constraints; validation handled in Pydantic schemas (1-1440 range) |
| **Foreign keys** | ✅ Safe | No FK changes; existing FK integrity preserved |
| **Idempotency** | ✅ Safe at repo level | SQLite `ALTER TABLE ... ADD COLUMN` is **not** self-idempotent if re-run, but this repo's `schema_migrations` tracking ensures each migration executes once |
| **Data loss risk** | ✅ None | Additive-only change; no data deletion or transformation |
| **Migration rollback** | ⚠️ Manual | SQLite doesn't support `DROP COLUMN` easily; rollback requires table rebuild (acceptable for this project) |

---

## Index Analysis

### Current Indexes (tasks table)
```sql
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
```

### Proposed Indexes for `estimated_duration_minutes`

**Recommendation:** **No index needed at this stage.**

**Rationale:**
- Current query patterns (from `_collect_evidence`):
  ```sql
  SELECT * FROM tasks WHERE status = 'pending'
  -- Then SUM(estimated_duration_minutes) in Python
  ```
- `idx_tasks_status` already covers the filter; duration is aggregated in-memory.
- No queries filter/sort by duration directly.
- Table size is personal-scale (hundreds to low thousands of tasks).
- Adding an index now would be premature optimization.

**Future consideration:** If queries like `WHERE estimated_duration_minutes > 120` become common, add:
```sql
CREATE INDEX IF NOT EXISTS idx_tasks_estimated_duration ON tasks(estimated_duration_minutes) 
WHERE estimated_duration_minutes IS NOT NULL;
```
But **not needed for Stage 6**.

---

## Query & Transaction Safety

### Evidence Collection Query Impact

**Current pattern (from `service.py:_collect_evidence`):**
```python
all_tasks = await self.task_repo.list_tasks(limit=1000)
day_tasks = [t for t in all_tasks if t.created_at and dt_start <= t.created_at < dt_end]

total_estimated_work = sum(
    t.estimated_duration_minutes for t in pending_tasks 
    if t.estimated_duration_minutes is not None
)
```

**Assessment:**
- ✅ No new query complexity; duration is read-only aggregation.
- ✅ Null-safe: `if t.estimated_duration_minutes is not None` handles missing values.
- ✅ No lock contention: read-only operation.

### Materialization Transaction Safety

**Pattern (from `task_candidate_service.py` and `adaptation_candidate_service.py`):**
```python
# Task candidate materialization
task = await self.task_service.create_task(
    title=candidate.text,
    description=candidate.reason_summary,
    priority=_PRIORITY_MAP[candidate.priority.value],
    estimated_duration_minutes=candidate.estimated_duration_minutes,  # NEW
)

await self.suggestions_repository.update_task_candidate_materialization(
    candidate_id=candidate.id,
    status=SuggestionStatus.ACCEPTED,
    materialized_task_id=task.id,
)
```

**Assessment:**
- ✅ Existing transaction pattern is safe (implicit transaction per request in FastAPI).
- ✅ `commit=False` pattern already used in `reduce_scope` materialization for multi-task creation.
- ✅ No new transaction boundaries introduced by duration field.

**Reduce-scope subtask creation:**
```python
await connection.execute("BEGIN")
# ... create multiple subtasks with commit=False ...
await self.suggestions_repository.update_adaptation_candidate_materialization(..., commit=False)
await connection.commit()
```

**Assessment:**
- ✅ Transaction wraps entire materialization (subtask creation + candidate update).
- ✅ Adding `estimated_duration_minutes` to subtask creation doesn't change transaction safety.
- ✅ Rollback on error is already handled.

---

## Migration Safety & Idempotency

### Repo Migration Pattern

**Established pattern (from `db/migrate.py`):**
```python
async def _apply_migration(conn: aiosqlite.Connection, file_path: Path) -> None:
    with open(file_path, 'r', encoding='utf-8') as f:
        sql = f.read()
    
    await conn.executescript(sql)
    
    await conn.execute(
        "INSERT INTO schema_migrations (version) VALUES (?)",
        (version,)
    )
    await conn.commit()
```

**Idempotency guarantee:**
- ✅ Migrations are tracked in `schema_migrations` table.
- ✅ Each migration runs exactly once (checked before execution).
- ✅ `ALTER TABLE ... ADD COLUMN` is idempotent in SQLite (no-op if column exists).

### Proposed Migration File

**File:** `opti/db/migrations/0012_task_duration.sql`

```sql
-- Migration: Task Duration Estimation
-- Adds estimated_duration_minutes to tasks and task_candidates for workload planning.

ALTER TABLE tasks ADD COLUMN estimated_duration_minutes INTEGER NULL;
ALTER TABLE task_candidates ADD COLUMN estimated_duration_minutes INTEGER NULL;
```

**Safety checklist:**
- ✅ No `DROP` statements.
- ✅ No data transformation.
- ✅ No `UPDATE` statements that could fail on existing data.
- ✅ Follows naming convention (`0012_task_duration.sql`).
- ✅ Includes descriptive comment.

---

## Data Model Consistency

### Tasks Domain

**Model update (from design doc):**
```python
@dataclass
class Task:
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = None
```

**Schema update:**
```python
class TaskBase(BaseModel):
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = Field(
        None,
        ge=1,
        le=1440,  # max 24 hours
        description="Estimated task duration in minutes",
    )
```

**Assessment:**
- ✅ Consistent with existing nullable field pattern (e.g., `description`, `due_date`, `inbox_item_id`).
- ✅ Validation at Pydantic layer (1-1440 range) is appropriate; no DB constraint needed.
- ✅ `_row_to_task` mapping in repository will need update (straightforward).

### Task Candidates Domain

**Model update:**
```python
@dataclass
class TaskCandidate:
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = None
```

**Assessment:**
- ✅ Mirrors `tasks` table structure.
- ✅ Materialization flow already handles optional fields correctly.
- ✅ `_row_to_task_candidate` mapping will need update (straightforward).

---

## Edge Cases & Considerations

### 1. Null Duration Handling

**Scenario:** Task has no duration estimate.

**Current design:**
```python
total_estimated_work = sum(
    t.estimated_duration_minutes for t in pending_tasks 
    if t.estimated_duration_minutes is not None
)
```

**Assessment:** ✅ Safe. Null values are explicitly filtered out before aggregation.

**Recommendation:** Track count of tasks without duration for observability:
```python
tasks_without_duration = sum(
    1 for t in pending_tasks if t.estimated_duration_minutes is None
)
```
(Already included in design doc.)

### 2. LLM Fallback for Duration

**Scenario:** LLM doesn't return duration in `reduce_scope` subtasks.

**Design doc approach:**
```
"Fallback: If LLM does not return duration estimates, subtasks inherit `null` duration (graceful degradation)."
```

**Assessment:** ✅ Safe. Null is a valid state; system doesn't break if duration is missing.

### 3. Workload Ratio Calculation

**Scenario:** No pending tasks or no calendar slots.

**Design doc logic:**
```python
workload_ratio = total_estimated_work / available_time if available_time > 0 else 0
```

**Assessment:** ✅ Safe. Division-by-zero is handled; returns 0 when no available time.

**Edge case:** All tasks have null duration → `total_estimated_work = 0` → `workload_ratio = 0`.
- This is correct behavior: system can't compute workload without estimates.
- Deterministic fallback won't trigger overestimation bottleneck (requires `workload_ratio > 1.2`).

### 4. Migration Ordering

**Current migrations:**
- `0009_adaptive_suggestions.sql` — creates `task_candidates` table
- `0010_task_candidate_materialization.sql` — adds `materialized_task_id` to `task_candidates`
- `0011_adaptation_candidate_materialization.sql` — adds materialization columns to `adaptation_candidates`

**Proposed:**
- `0012_task_duration.sql` — adds `estimated_duration_minutes` to `tasks` and `task_candidates`

**Assessment:** ✅ Correct ordering. Depends on tables created in earlier migrations.

---

## Must-Change Items

**None.** The proposed schema is ready for implementation as-is.

---

## Optional Improvements (Later)

### 1. Partial Index for Large Tasks (Future)

If queries like "find all tasks > 2 hours" become common:
```sql
CREATE INDEX IF NOT EXISTS idx_tasks_long_duration 
ON tasks(estimated_duration_minutes) 
WHERE estimated_duration_minutes > 120;
```

**When to add:** After observing query patterns in production. Not needed for Stage 6.

### 2. Historical Accuracy Tracking (Future Slice)

To enable "actual vs. estimated" learning:
```sql
ALTER TABLE tasks ADD COLUMN actual_duration_minutes INTEGER NULL;
```

**When to add:** Stage 7 or later, when time-tracking is implemented. Explicitly out of scope for Stage 6.

### 3. Duration Prediction Model (Future)

ML-based duration estimation based on task title/description/historical data.

**When to add:** Much later, if manual + LLM-assisted estimation proves insufficient. Not a schema concern.

---

## Implementation Checklist

### Migration File
- [ ] Create `opti/db/migrations/0012_task_duration.sql` with proposed SQL.
- [ ] Verify migration runs cleanly on test DB.
- [ ] Verify idempotency (run twice, no errors).

### Repository Layer
- [ ] Update `TaskRepository._row_to_task` to map `estimated_duration_minutes`.
- [ ] Update `TaskRepository.create_task` to accept `estimated_duration_minutes` parameter.
- [ ] Update `TaskRepository.update_task` to handle `estimated_duration_minutes` updates.
- [ ] Update `SuggestionsRepository._row_to_task_candidate` to map `estimated_duration_minutes`.
- [ ] Update `SuggestionsRepository.create_task_candidate` to persist `estimated_duration_minutes`.

### Service Layer
- [ ] Update `TaskService.create_task` signature to accept `estimated_duration_minutes: Optional[int] = None`.
- [ ] Update `TaskService.update_task` to handle duration updates.
- [ ] Update `PlanExplanationService._collect_evidence` to compute workload metrics.
- [ ] Update `TaskCandidateService.accept_and_materialize` to pass duration from candidate to task.
- [ ] Update `AdaptationCandidateService._generate_reduce_scope_subtasks` prompt to request duration.
- [ ] Update `AdaptationCandidateService._create_reduce_scope_materialization` to extract and pass duration.

### Model & Schema Layer
- [ ] Update `Task` dataclass to include `estimated_duration_minutes: Optional[int] = None`.
- [ ] Update `TaskBase` Pydantic schema to include duration field with validation.
- [ ] Update `TaskCandidate` dataclass to include `estimated_duration_minutes: Optional[int] = None`.

### Testing
- [ ] Verify duration persistence: create task with duration, fetch, update.
- [ ] Verify task candidate materialization with duration.
- [ ] Verify reduce_scope materialization with duration.
- [ ] Verify workload ratio calculation.
- [ ] Verify null duration handling in aggregations.

---

## Conclusion

The proposed schema changes are **production-ready**. The design is:
- ✅ Minimal and additive
- ✅ Safe for existing data
- ✅ Idempotent and rollback-aware
- ✅ Consistent with repo patterns
- ✅ Well-scoped (no premature optimization)

**No blocking issues.** Proceed with implementation.

---

**Next step:** Developer implements migration + repository + service + model changes per design doc Stage 1-3.
