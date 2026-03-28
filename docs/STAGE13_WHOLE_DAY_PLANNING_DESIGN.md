# Stage 13: Day-Context Suggestions & Task Attachment — Design

**Status:** Partially shipped (Phases 1-4 backend complete as of 2026-03-28)  
**Date:** 2026-03-28  
**Context:** Post-Stage 12 (Smart Placement & Deduplication shipped)  
**Author:** architect role

---

## Implementation Status (2026-03-28)

**✅ Shipped (Phases 1-4 backend):**
- Phase 1: DayContext assembly with truthful overlap-safe workload calculation
- Phase 2: Deterministic attachment detection (errand_batch, related_work, event_attached)
- Phase 3: Day-aware acceptance backend with `create_today`, `create_tomorrow`, `attach_to_task` options
- Phase 4: Grouped suggestions backend metadata in daily review API payload

**❌ Not Yet Shipped:**
- Phase 5: Frontend integration (no UI for day context, attachment, or grouped suggestions)
- Phase 6: Optional LLM enhancement (all behavior remains deterministic-only)

**Important clarifications for shipped scope:**
1. `create_tomorrow` is **recommendation metadata only** — does NOT automatically set due_date
2. `attach_to_task` MVP materializes as **independent task + shared batch tag**, NOT parent/subtask
3. `event_attached` grouping is now **end-to-end real** in daily review payloads
4. Grouped acceptance behavior is **NOT yet implemented** — Phase 4 only exposes grouping metadata

---

## Executive Summary

**Problem:** Stage 12 shipped per-task placement recommendations, but users still still need:
1. Suggestion generation that can see the current day context instead of reasoning from an isolated task only
2. Task attachment/grouping for errands and outings
3. Context-aware acceptance that understands current day state

**Stage 13 Goal:** Extend Stage 12 with bounded day-context-aware suggestions and task attachment without building an autonomous scheduler.

**Core Principle:** Recommendation-first, not automatic mutation. Stage 13 extends Stage 12’s placement foundation with day-level context and grouping suggestions, but keeps the user in control.

**What Stage 13 IS:**
- Day-context assembly for smarter suggestions
- Stage 12 generation enriched with `DayContext` fields in the same bounded generation flow
- Task attachment detection (errands → outings, related work)
- Day-aware acceptance behavior (consider remaining time, existing commitments)
- Grouped suggestion presentation (show related tasks together)

**What Stage 13 IS NOT:**
- A replacement for Stage 12 generation with a new autonomous planner
- Autonomous day replanner that moves existing tasks
- Multi-day optimizer
- Route planner for errands
- Automatic task merger without user confirmation

---

## 1. Product Goals

### 1.1 Primary Goals

**G1: Day-Context-Aware Suggestions**
- Keep Stage 12 suggestion generation as the base flow
- Add `DayContext` fields to the same prompt / generation context so suggestions can see the current day state
- Include: pending tasks, calendar events, time remaining, free windows, workload status
- Output stays the same bounded candidate schema used in Stage 12; Stage 13 does not output a full autonomous day plan

**G2: Task Attachment Detection**
- Detect when a new task candidate could be grouped with existing work
- Examples:
  - "Buy bread" → attach to existing "Grocery run" task
  - "Pick up package" → attach to existing "Go to post office" task
  - "Review PR" → attach to existing "Code review block" task or work cluster
- Output: suggestion shows attachment opportunity, user decides

**G3: Day-Aware Acceptance**
- When accepting a task candidate, check whether it still makes sense today
- Consider: current time, remaining free windows, existing commitments
- Output: acceptance may recommend "create tomorrow" if today is overloaded or the task no longer fits

**G4: Grouped Suggestion Presentation**
- Show related task candidates together in UI
- Example: "3 errands detected — consider batching"
- **Shipped status (Phase 4):** grouping metadata exposed in API; grouped acceptance UI not yet implemented

