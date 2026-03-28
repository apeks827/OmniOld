# Stage 12: Smart Placement & Semantic Deduplication — Shipped Behavior

**Status:** Shipped  
**Date:** 2026-03-28  
**Revision:** Post-implementation documentation alignment

---

## Executive Summary

Stage 12 adds **deterministic placement recommendation** and **generation-time semantic deduplication** to task candidates.

**What shipped:**
- Placement = deterministic calendar analysis that recommends a start_time for accepted tasks, surfaced via toast/message
- Dedup = generation-time blocking of obvious duplicates + accept-time informational advisory
- Deterministic matcher: normalized exact match + token-overlap/Jaccard >80% (not Levenshtein)
- Routine exemption: reliable for routine-tagged candidates and deterministic/high-overlap matches to existing routine tasks

**What did NOT ship in this slice:**
- No schedule endpoint/button for automatic slot creation (recommendation-only)
- No historical dismissal memory beyond existing recent data
- Routine exemption limitation: semantic-only differently-worded routine candidates without markers are not guaranteed to bypass dedup

**Schema impact:** One new field `placement_json` on `task_candidates` table.

**Shipped order:**
1. Generation-time dedup (blocking)
2. Accept-time duplicate advisory (informational post-create)
3. Accept-time placement (recommendation only, today-only deterministic scope)

---

## 1. Deduplication Contract

### 1.1 Generation-Time Blocking (Hard Dedup)

**When:** During `PlanExplanationService.persist_review_and_candidates()`, before inserting task candidates.

**Comparison corpus:**
- Existing tasks with `status IN ('pending', 'in_progress')` for the target date
- Existing task candidates with `status = 'pending'` for the same review (same-batch dedup)
- **Limit:** Max 100 tasks + 50 candidates per comparison batch

**Shipped blocking rules (deterministic prefilter):**
1. **Exact title match (case-insensitive, normalized):** Block immediately, log suppression
2. **Token-overlap similarity > 80% (Jaccard-style):** Block immediately, log suppression
3. **Pass deterministic filter:** Candidate may proceed to bounded semantic/LLM comparison when enabled

**Important contract honesty:**
- Stage 12 shipped with normalized exact match + token-overlap/Jaccard >80%
- It did **not** ship with Levenshtein-based matching

**LLM comparison (optional, bounded):**
- Only after deterministic prefilter passes
- Max 20 candidates per LLM batch call
- Timeout: 5 seconds
- Fallback: If LLM fails/times out, allow candidate through (fail-open for generation)
- Prompt shape is semantic duplicate detection over remaining candidates vs existing tasks

**Same-batch dedup:**
- Within a single generation batch, if two candidates have exact/similar titles, keep only the first one
- Preserve original relative order of surviving candidates
- Log: `"Suppressed duplicate within same batch: title=%r"`

**Routine repeated tasks (shipped behavior):**
- Reliable for candidates explicitly tagged as routine/recurring or daily
- Reliable when a candidate deterministically/high-overlap matches an existing routine/daily task
- **Current limitation:** semantic-only differently-worded routine candidates without routine markers are not guaranteed to bypass dedup blocking yet
- Rationale: allow obvious repeating routines without widening Stage 12 into a full routine identity system

**Output:**
- Suppressed candidates are NOT inserted into `task_candidates` table
- Logged to `opti.domains.suggestions.service` logger at INFO level
- Log format is suppression-focused and includes reason / existing task context when available
- Surviving candidates preserve original order after same-batch dedup + existing-task dedup passes

**Future follow-up (not shipped here):**
- Richer routine identity handling for semantic-only routine equivalents
- Any stronger semantic dedup policy should remain bounded to avoid suppressing legitimate repeated routines unexpectedly.

### 1.2 Accept-Time Duplicate Advisory (Soft Warning)

**When:** After `TaskCandidateService.accept_and_materialize()` successfully creates a task.

**Shipped behavior:** informational **post-create** duplicate warning only.

**Comparison corpus:**
- Existing tasks with `status IN ('pending', 'in_progress')` created within last 7 days
- **Limit:** Max 50 tasks

**Detection rules (deterministic only):**
1. Exact title match (case-insensitive, normalized)
2. Token-overlap similarity > 80% (Jaccard-style)

