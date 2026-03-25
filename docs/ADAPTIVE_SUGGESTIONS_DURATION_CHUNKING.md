# Design: Task Duration Estimation & Chunking

**Status**: Implementation-Ready Draft  
**Date**: 2026-03-26  
**Context**: Adaptive Suggestions Stage 6  
**Previous Stage**: Stage 5 (reduce_scope LLM materialization + legacy schedule_buffer compatibility)

---

## 1. Problem Statement

**Current state:**
- Tasks have no duration field; the system cannot reason about "how much work fits in a day."
- `reduce_scope` materializes by creating 2-3 subtasks, but those subtasks inherit no duration data.
- `_collect_evidence` counts tasks but cannot compute "total estimated work vs. available time."
- Calendar slots already have `start_time` and `end_time` (implicit duration), but tasks do not.

**Product principle:**
> If the AI suggests an action through suggestions, it should be concretely realizable, not decorative.

To make suggestions like "reduce scope" or "schedule buffer" truly actionable, the system needs:
1. **Duration awareness**: explicit `estimated_duration_minutes` on tasks.
2. **Workload feasibility checks**: deterministic logic that compares total task duration against available calendar gaps.
3. **Duration-aware chunking**: when `reduce_scope` materializes subtasks, those subtasks should carry duration estimates.

---

## 2. Proposed Schema Changes

### 2.1 Tasks Table
Add `estimated_duration_minutes` to the `tasks` table:
```sql
-- Migration: 0012_task_duration.sql
ALTER TABLE tasks ADD COLUMN estimated_duration_minutes INTEGER NULL;
```

**Rationale:**
- Enables deterministic workload checks: `SUM(estimated_duration_minutes) vs. available_time`.
- Allows future calendar suggestion logic to know "this task needs 90 minutes."
- Nullable: existing tasks and tasks without estimates remain valid.

### 2.2 Task Candidates Table
Add `estimated_duration_minutes` to `task_candidates`:
```sql
ALTER TABLE task_candidates ADD COLUMN estimated_duration_minutes INTEGER NULL;
```

**Rationale:**
- LLM can propose tasks with duration estimates in the suggestion payload.
- When materialized, the duration flows into the created task.

---

## 3. Behavioral Design

### 3.1 Deterministic vs. LLM-Assisted

**Deterministic (Service Layer):**
- `_collect_evidence` computes:
  - `total_estimated_work_minutes = SUM(task.estimated_duration_minutes WHERE status=pending)`
  - `available_time_minutes = (end_of_day - now) - SUM(calendar_slot durations)`
  - `workload_ratio = total_estimated_work / available_time`
- If `workload_ratio > 1.2`, flag `OVERESTIMATION` bottleneck.
- If a single task has `estimated_duration_minutes > 120`, suggest `reduce_scope` for that task.

**LLM-Assisted (Prompt Policy):**
- When generating `reduce_scope` subtasks, the LLM prompt includes the original task's `estimated_duration_minutes`.
- LLM returns subtasks with `estimated_duration_minutes` for each chunk.
- Example payload:
  ```json
  {
    "subtasks": [
      {"title": "Draft outline", "description": null, "estimated_duration_minutes": 30},
      {"title": "Write first section", "description": null, "estimated_duration_minutes": 45}
    ]
  }
  ```

**Fallback:**
- If LLM does not return duration estimates, subtasks inherit `null` duration (graceful degradation).

### 3.2 Materialization Workflow (reduce_scope)

**Current behavior (Stage 5):**
- `AdaptationCandidateService._generate_reduce_scope_subtasks` calls LLM to decompose a task into 2-3 subtasks.
- Subtasks are created as flat tasks with inherited `priority` and `due_date`.

**New behavior (Stage 6):**
- LLM prompt updated to request `estimated_duration_minutes` for each subtask.
- `_generate_reduce_scope_subtasks` validates and extracts duration from LLM response.
- `_create_reduce_scope_materialization` passes `estimated_duration_minutes` to `TaskService.create_task`.

**Idempotency:**
- Already handled: re-accepting a materialized candidate returns existing `applied_result` without creating duplicates.

### 3.3 Task Candidates Materialization

**Current behavior:**
- `TaskCandidateService.accept_and_materialize` creates a task from `TaskCandidate.text`, `priority`, and `reason_summary`.

**New behavior:**
- If `TaskCandidate.estimated_duration_minutes` is present, pass it to `TaskService.create_task`.
- Task is created with duration estimate.

---

## 4. API & Model Changes

### 4.1 Task Domain

**Models (`opti/domains/tasks/models.py`):**
```python
@dataclass
class Task:
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = None
```

**Schemas (`opti/domains/tasks/schemas.py`):**
```python
class TaskBase(BaseModel):
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = Field(
        None,
        ge=1,
        le=1440,  # max 24 hours
        description="Estimated task duration in minutes",
        examples=[30, 60, 90, 120]
    )
```