### 1.2 Success Metrics

- [ ] Suggestions consider day context while keeping the same bounded candidate schema as Stage 12
- [ ] Attachment opportunities are detected for >70% of obvious errands/outings
- [ ] Day-aware acceptance recommends tomorrow when today is overloaded or no longer fits
- [ ] Grouped suggestions reduce cognitive load without changing the underlying task model

---

## 2. Non-Goals (Explicit Boundaries)

### 2.1 What Stage 13 Will NOT Do

**NG1: Replace Stage 12 with an Autonomous Planner**
- Stage 13 does NOT replace Stage 12 generation with a separate planning engine
- Stage 13 does NOT emit a full autonomous day plan
- Stage 13 does NOT rewrite existing commitments during suggestion generation

**NG2: Autonomous Day Replanning**
- Stage 13 does NOT automatically move existing tasks to new times
- Stage 13 does NOT reorder calendar events
- Rationale: too risky, too complex, user must stay in control

**NG3: Multi-Day Planning**
- Stage 13 scope: single day only (today or selected date)
- No cross-day optimization, no week-level planning
- Rationale: keep scope bounded, defer to future stage

**NG4: Route Optimization**
- Stage 13 does NOT compute optimal errand routes
- Simple batching detection only (same location/context heuristic)
- Rationale: route planning is a separate domain, out of scope

**NG5: Automatic Task Merging**
- Stage 13 does NOT automatically merge tasks without user confirmation
- Attachment is always a suggestion, never automatic
- Rationale: user must control task structure

**NG6: Energy Level Tracking**
- Stage 13 does NOT track user energy levels over time
- No energy model or persistent energy state in Stage 13
- Rationale: separate feature, defer to future

**NG7: Automatic Scheduling from Recommendations**
- Stage 13 does NOT create calendar slots automatically
- Placement remains recommendation-only (Stage 12 posture)
- Rationale: keep Stage 13 bounded to suggestion quality and materialization choice, not irreversible scheduling

**NG8: Parent/Subtask Materialization in MVP**
- Stage 13 grouped acceptance does NOT create parent tasks or subtasks
- Grouping materializes as independent tasks with shared batch tags only
- Rationale: no schema expansion until the lightweight model proves insufficient

---

## 3. Acceptance Semantics (What Accept Means in Stage 13)

### 3.1 Task Candidate Acceptance Flow

**Stage 12 behavior (current):**
1. User clicks "Accept" on task candidate
2. System creates task with enrichment (duration, tags)
3. System computes placement recommendation
4. System shows toast with recommendation
5. User manually schedules if desired

**Stage 13 enhancement:**
1. User clicks "Accept" on task candidate
2. System assembles day context and computes deterministic rentability
3. System detects deterministic attachment opportunities
4. System presents explicit materialization options:
   - **Option A:** `create_today`
   - **Option B:** `create_tomorrow`
   - **Option C:** `attach_to_task: [title]` (only when threshold is met)
5. System marks one option as the recommendation, but the user still chooses
6. System materializes exactly the user-selected option

**Key difference:** Stage 13 acceptance is context-aware and may offer multiple materialization paths, but user override remains explicit.

### 3.2 Grouped Acceptance Flow

**Planned for Stage 13 Phase 5 (not yet implemented as of 2026-03-28):**
- User will be able to select multiple related task candidates
- System will show grouped acceptance UI: "Accept 3 errands as a batch?"
- User confirms, system creates **N independent tasks** (one per accepted candidate)
- All created tasks receive the same shared batch tag, e.g. `batch-errands-2026-03-28`
- Placement recommendations are still computed per created task; grouping is a presentation / batching aid, not a parent-task structure

**Current status (Phase 4 shipped):**
- Grouping metadata (`task_candidate_groups`) is exposed in daily review API payload
- Acceptance flow remains single-candidate only
- No grouped acceptance UI exists yet

