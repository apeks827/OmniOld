# Stage 7: Importance/Context Scoring for Adaptive Suggestions

**Status:** Design Ready  
**Date:** 2026-03-26  
**Context:** Post-Stage 6 (duration estimation foundation complete)

---

## 1. Purpose

Enable early MVP calendar suggestions by adding **basic importance/context scoring** to tasks. This slice provides the minimal scoring foundation needed to rank and prioritize tasks for calendar slot assignment without overbuilding strategic alignment features.

**Product Principle:** Practical > fancy. Deterministic where possible. LLM only where it adds clear value.

---

## 2. Current State Assessment

### What Exists (Stage 6 Complete)

**Task Model:**
- `priority`: enum (low, medium, high, urgent) — user-set, static
- `status`: enum (pending, in_progress, completed, cancelled)
- `due_date`: optional datetime
- `estimated_duration_minutes`: optional int (Stage 6)
- `created_at`, `updated_at`: timestamps

**Suggestions Domain:**
- `DailyReview` with bottleneck analysis
- `AdaptationCandidate` and `TaskCandidate` generation
- Evidence collection: completion rate, late tasks, workload ratio, interruptions
- Duration-aware workload metrics

**Current Priority Contract:**
- Priority is **user-assigned** at task creation/update
- No automatic priority adjustment
- No context-based priority boost
- No completion history influence

### What's Missing for Calendar Suggestions

To generate useful calendar suggestions, the system needs to answer:
1. **Which tasks matter most right now?** (importance)
2. **Which tasks fit the current context?** (context relevance)
3. **Which tasks should be scheduled first?** (scheduling priority)

Current `priority` field alone is insufficient because:
- It's static (doesn't reflect urgency decay or context shifts)
- It doesn't account for due date proximity
- It doesn't reflect completion patterns or friction
- It doesn't distinguish "important but not urgent" from "urgent and important"

---

## 3. Design Goals

### High-Value Outcomes

1. **Enable calendar slot candidate generation:** System can rank pending tasks by "should schedule now" score
2. **Surface time-sensitive tasks:** Tasks approaching due dates get automatic urgency boost
3. **Respect user intent:** User-set priority remains the foundation; scoring augments, doesn't override
4. **Stay deterministic-first:** Use rules for 80% of scoring; LLM only for context inference if needed

### Explicit Non-Goals (Not in This Slice)

❌ Wheel of balance / life area scoring  
❌ Strategic goal alignment  
❌ Energy level / time-of-day matching  
❌ Habit streak tracking  
❌ Multi-day scheduling optimization  
❌ Task dependency graphs  
❌ Collaborative priority (team/shared tasks)

---

## 4. Proposed Scoring Model

### 4.1 Composite Score Formula (Deterministic)

```
scheduling_score = base_priority_score 
                   + urgency_boost 
                   + recency_penalty 
                   + completion_friction_boost
```

**Range:** 0–100 (higher = schedule sooner)

### 4.2 Scoring Dimensions

#### A. Base Priority Score (User Intent Foundation)

Maps user-set `priority` enum to numeric base:

| Priority | Base Score |
|----------|------------|
| `urgent` | 70         |
| `high`   | 50         |
| `medium` | 30         |
| `low`    | 10         |

**Rationale:** User priority is the anchor. Scoring augments but doesn't override.

#### B. Urgency Boost (Due Date Proximity)

Adds urgency based on time remaining until `due_date`:

| Time Until Due | Boost |
|----------------|-------|
| Overdue        | +30   |
| < 24 hours     | +20   |
| 1–3 days       | +10   |
| 4–7 days       | +5    |
| > 7 days       | 0     |
| No due date    | 0     |

**Rationale:** Time-sensitive tasks need automatic elevation regardless of base priority.

#### C. Recency Penalty (Avoid Stale Task Spam)

Penalizes tasks that have been pending for a long time without progress:

| Age (Pending) | Penalty |
|---------------|---------|
| < 3 days      | 0       |
| 3–7 days      | -5      |
| 7–14 days     | -10     |
| > 14 days     | -15     |

**Rationale:** Tasks that sit untouched for weeks may be low-value or blocked. Don't auto-schedule them ahead of fresh, actionable work.

#### D. Completion Friction Boost (Carryover Signal)

*Optional enhancement for Stage 7+:* If task has been deferred/carried over multiple times, add +5 per carryover (cap at +15).

**Deferred for Stage 7 MVP:** Requires carryover tracking (not yet implemented). Can add in Stage 8 if needed.