**API response:**
```json
{
  "message": "Task candidate accepted and materialized successfully",
  "candidate": { ... },
  "task_id": "uuid",
  "task_created": true,
  "duplicate_warning": {
    "detected": true,
    "similar_tasks": [
      {
        "id": "uuid",
        "title": "Buy bread",
        "created_at": "2026-03-27T10:00:00Z",
        "similarity_score": 0.95
      }
    ]
  }
}
```

**Frontend handling (shipped):**
- Show toast notification: `Task created. Similar task exists: [title]`
- Toast may link to the similar task
- No blocking, no confirmation required

**Why post-create:**
- Simpler implementation (no transaction rollback complexity)
- User already committed to the action
- Advisory only, not a gate
- Keeps accept flow fast and non-blocking

**Future follow-up (not shipped here):**
- Pre-create confirmation or blocking flows
- Stronger semantic duplicate review at accept time
- Any auto-reuse/merge behavior between similar tasks.

---

## 2. Placement Contract

### 2.1 Placement Recommendation (Deterministic)

**When:** During `TaskCandidateService.accept_and_materialize()`, after task creation, before returning result.

**Input:**
- Task: `title`, `estimated_duration_minutes`, `tags`, `created_at`
- Calendar: existing slots for target date (**current shipped scope: today only**)
- Current time: `datetime.now()`

**Output:** `placement_json` field on `task_candidates` table.

**Schema (strict mini-contract):**
```json
{
  "recommended_start_time": "2026-03-28T14:00:00Z",
  "confidence": "high" | "medium" | "low",
  "reason": "string",
  "context_hint": "after_meeting" | "morning_block" | "evening_slot" | null,
  "free_window": {
    "start": "2026-03-28T14:00:00Z",
    "end": "2026-03-28T16:00:00Z"
  }
}
```

**Shipped placement algorithm (deterministic, no LLM):**

1. **Parse temporal hints from title:**
   - Supported shipped examples include patterns such as `after call`, `before lunch`, `morning`, `afternoon`, `evening`
   - If no hint is parsed, use the default heuristic

2. **Find free windows:**
   - Query calendar slots for the target date
   - Identify gaps that can fit the task duration within the current day window

3. **Rentability check:**
   - If target date is today and current time is late in day, confidence can be reduced to `low`
   - If no adequate free window exists, recommendation may be omitted entirely

4. **Default heuristic (no temporal hint):**
   - Morning tags (for example `focus`, `deep-work`) prefer morning windows
   - Afternoon tags (for example `admin`, `calls`, `meeting`) prefer afternoon windows
   - Evening/personal/home tags prefer evening windows
   - Otherwise use the first available free window that still fits the task

5. **Confidence scoring:**
   - `high`: temporal hint matched to a calendar event/window safely
   - `medium`: heuristic or free-window recommendation found
   - `low`: recommendation exists but rentability is weak

**Important shipped limitation:**
- If a temporal hint is parsed but cannot be safely satisfied in the current calendar state, the current implementation may return **no recommendation** instead of silently falling back to the default heuristic

**Immediate surfaced value (shipped):**
- API response includes `placement_json` in task candidate serialization
- `placement_json` is persisted on the candidate after accept when computation succeeds
- Frontend currently surfaces the recommendation through the existing toast/message path after accept

**What did not ship in Phase 3:**
- No Stage 12 schedule endpoint
- No shipped `Schedule` button flow for task-candidate recommendations
- No automatic calendar slot creation from the recommendation
- No whole-day replanning or cross-day planner behavior

**Why this is bounded:**
- Stage 12 Phase 3 shipped as a recommendation-only slice
- It gives immediate placement guidance without mutating calendar state automatically

### 2.2 Placement Service (New)

**File:** `opti/domains/suggestions/placement.py`

**Class:** `PlacementService`

**Methods:**
- `recommend_placement(task: Task, target_date: date, calendar_slots: List[CalendarSlot]) -> dict`
- `_parse_temporal_hints(title: str) -> Optional[TemporalHint]`
- `_find_free_windows(calendar_slots: List[CalendarSlot], duration_minutes: int) -> List[FreeWindow]`
- `_check_rentability(target_date: date, current_time: datetime, free_windows: List[FreeWindow]) -> RentabilityCheck`

**Dependencies:**
- `CalendarRepository` (read-only, no mutations)
- No LLM calls
- Pure deterministic logic

---

## 3. Schema Changes

### 3.1 New Field on `task_candidates`

```sql
ALTER TABLE task_candidates ADD COLUMN placement_json TEXT;
```