**Stage 13 MVP contract:** grouped acceptance does **not** create a parent task or subtasks.

**Future work (not Stage 13):** a real parent/subtask relationship model may be explored later if shared tags prove insufficient.

**Rationale:** reduce decision fatigue, keep materialization simple and reversible, and avoid premature schema expansion.

---

## 4. Day-Context Assembly Inputs

### 4.1 Data Sources for Day-Context Suggestions

**Existing data (already available):**
- Pending tasks (from `tasks` table)
- Calendar events (from `calendar_slots` table)
- Task candidates (from `task_candidates` table)
- Current time and date

**New computed data for Stage 13:**
- Attachment opportunities (derived, not persisted)
- Day-level workload summary (total estimated work vs available time)
- Deterministic rentability status and option recommendations

### 4.2 Day Context Schema

```python
@dataclass
class DayContext:
    """Full day context for suggestions and accept-time recommendations."""
    target_date: date
    current_time: datetime

    # Time analysis
    total_minutes_in_day: int  # e.g. 720 (09:00-21:00)
    calendar_occupied_minutes: int
    available_free_minutes: int
    remaining_free_minutes: int  # from current_time to end of day

    # Task analysis
    pending_tasks: list[Task]
    total_pending_work_minutes: int
    high_priority_pending_count: int

    # Calendar analysis
    calendar_slots: list[CalendarSlot]
    next_event: CalendarSlot | None
    free_windows: list[FreeWindow]

    # Workload assessment
    workload_ratio: float  # total_pending_work_minutes / max(available_free_minutes, 1)
    rentability_status: str  # "rentable", "tight", "overloaded"
    candidate_fits_today: bool

    # Deterministic acceptance thresholds
    attachment_recommendation_threshold: float  # 0.80
    attachment_auto_offer_threshold: float  # 0.90

    # Context hints
    has_morning_free_time: bool
    has_afternoon_free_time: bool
    has_evening_free_time: bool
```

### 4.3 Context Assembly Service

**New service:** `DayContextService`

**Responsibilities:**
- Assemble full day context from multiple data sources
- Compute workload ratio and rentability status
- Identify free windows and time-of-day availability
- Provide context to Stage 12 generation inputs and Stage 13 acceptance flows

**Key methods:**
```python
async def assemble_day_context(target_date: date) -> DayContext
async def check_rentability(task_duration: int, context: DayContext) -> RentabilityResult
async def find_attachment_opportunities(task: Task, context: DayContext) -> list[AttachmentOpportunity]
```

### 4.4 Deterministic Rentability / Acceptance Thresholds

**Workload status is deterministic and target-date-specific:**
- `rentable`: `workload_ratio < 0.90`
- `tight`: `0.90 <= workload_ratio <= 1.20`
- `overloaded`: `workload_ratio > 1.20`

Where:
- `workload_ratio = total_pending_work_minutes / max(available_free_minutes, 1)`
- `candidate_fits_today = task_duration_minutes <= remaining_free_minutes`
- `meaningful_today_floor = 30` minutes of remaining free time after `current_time`

**Offer contract at accept time:**

1. **Offer `create_today`**
   - always available as an explicit user override
   - system marks it as the **recommended default** only when:
     - `rentability_status == "rentable"`, and
     - `candidate_fits_today is True`

2. **Offer `create_tomorrow`**
   - always available when target date is today
   - system marks it as the **recommended default** when either:
     - `rentability_status == "overloaded"`, or
     - `candidate_fits_today is False`, or
     - `remaining_free_minutes < meaningful_today_floor`

3. **Offer `attach_to_task`**
   - only shown when at least one attachment opportunity meets the surfacing threshold
   - surfaced if `attachment_confidence >= 0.80`
   - marked as the **recommended default** only if:
     - top opportunity has `attachment_confidence >= 0.90`, and
     - attachment type is deterministic (`errand_batch`, `related_work`, or `event_attached`), and
     - attachment does not require any schema mutation beyond normal task creation + shared batch tag