**Repository (`opti/domains/tasks/repository.py`):**
- Update `create_task` to accept `estimated_duration_minutes`.
- Update `update_task` to handle `estimated_duration_minutes`.
- Update `_row_to_task` to map the new column.

**Service (`opti/domains/tasks/service.py`):**
- Update `create_task` signature to accept `estimated_duration_minutes: Optional[int] = None`.
- Update `update_task` to handle duration updates.

**API (`opti/api/v1/tasks.py`):**
- `TaskCreate` and `TaskUpdate` schemas already inherit from `TaskBase`, so duration field is automatically exposed.
- `TaskResponse` includes `estimated_duration_minutes`.

### 4.2 Suggestions Domain

**Models (`opti/domains/suggestions/models.py`):**
```python
@dataclass
class TaskCandidate:
    # ... existing fields ...
    estimated_duration_minutes: Optional[int] = None
```

**Repository (`opti/domains/suggestions/repository.py`):**
- Update `create_task_candidate` to persist `estimated_duration_minutes`.
- Update `_row_to_task_candidate` to map the new column.

**Service (`opti/domains/suggestions/adaptation_candidate_service.py`):**
- Update `_generate_reduce_scope_subtasks` LLM prompt to request duration.
- Update `_create_reduce_scope_materialization` to extract and pass duration to `TaskService.create_task`.

**Service (`opti/domains/suggestions/task_candidate_service.py`):**
- Update `accept_and_materialize` to pass `candidate.estimated_duration_minutes` to `TaskService.create_task`.

**Service (`opti/domains/suggestions/service.py`):**
- Update `_collect_evidence` to compute `total_estimated_work_minutes` and `available_time_minutes`.
- Update `SYSTEM_PROMPT` and `USER_PROMPT` to include duration in task candidate schema.
- Update `_generate_deterministic_fallback` to optionally suggest duration-aware adaptations.

---

## 5. Evidence Collection Enhancement

**Current `_collect_evidence` output:**
```python
{
    "completion_rate": 0.6,
    "late_tasks": 2,
    "interruptions_count": 3,
    # ...
}
```

**New `_collect_evidence` output:**
```python
{
    "completion_rate": 0.6,
    "late_tasks": 2,
    "interruptions_count": 3,
    "total_estimated_work_minutes": 240,  # sum of pending task durations
    "available_time_minutes": 180,        # (end_of_day - now) - calendar blocks
    "workload_ratio": 1.33,               # 240 / 180
    "tasks_without_duration": 5,          # count of pending tasks with null duration
    # ...
}
```

**Logic:**
```python
async def _collect_evidence(self, target_date: str) -> tuple[Dict[str, Any], Dict[str, Any]]:
    # ... existing task/calendar fetching ...
    
    pending_tasks = [t for t in day_tasks if t.status == TaskStatus.PENDING]
    
    total_estimated_work = sum(
        t.estimated_duration_minutes for t in pending_tasks 
        if t.estimated_duration_minutes is not None
    )
    tasks_without_duration = sum(
        1 for t in pending_tasks if t.estimated_duration_minutes is None
    )
    
    # Calculate available time
    now = datetime.now()
    end_of_day = dt_end  # already computed as dt_start + 1 day
    remaining_minutes = (end_of_day - now).total_seconds() / 60
    
    calendar_duration = sum(
        (slot.end_time - slot.start_time).total_seconds() / 60
        for slot in calendar_slots
    )
    
    available_time = max(0, remaining_minutes - calendar_duration)
    workload_ratio = total_estimated_work / available_time if available_time > 0 else 0
    
    metrics = {
        # ... existing metrics ...
        "total_estimated_work_minutes": total_estimated_work,
        "available_time_minutes": available_time,
        "workload_ratio": workload_ratio,
        "tasks_without_duration": tasks_without_duration,
    }
    
    return metrics, evidence
```

---

## 6. LLM Prompt Updates

### 6.1 System Prompt (Suggestions Generation)

**Add to schema section:**
```
"task_candidates": [
  {
    "text": "task title in {user_language}",
    "priority": "enum",
    "reason_summary": "short reason in {user_language}",
    "estimated_duration_minutes": integer or null  // NEW
  }
]
```

**Add to rules section:**
```
- If suggesting a task, estimate duration in minutes (15-240 range typical)
- Duration is optional; omit if uncertain
```

### 6.2 Reduce Scope Subtask Prompt

**Current prompt (in `_generate_reduce_scope_subtasks`):**
```
"Return JSON only with shape: {\"subtasks\": [{\"title\": string, \"description\": string|null}, ...]}."
```

**New prompt:**
```
"Return JSON only with shape: {\"subtasks\": [{\"title\": string, \"description\": string|null, \"estimated_duration_minutes\": integer|null}, ...]}."
"Rules: produce 2 or 3 subtasks only; titles must be actionable and concise; descriptions optional; duration in minutes (15-240 typical), optional if uncertain; preserve the input language; do not include markdown or explanations."
```