**Type:** TEXT (JSON serialized)

**Nullable:** Yes (NULL if placement not computed)

**When populated:**
- During accept-time, after task creation, before returning result
- Only if `estimated_duration_minutes` is not NULL
- Only if placement computation succeeds (fail-open: NULL on error)

**Migration:** `opti/db/migrations/0024_add_placement_json.sql`

---

## 4. Observability Plan

### 4.1 Suppressed Suggestions Log

**Where:** `opti.domains.suggestions.service` logger

**Level:** INFO

**Format:**
```
Suppressed duplicate task candidate: title="Buy bread" reason="exact_title_match" existing_task_id="uuid"
Suppressed duplicate task candidate: title="Buy milk" reason="title_similarity_0.92" existing_task_id="uuid"
Suppressed duplicate within same batch: title="Call dentist"
```

**Metrics (future):**
- Count of suppressed candidates per day
- Suppression rate (suppressed / total generated)
- Most common suppression reasons

### 4.2 Placement Computation Log

**Where:** `opti.domains.suggestions.placement` logger

**Level:** DEBUG

**Format:**
```
Placement computed: task_id="uuid" recommended_start="2026-03-28T14:00:00Z" confidence="high" reason="after_meeting"
Placement failed: task_id="uuid" error="No free windows available"
```

### 4.3 Accept-Time Duplicate Advisory Log

**Where:** `opti.domains.suggestions.task_candidate_service` logger

**Level:** INFO

**Format:**
```
Duplicate advisory triggered: task_id="uuid" similar_task_id="uuid" similarity=0.95
```

---

## 5. Implementation Order

**Recommended sequence:**

### Phase 1: Generation-Time Dedup (Blocking)
**Effort:** 6-8 hours

1. Add deterministic prefilter (exact match + token-overlap/Jaccard similarity)
2. Add same-batch dedup logic
3. Add routine task exemption
4. Add suppression logging
5. Add optional LLM comparison (bounded, fail-open)
6. Update `PlanExplanationService.persist_review_and_candidates()`
7. Write unit tests for dedup logic
8. Write integration test for suppression

**Deliverable:** No duplicate task candidates inserted into DB.

### Phase 2: Accept-Time Duplicate Advisory (Informational)
**Effort:** 4-6 hours

1. Add post-create duplicate detection in `TaskCandidateService.accept_and_materialize()`
2. Add `duplicate_warning` to API response schema
3. Update frontend to show toast notification
4. Add advisory logging
5. Write integration test for advisory flow

**Deliverable:** User sees informational warning after accepting duplicate task.

### Phase 3: Accept-Time Placement (Recommendation)
**Status:** Shipped (bounded recommendation-only slice)

**What shipped:**
1. Added `placement_json` field to `task_candidates` table
2. Implemented `PlacementService` with deterministic logic
3. Added temporal hint parsing
4. Added free window detection
5. Added rentability check
6. Updated `TaskCandidateService.accept_and_materialize()` to compute placement after create
7. Updated API response to include `placement_json`
8. Updated frontend to surface placement recommendation in the current toast/message path
9. Added unit and integration coverage for placement recommendation + persistence

**What did not ship in this phase:**
- No schedule endpoint for task candidates
- No shipped `Schedule` button/create-slot flow in this Stage 12 slice
- No automatic slot creation from `placement_json`

**Deliverable:** User sees a recommended start time when a recommendation can be computed; recommendation is persisted on the candidate and returned in the accept response.

**Explicit current scope:**
- today-only deterministic recommendation scope
- recommendation may be omitted when no safe placement exists
- temporal-hint mismatch currently prefers no recommendation over unsafe fallback

---

## 6. Explicit Limitations (Stage 12)

### What Stage 12 Does NOT Solve

1. **Historical dismissal memory:**
   - No `suggestion_dismissal_history` table in Stage 12
   - Dedup only checks recent tasks (last 7 days) and current pending candidates
   - If user dismissed "Buy bread" 10 days ago, it may be suggested again
   - **Rationale:** Dismissal history adds schema complexity and unclear retention policy; defer to future stage

2. **Cross-day deduplication:**
   - No persistent memory of what was suggested yesterday
   - If user dismissed "Call dentist" yesterday, it may be suggested again today
   - **Workaround:** Generation-time dedup checks existing tasks, so if user accepted yesterday, it won't be suggested again