**User-control rule:** recommendations never block other options. The system recommends; the user chooses.

### 4.5 Suggestion Generation Contract

Stage 13 does **not** replace Stage 12 generation with a new planner.

**Canonical contract:**
- Stage 12 generation remains the base flow
- Stage 13 adds `DayContext` fields to the same generation context / prompt inputs
- Output schema remains the same bounded candidate list used in Stage 12
- Stage 13 may improve candidate ranking / reasoning, but it does not emit a full autonomous day plan or rewrite existing commitments

---

## 5. Attachment / Grouping Model

### 5.1 Attachment Types

**Type 1: Errand Batching**
- Detect tasks that require leaving home
- Keywords: `buy`, `pick up`, `get`, `shop`, `post office`, `bank`, `pharmacy`
- Group by: location/context proximity via simple heuristic, not route optimization
- Example: "Buy bread" + existing "Grocery run"

**Type 2: Related Work**
- Detect tasks with similar context/tags
- Example: "Review PR #123" + existing "Code review block"
- Group by: shared tags, similar titles, same project reference

**Type 3: Event-Attached Tasks**
- Detect tasks that should happen before/after a calendar event
- Example: "Prepare slides" → attach to "Team meeting" context
- Group by: temporal hint + event matching (reusing Stage 12 temporal logic)

### 5.2 Attachment Detection Logic

**Deterministic rules (Stage 13 MVP):**

1. **Errand detection**
   - task title contains errand keywords, or
   - task has `shopping` / `errand` tag, and
   - estimated duration < 60 minutes

2. **Location / context matching**
   - simple keyword matching only
   - examples:
     - `grocery` ↔ `grocery store`, `supermarket`
     - `post office` ↔ `mail`, `package`

3. **Related work detection**
   - shared tags (at least 2 common tags), or
   - title similarity > 60% token overlap, or
   - same project reference

4. **Confidence scoring**
   - deterministic score normalized to `0.0 .. 1.0`
   - only `>= 0.80` is surfaced as an attachment option
   - only `>= 0.90` may be marked as the recommended default

**LLM-assisted detection (optional, bounded):**
- only for ambiguous cases after deterministic prefilter
- max 10 tasks per LLM call
- timeout: 3 seconds
- fallback: no attachment if LLM fails
- LLM can raise confidence for display, but Stage 13 defaults should remain deterministic-first

### 5.3 Attachment Materialization

**Stage 13 MVP contract: Shared Tag only**
- Create independent tasks with a shared tag
- Tag format: `batch-{type}-{date}` (e.g. `batch-errands-2026-03-28`)
- No schema change needed
- Grouped acceptance and task attachment both use this lightweight materialization pattern in MVP

**Not in Stage 13 MVP:**
- parent task creation
- subtask creation
- `tasks.parent_task_id`
- task relationship tables for grouping materialization

**Future consideration only:** if shared tags prove insufficient, parent/subtask relationships can be designed in a later stage.

---

## 6. Deterministic vs LLM Responsibilities

### 6.1 Deterministic (Always)

**Day context assembly:**
- time calculations (available minutes, workload ratio)
- free window detection
- rentability checks
- calendar event parsing

**Attachment detection (primary):**
- errand keyword matching
- tag-based grouping
- title similarity (token overlap)
- temporal hint parsing (Stage 12 logic)
- confidence thresholding for surfaced options

**Acceptance flow:**
- option presentation contract (`create_today`, `create_tomorrow`, `attach_to_task`)
- recommended default selection
- materialization (create task, update tags)
- placement recommendation (Stage 12 logic)

### 6.2 LLM-Assisted (Optional, Bounded)

**Day-context-enhanced suggestion generation:**
- input: Stage 12 suggestion-generation inputs plus day context (tasks, calendar, metrics)
- output: the same bounded task-candidate schema as Stage 12, with better day-aware reasoning
- bounded: max 10 candidates, 10-second timeout
- fallback: Stage 12 generation logic without `DayContext` enhancement