### 4.3 Example Calculations

**Example 1: Urgent task due tomorrow**
- Base: 70 (urgent)
- Urgency: +20 (< 24h)
- Recency: 0 (created today)
- **Total: 90** → High scheduling priority

**Example 2: Medium priority, overdue**
- Base: 30 (medium)
- Urgency: +30 (overdue)
- Recency: 0 (recent)
- **Total: 60** → Elevated to high priority

**Example 3: High priority, no due date, 10 days old**
- Base: 50 (high)
- Urgency: 0 (no due date)
- Recency: -10 (7–14 days old)
- **Total: 40** → Moderate priority (user intent respected, but age signals possible staleness)

**Example 4: Low priority, due in 2 days**
- Base: 10 (low)
- Urgency: +10 (1–3 days)
- Recency: 0
- **Total: 20** → Still low, but slightly elevated

---

## 5. Implementation Plan

### 5.1 Schema Changes

**None required.** Scoring is computed on-demand from existing fields:
- `priority` (existing)
- `due_date` (existing)
- `created_at` (existing)
- `status` (existing)

**Rationale:** Avoid premature schema bloat. Scoring is a derived metric, not persisted state.

### 5.2 Code Changes

#### A. New Module: `opti/domains/tasks/scoring.py`

```python
"""Task importance/context scoring for calendar suggestions."""

from datetime import datetime, timedelta
from typing import Optional
from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


def calculate_scheduling_score(task: Task, now: Optional[datetime] = None) -> int:
    """
    Calculate composite scheduling score for a task.
    
    Returns:
        int: Score 0-100 (higher = schedule sooner)
    """
    if task.status != TaskStatus.PENDING:
        return 0  # Only score pending tasks
    
    now = now or datetime.now()
    
    # Base priority score
    base = _base_priority_score(task.priority)
    
    # Urgency boost from due date
    urgency = _urgency_boost(task.due_date, now)
    
    # Recency penalty for stale tasks
    recency = _recency_penalty(task.created_at, now)
    
    # Clamp to 0-100
    score = max(0, min(100, base + urgency + recency))
    
    return score


def _base_priority_score(priority: TaskPriority) -> int:
    """Map user priority to base score."""
    mapping = {
        TaskPriority.URGENT: 70,
        TaskPriority.HIGH: 50,
        TaskPriority.MEDIUM: 30,
        TaskPriority.LOW: 10,
    }
    return mapping.get(priority, 30)


def _urgency_boost(due_date: Optional[datetime], now: datetime) -> int:
    """Calculate urgency boost based on due date proximity."""
    if not due_date:
        return 0
    
    delta = due_date - now
    
    if delta.total_seconds() < 0:
        return 30  # Overdue
    elif delta < timedelta(hours=24):
        return 20  # < 24 hours
    elif delta < timedelta(days=3):
        return 10  # 1-3 days
    elif delta < timedelta(days=7):
        return 5   # 4-7 days
    else:
        return 0   # > 7 days


def _recency_penalty(created_at: datetime, now: datetime) -> int:
    """Penalize tasks that have been pending for a long time."""
    age = now - created_at
    
    if age < timedelta(days=3):
        return 0
    elif age < timedelta(days=7):
        return -5
    elif age < timedelta(days=14):
        return -10
    else:
        return -15
```

#### B. Update `opti/domains/tasks/service.py`

Add method to fetch scored tasks:

```python
async def get_pending_tasks_scored(
    self,
    limit: int = 100,
    now: Optional[datetime] = None
) -> List[tuple[Task, int]]:
    """
    Get pending tasks with scheduling scores, sorted by score descending.
    
    Returns:
        List of (task, score) tuples, highest score first
    """
    from opti.domains.tasks.scoring import calculate_scheduling_score
    
    tasks = await self.repository.list_tasks(
        status=TaskStatus.PENDING,
        limit=limit
    )
    
    scored = [
        (task, calculate_scheduling_score(task, now))
        for task in tasks
    ]
    
    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    
    return scored
```

#### C. Update Suggestions Service Evidence Collection

In `opti/domains/suggestions/service.py`, enhance `_collect_evidence`:

```python
# Add scored task list to evidence
from opti.domains.tasks.scoring import calculate_scheduling_score

scored_pending = [
    {
        "id": t.id,
        "title": t.title,
        "priority": t.priority.value,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "estimated_duration_minutes": t.estimated_duration_minutes,
        "scheduling_score": calculate_scheduling_score(t, now),
    }
    for t in pending_tasks
]

# Sort by score for LLM context
scored_pending.sort(key=lambda x: x["scheduling_score"], reverse=True)

evidence["scored_pending_tasks"] = scored_pending[:10]  # Top 10 for LLM
```