**Validation logic:**
```python
for item in subtasks:
    title = str(item.get("title") or "").strip()
    description = item.get("description")
    duration = item.get("estimated_duration_minutes")
    
    if not title:
        raise ConflictError("Subtask without title", {"candidate_id": candidate.id})
    
    if duration is not None and not isinstance(duration, int):
        raise ConflictError("Invalid duration type", {"candidate_id": candidate.id})
    
    normalized_subtasks.append({
        "title": title,
        "description": str(description).strip() if description else None,
        "estimated_duration_minutes": duration if isinstance(duration, int) else None,
    })
```

---

## 7. Frontend Changes (Minimal)

**TaskCard.vue / TaskForm.vue:**
- Add optional `estimated_duration_minutes` field to task creation/edit forms.
- Display duration as "~90 min" badge on task cards (if present).

**DailyReviewCard.vue:**
- Display `workload_ratio` in evidence section (e.g., "Workload: 240 min / 180 min available = 1.3x").

---

## 8. Explicitly NOT in This Slice

- **Automatic calendar slot suggestions**: This slice adds duration awareness; actually scheduling tasks on the calendar is the next slice.
- **Hierarchical task UI**: Subtasks are flat tasks; no parent-child tree view yet.
- **Historical accuracy tracking**: No "actual vs. estimated" comparison or learning loop.
- **Duration prediction model**: No ML-based duration estimation; manual + LLM-assisted only.
- **Task status `CHUNKED`**: Subtasks are independent; original task remains `PENDING` or is manually cancelled.

---

## 9. Implementation Plan (Execution Order)

### Stage 1: Schema & Persistence (Developer)
1. Write migration `0012_task_duration.sql`.
2. Update `Task` and `TaskCandidate` models.
3. Update `TaskRepository` and `SuggestionsRepository` to handle new column.
4. Update `TaskService.create_task` and `update_task` signatures.
5. Update API schemas (`TaskBase`, `TaskCreate`, `TaskUpdate`, `TaskResponse`).

### Stage 2: Evidence Collection (Developer)
1. Update `PlanExplanationService._collect_evidence` to compute workload metrics.
2. Add `total_estimated_work_minutes`, `available_time_minutes`, `workload_ratio` to metrics dict.
3. Update deterministic fallback rules to use `workload_ratio > 1.2` as overestimation trigger.

### Stage 3: LLM Prompt & Materialization (Developer)
1. Update `SYSTEM_PROMPT` to include `estimated_duration_minutes` in task candidate schema.
2. Update `_generate_reduce_scope_subtasks` prompt to request duration for each subtask.
3. Update `_create_reduce_scope_materialization` to extract and pass duration to `TaskService.create_task`.
4. Update `TaskCandidateService.accept_and_materialize` to pass duration from candidate to task.

### Stage 4: Testing (QA)
1. Verify duration persistence: create task with duration, fetch it, update it.
2. Verify task candidate materialization: accept candidate with duration, verify task has duration.
3. Verify reduce_scope materialization: accept reduce_scope candidate, verify subtasks have durations.
4. Verify workload ratio calculation: seed tasks with durations, verify metrics.
5. Verify idempotency: re-accept materialized candidates, verify no duplicates.

### Stage 5: Critical Review (Critic)
1. Review migration safety: nullable column, no data loss.
2. Review materialization logic: idempotency, transaction safety, error handling.
3. Review LLM prompt: clear schema, graceful degradation if duration missing.
4. Review evidence collection: edge cases (no tasks, no calendar slots, all tasks without duration).

### Stage 6: Frontend (Developer, optional for this slice)
1. Add duration field to `TaskForm.vue`.
2. Display duration badge on `TaskCard.vue`.
3. Display workload ratio in `DailyReviewCard.vue`.

---

## 10. Success Criteria

- [ ] Tasks can be created with `estimated_duration_minutes`.
- [ ] Task candidates can carry `estimated_duration_minutes`.
- [ ] `reduce_scope` materialization creates subtasks with duration estimates (when LLM provides them).
- [ ] `_collect_evidence` computes `workload_ratio` and includes it in metrics.
- [ ] Deterministic fallback uses `workload_ratio > 1.2` to trigger overestimation bottleneck.
- [ ] All existing tests pass.
- [ ] New integration tests cover duration persistence and materialization.

---

## 11. Next Slice (Stage 7)

**Calendar Slot Suggestions:**
- Use `estimated_duration_minutes` to suggest specific calendar slots for pending tasks.
- New `AdaptationActionType.SCHEDULE_TASK` with payload `{"task_id": "...", "start_time": "...", "end_time": "..."}`.
- Deterministic slot-finding algorithm: find first available gap >= task duration.
- LLM-assisted: suggest optimal time based on task priority, energy patterns, and calendar context.