**Attachment detection (secondary):**
- input: task candidate + existing tasks (max 10)
- output: attachment recommendation with confidence / rationale
- bounded: 3-second timeout
- fallback: deterministic rules only

**Grouped suggestion reasoning:**
- input: multiple task candidates
- output: grouping suggestions with rationale
- bounded: max 5 groups, 5-second timeout
- fallback: no grouping (show individually)

### 6.3 Fail-Open Posture

**All LLM calls in Stage 13 are fail-open:**
- If LLM times out or fails, fall back to deterministic logic
- Never block user action on LLM availability
- Log failures for observability, but do not surface raw errors to user

---

## 7. Data / Contracts / Schema Implications

### 7.1 Schema Posture

**No schema changes required for Stage 13 MVP.**

**Rationale:**
- Attachment via shared tags (no new columns)
- Day context is computed on the fly (no persistence)
- Grouped acceptance creates normal independent tasks with a shared batch tag

**Future consideration:**
- Add `tasks.parent_task_id` for subtask relationships (Stage 14+ only if shared tags are insufficient)
- Add `tasks.location_hint` for better errand batching (Stage 14+)

### 7.2 API Contract Changes

**New endpoint (optional):**
```
GET /api/v1/suggestions/day-context/{date}
```

**Response:**
```json
{
  "target_date": "2026-03-28",
  "current_time": "2026-03-28T14:00:00Z",
  "available_free_minutes": 180,
  "remaining_free_minutes": 120,
  "workload_ratio": 1.05,
  "rentability_status": "tight",
  "pending_tasks_count": 8,
  "high_priority_pending_count": 3,
  "recommended_accept_default": "create_today"
}
```

**Updated endpoint:**
```
PATCH /api/v1/suggestions/task-candidates/{id}/status
```

**Request (new options):**
```json
{
  "status": "accepted",
  "materialization_option": "create_today" | "create_tomorrow" | "attach_to_task",
  "attach_to_task_id": "uuid"
}
```

**Response (enhanced):**
```json
{
  "message": "Task candidate accepted and materialized successfully",
  "candidate": { "id": "uuid" },
  "task_id": "uuid",
  "task_created": true,
  "materialization_option": "create_today",
  "recommended_option": "create_tomorrow",
  "attachment_opportunities": [
    {
      "task_id": "uuid",
      "task_title": "Grocery run",
      "attachment_type": "errand_batch",
      "confidence": 0.92
    }
  ],
  "day_context_warning": {
    "detected": true,
    "reason": "Day is overloaded (workload ratio: 1.35)",
    "suggestion": "Consider creating this for tomorrow"
  }
}
```

**Contract note:** `recommended_option` is advisory only; the chosen `materialization_option` is authoritative.

---

## 8. UI / API Implications

### 8.1 Frontend Changes

**SuggestionsPage.vue enhancements:**

1. **Grouped task candidate display**
   - show related candidates together
   - example: "3 errands detected"
   - bulk accept button: "Accept all 3 as batch"

2. **Acceptance modal (new)**
   - when user clicks "Accept", show modal with options:
     - "Create task for today" (recommended when day is rentable and task fits today)
     - "Create task for tomorrow" (recommended when today is overloaded / no longer fits)
     - "Attach to: [existing task]" (only when attachment confidence threshold is met)
   - modal explicitly labels the recommendation, but all available options remain user-selectable
   - user selects option, confirms

3. **Day context indicator**
   - show workload status at top of page
   - example: "Today: 8 pending tasks, 2 hours free time remaining"
   - color-coded: green (`rentable`), yellow (`tight`), red (`overloaded`)

4. **Attachment visualization**
   - when attachment is suggested, show link to existing task
   - example: "Could be batched with: Grocery run"

### 8.2 API Changes Summary