3. **Semantic relationship detection:**
   - No "related task" detection (e.g., "Buy bread" + "Grocery run")
   - No task attachment or batching suggestions
   - **Defer to:** Stage 13

4. **Whole-day optimization:**
   - Placement is per-task, not holistic day planning
   - No reordering of existing tasks to fit new task
   - **Defer to:** Stage 13

5. **Scheduling/materialization of recommendations:**
   - Placement does **not** create calendar slots automatically
   - No Stage 12 schedule endpoint/button flow shipped in this slice
   - Current surfaced value is recommendation + persistence + toast/message visibility
   - **Rationale:** Keep Stage 12 bounded and reversible while avoiding accidental calendar mutation

---

## 7. API Changes

### 7.1 Accept Task Candidate Response (Updated)

**Endpoint:** `PATCH /api/v1/suggestions/task-candidates/{id}/status`

**Request:**
```json
{
  "status": "accepted"
}
```

**Response (shipped):**
```json
{
  "message": "Task candidate accepted and materialized successfully",
  "candidate": {
    "id": "uuid",
    "text": "Buy bread",
    "priority": "medium",
    "reason_summary": "...",
    "status": "accepted",
    "materialized_task_id": "uuid",
    "estimated_duration_minutes": 30,
    "tags": ["shopping"],
    "placement_json": {
      "recommended_start_time": "2026-03-28T14:00:00Z",
      "confidence": "high",
      "reason": "First available free window after current time",
      "context_hint": null,
      "free_window": {
        "start": "2026-03-28T14:00:00Z",
        "end": "2026-03-28T16:00:00Z"
      }
    },
    "created_at": "2026-03-28T10:00:00Z"
  },
  "task_id": "uuid",
  "task_created": true,
  "duplicate_warning": {
    "detected": false,
    "similar_tasks": []
  }
}
```

**Behavior (shipped):**
- Accept/materialize task candidate
- Run advisory duplicate check post-create
- Compute placement recommendation post-create when duration is present
- Persist `placement_json` on the candidate when recommendation succeeds
- Return `duplicate_warning` and `placement_json` in the accept response

**Not shipped in Stage 12:**
- No `POST /api/v1/suggestions/task-candidates/{id}/schedule` endpoint
- No contract for automatic calendar slot creation from `placement_json`
- No server-side accept-and-schedule combined flow

**Future follow-up:**
- Add an explicit scheduling endpoint only if the product surface really needs recommendation-to-slot materialization

---

## 8. Frontend Changes

### 8.1 Current Shipped Surface

**Task card before accept:**
```
[Task Card]
Buy bread
Reason: You mentioned needing bread
[Accept] [Dismiss]
```

**After accept with duplicate advisory:**
```
[Toast Notification]
✓ Task created: Buy bread
⚠ Similar task exists: "Buy bread from bakery"
[View Similar]
```

**After accept with placement recommendation:**
```
[Toast Notification]
✓ Task created: Buy bread — First available free window (14:00)
[View Task]
```

**What is actually shipped now:**
- Duplicate advisory is surfaced in the existing toast path
- Placement recommendation is surfaced in the existing toast/message path
- The page currently prefers the duplicate advisory toast when a duplicate warning exists
- There is no separate Stage 12 scheduling CTA in the shipped task-candidate flow

### 8.2 Future Scheduling Flow (Not Shipped)

If Stage 12 is later extended beyond recommendation-only scope, a future flow could:
1. Let user explicitly trigger schedule/materialize from a recommendation
2. Call a dedicated scheduling endpoint
3. Create a calendar slot at the recommended time
4. Confirm scheduling in UI

This is intentionally documented as future follow-up, not current behavior.

---

## 9. Testing Strategy

### 9.1 Unit Tests (Shipped)

**Dedup logic:**
- Exact title match detection
- Token-overlap / Jaccard similarity calculation
- Routine task exemption
- Same-batch dedup with stable survivor order
- LLM comparison (mocked)

**Placement logic:**
- Temporal hint parsing
- Free window detection
- Rentability check
- Confidence scoring
- Edge cases (no free windows, late in day, no duration)

### 9.2 Integration Tests (Shipped)

**Generation-time dedup:**
- Generate suggestions with duplicate titles → verify suppression
- Generate suggestions with routine tags → verify exemption
- Generate suggestions with similar titles → verify suppression

**Accept-time advisory:**
- Accept task candidate with duplicate title → verify warning in response
- Accept task candidate with no duplicates → verify no warning