#### D. New API Endpoint (Optional for Stage 7)

Add `GET /api/v1/tasks/scored` to expose scored task list:

```python
@router.get("/scored", response_model=ScoredTaskListResponse)
async def list_scored_tasks(
    limit: int = Query(100, ge=1, le=500),
    task_service: TaskService = Depends(get_task_service),
):
    """Get pending tasks sorted by scheduling score."""
    scored = await task_service.get_pending_tasks_scored(limit=limit)
    
    return {
        "tasks": [
            {
                "task": task,
                "scheduling_score": score,
            }
            for task, score in scored
        ],
        "total": len(scored),
    }
```

**Schema:**

```python
class ScoredTaskItem(BaseModel):
    task: TaskResponse
    scheduling_score: int = Field(ge=0, le=100)

class ScoredTaskListResponse(BaseModel):
    tasks: List[ScoredTaskItem]
    total: int
```

---

## 6. Integration with Calendar Suggestions (Stage 8 Preview)

### How Scoring Feeds Calendar Slot Generation

**Stage 8 will use scoring to:**

1. **Rank candidates:** Fetch `get_pending_tasks_scored()` to get prioritized task list
2. **Filter by duration:** Match tasks with available calendar gaps (duration ≤ gap size)
3. **Propose slots:** Generate `schedule_task` adaptation candidates with concrete time slots
4. **Respect score order:** Higher-scored tasks get first pick of optimal slots

**Example Stage 8 Flow:**

```python
# In calendar suggestion generator (Stage 8)
scored_tasks = await task_service.get_pending_tasks_scored(limit=50)
available_gaps = await calendar_service.find_available_gaps(date, min_duration=15)

candidates = []
for task, score in scored_tasks:
    if not task.estimated_duration_minutes:
        continue  # Skip tasks without duration
    
    # Find first gap that fits
    for gap in available_gaps:
        if gap.duration_minutes >= task.estimated_duration_minutes:
            candidates.append({
                "action_type": "schedule_task",
                "task_id": task.id,
                "start_time": gap.start_time,
                "end_time": gap.start_time + timedelta(minutes=task.estimated_duration_minutes),
                "reason": f"High priority task (score: {score}), fits available slot"
            })
            break  # Task scheduled, move to next
```

---

## 7. Testing Strategy

### Unit Tests (`tests/unit/test_task_scoring.py`)

```python
def test_urgent_task_high_score():
    task = Task(priority=TaskPriority.URGENT, due_date=None, ...)
    score = calculate_scheduling_score(task)
    assert score == 70  # Base urgent score

def test_overdue_boost():
    task = Task(
        priority=TaskPriority.MEDIUM,
        due_date=datetime.now() - timedelta(hours=1),
        ...
    )
    score = calculate_scheduling_score(task)
    assert score == 60  # 30 (medium) + 30 (overdue)

def test_stale_task_penalty():
    task = Task(
        priority=TaskPriority.HIGH,
        created_at=datetime.now() - timedelta(days=10),
        ...
    )
    score = calculate_scheduling_score(task)
    assert score == 40  # 50 (high) - 10 (7-14 days old)

def test_completed_task_zero_score():
    task = Task(status=TaskStatus.COMPLETED, ...)
    score = calculate_scheduling_score(task)
    assert score == 0
```

### Integration Tests (`tests/integration/test_scored_tasks_api.py`)

```python
async def test_scored_tasks_endpoint(async_client):
    # Create tasks with different priorities and due dates
    await async_client.post("/api/v1/tasks", json={
        "title": "Urgent overdue",
        "priority": "urgent",
        "due_date": (datetime.now() - timedelta(hours=1)).isoformat()
    })
    
    await async_client.post("/api/v1/tasks", json={
        "title": "Low priority",
        "priority": "low"
    })
    
    # Fetch scored list
    response = await async_client.get("/api/v1/tasks/scored")
    assert response.status_code == 200
    
    data = response.json()
    tasks = data["tasks"]
    
    # Verify sorting: urgent overdue should be first
    assert tasks[0]["task"]["title"] == "Urgent overdue"
    assert tasks[0]["scheduling_score"] > tasks[1]["scheduling_score"]
```

---