**New endpoints:**
- `GET /api/v1/suggestions/day-context/{date}` (optional)

**Updated endpoints:**
- `PATCH /api/v1/suggestions/task-candidates/{id}/status` (add materialization options)

**Response enhancements:**
- add `attachment_opportunities` to accept response
- add `day_context_warning` to accept response
- add `recommended_option` to make recommendation vs user choice explicit

---

## 9. Observability

### 9.1 Logging

**New log events:**

```
INFO: Day context assembled: date=2026-03-28 workload_ratio=1.05 rentability=tight
INFO: Attachment opportunity detected: task_candidate_id=uuid attach_to_task_id=uuid type=errand_batch confidence=0.92
INFO: Day-aware acceptance: task_candidate_id=uuid recommended_option=create_tomorrow chosen_option=create_today reason=overloaded
INFO: Grouped acceptance: task_candidate_ids=[uuid1,uuid2,uuid3] batch_type=errands materialization=independent_tasks_with_shared_tag
```

**Failure logging:**
```
WARNING: LLM attachment detection failed: timeout after 3s (fail-open)
WARNING: Day context assembly incomplete: calendar_slots query failed (using partial context)
```

### 9.2 Metrics (Future)

**Suggested metrics for Stage 13:**
- attachment detection rate
- attachment acceptance rate
- day-aware acceptance recommendation distribution
- grouped acceptance rate
- workload ratio distribution
- override rate (`recommended_option != materialization_option`)

---

## 10. Rollout Order / Subphases

### Phase 1: Day Context Assembly (Foundation)
**Effort:** 8-12 hours

**Scope:**
1. Implement `DayContextService`
2. Add day context assembly logic (time calculations, workload ratio)
3. Add deterministic rentability checks
4. Add free window detection (reuse Stage 12 logic)
5. Write unit tests for day context assembly

**Deliverable:** day context can be computed for any date.

**Validation:**
- unit tests pass
- day context assembly completes in <100ms
- workload ratio calculation is accurate
- thresholds classify `rentable` / `tight` / `overloaded` correctly

### Phase 2: Attachment Detection (Deterministic)
**Effort:** 10-14 hours

**Scope:**
1. Implement `AttachmentDetectionService`
2. Add errand detection (keyword matching)
3. Add related work detection (tag matching, title similarity)
4. Add event-attached task detection (temporal hint matching)
5. Add deterministic confidence scoring
6. Write unit tests for attachment detection

**Deliverable:** attachment opportunities can be detected for task candidates.

**Validation:**
- unit tests pass
- errand detection works for >70% of obvious errands
- surfaced suggestions only appear at `confidence >= 0.80`
- default attach recommendation appears only at `confidence >= 0.90`

### Phase 3: Day-Aware Acceptance (Backend)
**Effort:** 12-16 hours

**Scope:**
1. Update `TaskCandidateService.accept_and_materialize()`
2. Add day context check before materialization
3. Add materialization options (`create_today`, `create_tomorrow`, `attach_to_task`)
4. Add attachment materialization logic (shared tag approach only)
5. Update API response to include attachment opportunities, recommended option, and day context warning
6. Write integration tests for day-aware acceptance

**Deliverable:** task candidate acceptance considers day context and offers deterministic options.

**Validation:**
- integration tests pass
- overloaded day recommends `create_tomorrow`
- today remains user-selectable as an override
- attachment opportunities are returned only when threshold is met

### Phase 4: Grouped Suggestions (Backend)
**Effort:** 8-12 hours

**Scope:**
1. Update suggestion-generation response shaping with grouping metadata
2. Add grouping detection for task candidates (errand batching, related work)
3. Add grouped suggestion metadata to daily review
4. Update API response to include grouping information
5. Write integration tests for grouped suggestions

**Deliverable:** task candidates are grouped when appropriate.