**Accept-time placement:**
- Accept task candidate with duration → verify placement_json populated
- Accept task candidate without duration → verify placement_json is NULL
- Accept task candidate late in day → verify low confidence or no recommendation
- Temporal hint parsed but unsatisfiable → verify no recommendation returned

**Not tested in Stage 12 (not shipped):**
- Schedule endpoint flow
- Calendar slot creation from placement_json
- Any UI button flow for explicit scheduling from recommendation

### 9.3 Manual QA Checklist

- [ ] Generate suggestions with duplicate titles → verify suppression logged
- [ ] Accept duplicate task candidate → verify advisory toast shown
- [ ] Accept task candidate with placement recommendation → verify recommendation appears in toast/message path
- [ ] Accept task late in day → verify low confidence placement or no recommendation
- [ ] Accept task without duration → verify no placement recommendation
- [ ] Accept task with parsed but unsatisfied temporal hint → verify no unsafe fallback recommendation

---

## 10. Rollback Plan

**If Stage 12 causes issues:**

1. **Disable dedup:** Set feature flag `ENABLE_DEDUP=false` in config
2. **Disable placement:** Set feature flag `ENABLE_PLACEMENT=false` in config
3. **Revert migration:** `ALTER TABLE task_candidates DROP COLUMN placement_json;`
4. **Revert code:** Git revert Stage 12 commits

**Data safety:**
- No data loss: suppressed candidates are logged, not deleted
- Placement is advisory only: no auto-mutations
- Accept-time advisory is informational: no blocking

---

## 11. Success Criteria

**Generation-time dedup:**
- [x] Duplicate task candidates are suppressed at generation time
- [x] Obvious duplicates are caught by normalized exact match + token-overlap/Jaccard >80%
- [x] Routine-tagged and deterministic/high-overlap routine matches are exempt from suppression
- [x] Current limitation is explicit for semantic-only differently-worded routines without markers

**Accept-time advisory:**
- [x] Duplicate warning shown in API response when similar task exists
- [x] Frontend displays duplicate advisory in the toast path
- [x] Advisory is post-create only and does not block materialization

**Accept-time placement:**
- [x] Placement recommendation computed for tasks with duration when a safe recommendation exists
- [x] Placement persisted on `task_candidates.placement_json`
- [x] Free windows and temporal hints drive deterministic recommendation behavior
- [x] Rentability can lower confidence for late-day tasks
- [x] Frontend shows recommendation via the current toast/message path
- [x] Current limitation is explicit: no recommendation may be returned when a parsed temporal hint cannot be satisfied safely
- [ ] No schedule/materialize-from-recommendation flow shipped in Stage 12

**Performance / behavior expectations:**
- [x] Dedup remains bounded to recent/current comparison sets
- [x] Placement remains per-task and bounded to current-day recommendation logic

**Observability:**
- [x] Suppression logged at INFO level
- [x] Duplicate advisory logged at INFO level
- [x] Placement failures are fail-open and logged

**Future follow-up (not success criteria for this shipped slice):**
- Explicit scheduling endpoint/button flow
- Cross-day or holistic planner behavior
- Stronger routine identity / semantic routine handling

---

## 12. Final Recommendation

**SHIP** with the following implementation order:

1. **Phase 1:** Generation-time dedup (blocking) — 6-8 hours
2. **Phase 2:** Accept-time duplicate advisory (informational) — 4-6 hours
3. **Phase 3:** Accept-time placement (recommendation) — 10-14 hours

**Total effort:** 20-28 hours (~3-4 days)

**Why this order:**
- Dedup has highest immediate value (prevents duplicate suggestions)
- Advisory is simplest (no transaction complexity)
- Placement is most complex but builds on dedup foundation

**Why SHIP:**
- Contracts are tight and implementation-ready
- Scope is bounded (no dismissal history, no auto-scheduling)
- Deterministic-first approach reduces LLM risk
- Fail-open posture prevents blocking users
- Observability plan enables iteration
- Rollback plan is simple and safe

**Next steps:**
1. Pulse reviews and approves this contract
2. Spawn developer to implement Phase 1 (dedup)
3. QA verifies Phase 1 before moving to Phase 2
4. Iterate through Phases 2-3 sequentially
5. Update `SMART_SUGGESTIONS_PHASED_PLAN.md` with Stage 12 completion status

---

**End of Stage 12 Contract**