## 8. What This Slice Does NOT Include

### Deferred to Later Stages

1. **Context tags / labels:** No task categorization by life area, project, or context
2. **Energy matching:** No "morning task" vs "afternoon task" classification
3. **Completion history influence:** No carryover tracking or friction boost (requires new tracking)
4. **LLM-based context inference:** Scoring is fully deterministic in Stage 7
5. **Multi-day optimization:** No "best day to schedule this task" logic
6. **User preference learning:** No personalized scoring weights

### Why Defer These?

- **Practical > fancy:** Deterministic scoring covers 80% of value
- **Avoid premature complexity:** Context tags require UI, schema, and user input flows
- **Enable MVP first:** Calendar suggestions need basic ranking, not perfect ranking
- **Iterate based on usage:** Real user feedback will reveal which enhancements matter

---

## 9. Success Criteria

### Stage 7 Complete When:

✅ `calculate_scheduling_score()` function exists and is tested  
✅ Pending tasks can be fetched with scores via service method  
✅ Scored task list is available in suggestions evidence collection  
✅ Unit tests cover all scoring dimensions (base, urgency, recency)  
✅ Integration tests verify API endpoint (if implemented)  
✅ Documentation explains scoring formula and rationale

### Stage 8 Readiness Check:

✅ Calendar suggestion generator can call `get_pending_tasks_scored()`  
✅ Scoring provides clear rank order for slot assignment  
✅ Duration + score combination enables deterministic slot matching

---

## 10. Implementation Order

### Recommended Execution Sequence

1. **db-engineer:** Review schema (confirm no changes needed)
2. **developer:** Implement `scoring.py` module with deterministic formula
3. **developer:** Add `get_pending_tasks_scored()` to `TaskService`
4. **developer:** Update suggestions evidence collection to include scored tasks
5. **developer:** (Optional) Add `/api/v1/tasks/scored` endpoint + schema
6. **qa-engineer:** Write unit tests for scoring logic
7. **qa-engineer:** Write integration tests for scored task retrieval
8. **critic:** Review scoring formula for edge cases and value density
9. **tech-writer:** Document scoring model in user-facing docs (if API exposed)

### Estimated Effort

- **Core scoring logic:** 2–3 hours
- **Service integration:** 1–2 hours
- **API endpoint (optional):** 1 hour
- **Testing:** 2–3 hours
- **Review + docs:** 1–2 hours

**Total:** ~1 day of focused work

---

## 11. Open Questions / Design Decisions

### Q1: Should scoring be cached or always computed on-demand?

**Recommendation:** Compute on-demand for Stage 7.

**Rationale:**
- Scoring depends on `now` (time-sensitive)
- Task count is personal-scale (hundreds, not millions)
- Premature optimization adds complexity

**Future:** If performance becomes an issue, add Redis cache with 5-minute TTL.

### Q2: Should we expose scheduling_score in the main task API response?

**Recommendation:** No, not in Stage 7.

**Rationale:**
- Score is context-dependent (changes with time)
- Main task API is for CRUD, not scheduling logic
- Dedicated `/scored` endpoint keeps concerns separated

**Future:** If frontend needs it for task list sorting, add as optional query param.

### Q3: Should LLM be involved in scoring at all?

**Recommendation:** No, not in Stage 7.

**Rationale:**
- Deterministic scoring is fast, predictable, and testable
- LLM adds latency and non-determinism
- 80% of value comes from priority + due date + age

**Future:** Stage 8+ could add LLM-based "context boost" for tasks with rich descriptions (e.g., detect "urgent meeting prep" from description text).

---

## 12. Summary

### What This Slice Delivers

- **Deterministic scoring formula** combining user priority, due date urgency, and task age
- **Service method** to fetch pending tasks sorted by scheduling score
- **Evidence enhancement** for suggestions LLM with scored task context
- **Foundation for Stage 8** calendar slot assignment logic

### What It Explicitly Avoids

- Schema changes (no new columns)
- Context tags / life areas
- Energy matching
- LLM-based scoring
- Carryover tracking (deferred to Stage 8+)

### Why This Is the Right Slice

- **Minimal:** No schema changes, no new domain concepts
- **High-value:** Enables calendar suggestions with clear task ranking
- **Deterministic:** Fast, testable, predictable
- **Product-ready:** Scoring formula is explainable to users
- **Extensible:** Easy to add context tags, energy matching, or LLM boost later

---

**Next Step:** Hand off to `db-engineer` for schema review, then `developer` for implementation.