**Validation:**
- integration tests pass
- errand candidates are grouped together
- related-work candidates are grouped together
- grouping metadata does not change candidate materialization model

### Phase 5: Frontend Integration
**Effort:** 14-18 hours

**Scope:**
1. Add day context indicator to SuggestionsPage
2. Add grouped task candidate display
3. Add acceptance modal with materialization options and explicit recommendation label
4. Add attachment visualization
5. Add bulk accept button for grouped candidates
6. Update toast notifications for day-aware acceptance
7. Write frontend tests

**Deliverable:** user can see and interact with day-aware suggestions.

**Validation:**
- frontend tests pass
- day context indicator shows correct status
- acceptance modal offers correct options
- grouped candidates display correctly
- bulk accept creates independent tasks with a shared tag

### Phase 6: LLM Enhancement (Optional)
**Effort:** 6-8 hours

**Scope:**
1. Add DayContext fields to the existing Stage 12 generation prompt / context
2. Add bounded LLM-assisted attachment detection for ambiguous cases
3. Add bounded LLM-assisted grouping rationale
4. Add timeout and fallback logic
5. Write tests for LLM enhancement

**Deliverable:** LLM improves suggestion quality and ambiguous grouping detection without changing the Stage 12 output contract.

**Validation:**
- LLM calls timeout correctly (3-10s by use case)
- fallback to deterministic logic works
- output schema remains unchanged

**Total estimated effort:** 58-80 hours (~7-10 days)

**Recommended rollout:** Phases 1-5 are MVP, Phase 6 is optional enhancement.

---

## 11. Key Risks and Mitigations

### Risk 1: Day Context Assembly is Slow
**Impact:** acceptance flow feels sluggish  
**Likelihood:** Medium  
**Mitigation:**
- cache day context for current date (TTL: 5 minutes)
- compute day context during suggestion generation when possible
- optimize queries (indexes on `tasks.status`, `calendar_slots.start_time`)

### Risk 2: Attachment Detection is Too Aggressive
**Impact:** user sees too many attachment suggestions  
**Likelihood:** Medium  
**Mitigation:**
- surface only `confidence >= 0.80`
- recommend attach only at `confidence >= 0.90`
- make attachment suggestions dismissible
- track override / acceptance rate

### Risk 3: Grouped Acceptance is Confusing
**Impact:** user does not understand what "batch" means  
**Likelihood:** Low  
**Mitigation:**
- show clear preview of what will be created
- state explicitly: "Creates 3 separate tasks with a shared batch tag"
- grouped acceptance remains optional

### Risk 4: Day-Aware Acceptance Blocks User
**Impact:** user wants today, system suggests tomorrow  
**Likelihood:** Low  
**Mitigation:**
- always offer `create_today` as an explicit override
- recommendations are advisory only
- log override rate to tune thresholds later

### Risk 5: Scope Drifts into Planner Fantasy
**Impact:** implementation balloons and delays handoff  
**Likelihood:** Medium  
**Mitigation:**
- keep Stage 12 generation flow as the base
- keep output schema unchanged
- reject parent/subtask work in Stage 13 MVP
- reject automatic scheduling / replanning in Stage 13 MVP

---

## 12. Success Criteria

### Must-Have (MVP)

- [ ] Day context can be assembled for any date
- [ ] Workload ratio and rentability status are computed correctly
- [ ] Attachment opportunities are detected for obvious errands (>70% accuracy)
- [ ] Day-aware acceptance offers correct materialization options
- [ ] `create_today` / `create_tomorrow` recommendation follows the deterministic thresholds
- [ ] `attach_to_task` is surfaced only at `confidence >= 0.80`
- [ ] Grouped suggestions display correctly in UI
- [ ] Bulk accept creates independent tasks with a shared tag
- [ ] Acceptance modal makes recommendation vs user choice explicit

### Nice-to-Have (Post-MVP)

- [ ] LLM-assisted attachment detection improves ambiguous-case accuracy
- [ ] LLM-assisted grouping rationale is useful
- [ ] Day context is cached for performance
- [ ] Attachment acceptance rate is >50%
- [ ] Grouped acceptance reduces individual accept actions by >30%

---

## 13. What Should NOT Be Attempted in Stage 13

1. Replace Stage 12 generation with a separate autonomous planner
2. Emit a full autonomous day plan instead of bounded candidates
3. Autonomous day replanning of existing tasks/events
4. Multi-day planning
5. Route optimization / geocoding
6. Automatic task merging
7. Parent/subtask schema in MVP
8. Automatic scheduling from recommendations
9. Cross-day suggestion carryover memory
10. Mobile-specific UI

---

## 14. Files / Surfaces Likely to Change

### Backend

**New files:**
- `opti/domains/suggestions/day_context_service.py`
- `opti/domains/suggestions/attachment_detection_service.py`

**Modified files:**
- `opti/domains/suggestions/models.py` — add `DayContext`, `AttachmentOpportunity`
- `opti/domains/suggestions/service.py` — add `DayContext` to generation context
- `opti/domains/suggestions/task_candidate_service.py` — add day-aware acceptance logic
- `opti/api/v1/suggestions.py` — add day context endpoint, update accept endpoint
- `opti/domains/suggestions/repository.py` — add queries for attachment detection if needed

**Tests:**
- `tests/unit/domains/suggestions/test_day_context_service.py`
- `tests/unit/domains/suggestions/test_attachment_detection_service.py`
- `tests/integration/api/test_day_aware_acceptance.py`
- `tests/integration/api/test_grouped_suggestions.py`

### Frontend

**Modified files:**
- `opti-frontend/src/pages/SuggestionsPage.vue`
- `opti-frontend/src/stores/suggestions.ts`
- `opti-frontend/src/api/suggestions.ts`
- `opti-frontend/src/features/suggestions/TaskCandidateCard.vue`
- `opti-frontend/src/components/suggestions/AcceptanceModal.vue` (new)
- `opti-frontend/src/components/suggestions/DayContextIndicator.vue` (new)

---

## 15. Recommended Implementation Order

1. **Phase 1: Day Context Assembly** — foundation
2. **Phase 2: Attachment Detection** — deterministic rules + confidence scoring
3. **Phase 3: Day-Aware Acceptance** — backend + API changes
4. **Phase 4: Grouped Suggestions** — response metadata + grouping presentation data
5. **Phase 5: Frontend Integration** — user-facing flow
6. **Phase 6: LLM Enhancement** — optional, bounded enhancement

**Critical path:** Phases 1-5. Phase 6 is independent and optional.

---

## 16. Explicit Boundaries and Non-Goals (Summary)

**Stage 13 IS:**
- Day-context assembly for smarter suggestions
- Stage 12 generation enriched with `DayContext`
- Task attachment detection (errands, related work, event-attached)
- Day-aware acceptance with explicit materialization options
- Grouped suggestion presentation

**Stage 13 IS NOT:**
- a new autonomous planner
- a full day-plan generator
- multi-day optimizer
- route planner
- automatic task merger
- parent/subtask materialization in MVP
- automatic scheduler

**Stage 13 keeps these Stage 12 principles:**
- recommendation-first, not automatic mutation
- bounded operator surfaces, safe defaults
- deterministic-first where possible
- fail-open posture for LLM calls
- user stays in control

---

## 17. Next Steps

1. Pulse reviews and approves this design
2. Critic verifies the bounded contract and ambiguity cleanup
3. Developer implements Phase 1 (Day Context Assembly)
4. QA verifies Phase 1 before moving to Phase 2
5. Iterate through Phases 2-5 sequentially
6. Decide on Phase 6 based on Phases 1-5 results
7. Update `SMART_SUGGESTIONS_PHASED_PLAN.md` when Stage 13 ships

---

**End of Stage 13 Design**
