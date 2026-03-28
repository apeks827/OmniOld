# Stage 13: Implementation Plan — Day-Context Suggestions & Task Attachment

**Status:** Phases 1-4 backend complete (2026-03-28); Phases 5-6 remain future work  
**Date:** 2026-03-28  
**Context:** Post-Stage 12 (Smart Placement & Deduplication shipped)  
**Canonical Design:** `STAGE13_WHOLE_DAY_PLANNING_DESIGN.md`

---

## Shipped Scope (Phases 1-4)

**Phase 1: DayContext Assembly (✅ complete)**
- `DayContextService` implemented with overlap-safe workload calculation
- Deterministic rentability thresholds working
- Integrated into suggestion generation flow

**Phase 2: Attachment Detection (✅ complete)**
- `AttachmentDetectionService` implemented
- Errand batch, related work, event-attached detection working
- Confidence thresholds enforced

**Phase 3: Day-Aware Acceptance Backend (✅ complete)**
- `DayAwareAcceptanceService` implemented
- API accepts `materialization_option` and `attach_to_task_id` parameters
- Returns `recommended_option`, `attachment_opportunities`, `day_context_warning`
- **Important:** `create_tomorrow` is recommendation metadata only, NOT automatic due-date scheduling
- **Important:** `attach_to_task` MVP materializes as independent task + shared batch tag, NOT parent/subtask

**Phase 4: Grouped Suggestions Backend (✅ complete, presentation-only)**
- `GroupingService` implemented
- Daily review API payload includes `task_candidate_groups` metadata
- **Important:** grouped acceptance behavior is NOT yet implemented; Phase 4 only exposes metadata

---

## Remaining Work (Phases 5-6)

**Phase 5: Frontend Integration (❌ not started)**
- UI for day context indicator
- UI for attachment visualization
- UI for grouped suggestion display
- UI for bulk grouped acceptance

**Phase 6: Optional LLM Enhancement (❌ not started)**
- LLM-assisted attachment detection for ambiguous cases
- Day-context-enhanced generation prompt

---

## Implementation Posture

Stage 13 is an extension of Stage 12, not a replacement for it.

**Implementation contract:**
- Stage 12 generation remains the base flow
- Stage 13 adds `DayContext` fields to the same generation context / prompt inputs
- Output schema remains the same bounded candidate list as Stage 12
- Accept flow becomes more context-aware, but user override remains explicit
- Grouped acceptance creates independent tasks with shared batch tags
- Parent/subtask materialization is out of scope for Stage 13 MVP

---

## Phase 1: Day Context Assembly (Foundation)

**Effort:** 8-12 hours  
**Priority:** Critical path foundation  
**Dependencies:** None

### Scope

1. **Create `DayContextService`**
   - File: `opti/domains/suggestions/day_context_service.py`
   - Responsibility: assemble day context from tasks, calendar, and current time

2. **Implement Day Context Model**
   - File: `opti/domains/suggestions/models.py`
   - Add `DayContext` dataclass with deterministic threshold fields

3. **Core Methods**
   ```python
   async def assemble_day_context(target_date: date) -> DayContext
   async def compute_workload_ratio(context: DayContext) -> float
   async def check_rentability(context: DayContext) -> RentabilityStatus
   ```

4. **Time Calculations**
   - total minutes in day (business window: 09:00-21:00)
   - calendar occupied minutes
   - available free minutes
   - remaining free minutes (from current time)

5. **Task Analysis**
   - count pending tasks
   - sum estimated work minutes
   - count high-priority tasks

6. **Deterministic Thresholds**
   - `rentable`: `workload_ratio < 0.90`
   - `tight`: `0.90 <= workload_ratio <= 1.20`
   - `overloaded`: `workload_ratio > 1.20`
   - `meaningful_today_floor = 30` minutes

### Deliverables

- [x] `DayContextService` class implemented
- [x] `DayContext` model defined
- [x] Unit tests for day context assembly
- [x] Unit tests for workload ratio calculation
- [x] Unit tests for rentability checks

### Validation

```bash
uv run pytest tests/unit/domains/suggestions/test_day_context_service.py -v
```

**Expected:**
- all tests pass
- day context assembly completes in <100ms
- thresholds classify `rentable` / `tight` / `overloaded` correctly

---

## Phase 2: Attachment Detection (Deterministic)

**Effort:** 10-14 hours  
**Priority:** High value  
**Dependencies:** None

### Scope

1. **Create `AttachmentDetectionService`**
   - File: `opti/domains/suggestions/attachment_detection_service.py`
   - Responsibility: detect attachment opportunities for task candidates

2. **Implement Attachment Models**
   - File: `opti/domains/suggestions/models.py`
   - Add `AttachmentOpportunity` dataclass
   - Add `AttachmentType` enum (`errand_batch`, `related_work`, `event_attached`)

3. **Errand Detection**
   - keyword matching: `buy`, `pick up`, `get`, `shop`, `post office`, `bank`, `pharmacy`
   - tag matching: `shopping`, `errand`
   - duration check: `< 60 minutes`

4. **Related Work Detection**
   - shared tags (at least 2 common tags)
   - title similarity `> 60%` token overlap
   - same project reference

5. **Event-Attached Detection**
   - reuse Stage 12 temporal hint parsing
   - match to calendar events

6. **Confidence Threshold Contract**
   - surface `attach_to_task` only when `confidence >= 0.80`
   - recommend `attach_to_task` by default only when `confidence >= 0.90`

### Deliverables

- [x] `AttachmentDetectionService` class implemented
- [x] `AttachmentOpportunity` model defined
- [x] Unit tests for errand detection
- [x] Unit tests for related work detection
- [x] Unit tests for event-attached detection
- [x] Unit tests for confidence threshold behavior

### Validation

```bash
uv run pytest tests/unit/domains/suggestions/test_attachment_detection_service.py -v
```

**Expected:**
- all tests pass
- errand detection works for >70% of obvious errands
- suggestions below `0.80` are not surfaced as attach options
- only `>= 0.90` may become the default recommended attach option

---

## Phase 3: Day-Aware Acceptance (Backend)

**Effort:** 12-16 hours  
**Priority:** Critical path  
**Dependencies:** Phase 1, Phase 2

### Scope

1. **Update `TaskCandidateService.accept_and_materialize()`**
   - add day context check before materialization
   - add attachment detection before materialization
   - add materialization options to method signature

2. **Add Materialization Options**
   - `create_today`
   - `create_tomorrow`
   - `attach_to_task`

3. **Acceptance Recommendation Contract**
   - `create_today` is always available as explicit user override
   - `create_today` is the recommended default only when:
     - status is `rentable`, and
     - task fits remaining free time
   - `create_tomorrow` is recommended when:
     - status is `overloaded`, or
     - task no longer fits today, or
     - remaining free time is below 30 minutes
   - `attach_to_task` is shown only when threshold is met

4. **Attachment Materialization Logic**
   - shared tag approach only: `batch-{type}-{date}`
   - no parent task creation
   - no subtask creation

5. **Update API Endpoint**
   - File: `opti/api/v1/suggestions.py`
   - Endpoint: `PATCH /api/v1/suggestions/task-candidates/{id}/status`
   - Add request fields: `materialization_option`, `attach_to_task_id`
   - Add response fields: `recommended_option`, `attachment_opportunities`, `day_context_warning`

### Deliverables

- [x] `TaskCandidateService.accept_and_materialize()` updated
- [x] materialization options implemented (`create_today`, `create_tomorrow`, `attach_to_task`)
- [x] recommendation contract implemented (deterministic thresholds)
- [x] shared-tag attachment materialization implemented (independent task + batch tag, no parent/subtask)
- [x] API endpoint updated (`materialization_option`, `attach_to_task_id`, `recommended_option`, `attachment_opportunities`)
- [x] integration tests for day-aware acceptance

**Important shipped behavior:**
- `create_tomorrow` is **recommendation metadata only** — does NOT automatically set `due_date` on created task
- `attach_to_task` materializes as **independent task + shared batch tag**, NOT parent/subtask relationship

### Validation

```bash
uv run pytest tests/integration/api/test_day_aware_acceptance.py -v
```

**Expected:**
- all tests pass
- overloaded day recommends `create_tomorrow`
- `create_today` remains available as user override
- attachment opportunities are returned only above threshold
- `attach_to_task` creates an independent task with shared batch tag

---

## Phase 4: Grouped Suggestions (Backend)

**Effort:** 8-12 hours  
**Priority:** Medium  
**Dependencies:** Phase 2

### Scope

1. **Update Suggestion Response Shaping**
   - add grouping detection for task candidates
   - group by errand batch, related work, event-attached context

2. **Add Grouping Metadata**
   - File: `opti/domains/suggestions/models.py`
   - Add `TaskCandidateGroup` model
   - Fields: `group_id`, `group_type`, `candidate_ids`, `group_reason`

3. **Grouping Logic**
   - detect errands: group all errand candidates together
   - detect related work: group candidates with shared tags/context
   - detect event-attached: group candidates with same event reference

4. **Materialization Contract for Grouped Accept**
   - grouped accept creates N independent tasks
   - all created tasks receive one shared batch tag
   - no parent task
   - no subtasks

5. **Update API Response**
   - add `task_candidate_groups` field to daily review response

### Deliverables

- [x] grouping detection implemented
- [x] `TaskCandidateGroup` model defined
- [x] API response includes grouping metadata (`task_candidate_groups` in daily review payload)
- [x] integration tests for grouped suggestions
- [x] integration tests verify grouped metadata does NOT change single-candidate acceptance contract

**Important shipped behavior:**
- Phase 4 exposes `task_candidate_groups` metadata in daily review API payload
- Grouped acceptance behavior is **NOT yet implemented** — acceptance remains single-candidate only
- `event_attached` grouping is now end-to-end real in daily review payloads when calendar slots exist

### Validation

```bash
uv run pytest tests/integration/api/test_grouped_suggestions.py -v
```

**Expected:**
- all tests pass
- errand candidates are grouped together
- related work candidates are grouped together
- grouped accept creates independent tasks with a shared tag
- no parent/subtask structures are created

---

## Phase 5: Frontend Integration

**Effort:** 14-18 hours  
**Priority:** Critical path  
**Dependencies:** Phase 3, Phase 4

### Scope

1. **Add Day Context Indicator**
   - `opti-frontend/src/components/suggestions/DayContextIndicator.vue`
   - color-coded: green (`rentable`), yellow (`tight`), red (`overloaded`)
   - show pending tasks count and remaining free time

2. **Add Grouped Task Candidate Display**
   - `opti-frontend/src/pages/SuggestionsPage.vue`
   - show group header such as `3 errands detected`
   - add bulk accept button

3. **Add Acceptance Modal**
   - `opti-frontend/src/components/suggestions/AcceptanceModal.vue`
   - show materialization options
   - explicitly mark the recommended option
   - keep user override explicit

4. **Add Attachment Visualization**
   - `opti-frontend/src/features/suggestions/TaskCandidateCard.vue`
   - show attachment opportunity and confidence-backed recommendation

5. **Update Suggestions Store**
   - `opti-frontend/src/stores/suggestions.ts`
   - add day context state
   - update accept logic for materialization options
   - add grouped acceptance method

### Deliverables

- [ ] `DayContextIndicator.vue` created
- [ ] `AcceptanceModal.vue` created
- [ ] grouped task candidate display implemented
- [ ] attachment visualization implemented
- [ ] suggestions store updated
- [ ] frontend tests pass

### Validation

```bash
cd opti-frontend
npm run test:unit
```

**Manual QA checklist:**
- [ ] day context indicator shows correct status
- [ ] grouped candidates display correctly
- [ ] acceptance modal shows recommendation and still allows override
- [ ] attachment visualization links to existing task
- [ ] bulk accept creates independent tasks with shared tag

---

## Phase 6: LLM Enhancement (Optional)

**Effort:** 6-8 hours  
**Priority:** Low  
**Dependencies:** Phase 2

### Scope

1. **Add DayContext to Existing Generation Prompt / Context**
   - do not create a new planner flow
   - keep Stage 12 bounded candidate schema unchanged

2. **Add LLM-Assisted Attachment Detection**
   - bounded: 3-second timeout, fail-open
   - only for ambiguous cases after deterministic prefilter

3. **Add LLM-Assisted Grouping Rationale**
   - bounded: 5-second timeout, fail-open

### Deliverables

- [ ] DayContext added to existing Stage 12 generation prompt / context
- [ ] LLM-assisted attachment detection implemented
- [ ] LLM-assisted grouping reasoning implemented
- [ ] tests for LLM enhancement

### Validation

```bash
uv run pytest tests/unit/domains/suggestions/test_attachment_detection_service.py -v
```

**Expected:**
- LLM calls timeout correctly
- fallback to deterministic logic works
- output schema remains the same as Stage 12

---

## Implementation Order

1. **Phase 1: Day Context Assembly**
2. **Phase 2: Attachment Detection**
3. **Phase 3: Day-Aware Acceptance**
4. **Phase 4: Grouped Suggestions**
5. **Phase 5: Frontend Integration**
6. **Phase 6: LLM Enhancement**

**Total estimated effort:** 58-80 hours  
**MVP:** Phases 1-5  
**Optional:** Phase 6

---

## Validation Gates

**After Phase 1:**
- [ ] day context assembly unit tests pass
- [ ] workload ratio calculation is accurate
- [ ] rentability thresholds work correctly

**After Phase 2:**
- [ ] attachment detection unit tests pass
- [ ] attach thresholds behave correctly

**After Phase 3:**
- [ ] day-aware acceptance integration tests pass
- [ ] `create_tomorrow` recommendation triggers correctly
- [ ] today override remains available
- [ ] attach materialization uses shared tags only

**After Phase 4:**
- [ ] grouped suggestions integration tests pass
- [ ] grouped acceptance creates N independent tasks
- [ ] no parent/subtask behavior exists in MVP

**After Phase 5:**
- [ ] frontend tests pass
- [ ] manual QA checklist complete
- [ ] recommendation vs user choice is clear in UI

**After Phase 6:**
- [ ] LLM enhancement tests pass
- [ ] fallback behavior is verified
- [ ] output schema remains unchanged

---

## Rollback Plan

If Stage 13 causes issues:

1. disable day-aware acceptance
2. disable attachment detection
3. disable grouped suggestions
4. revert Stage 13 commits

**Data safety:**
- no schema changes in Stage 13 MVP
- day context is computed on the fly
- attachment is advisory only
- grouped acceptance creates normal independent tasks
- no parent/subtask data model to unwind

---

## Success Criteria

**Must-Have (MVP):**
- [ ] day context can be assembled for any date
- [ ] workload ratio and rentability status are computed correctly
- [ ] attachment opportunities are detected for obvious errands (>70% accuracy)
- [ ] day-aware acceptance offers correct options
- [ ] deterministic recommendation contract is implemented
- [ ] grouped suggestions display correctly in UI
- [ ] bulk accept creates independent tasks with shared tag
- [ ] acceptance modal makes user override explicit

**Nice-to-Have (Post-MVP):**
- [ ] LLM-assisted attachment detection improves ambiguous-case accuracy
- [ ] LLM-assisted grouping reasoning provides useful rationale
- [ ] day context is cached for performance
- [ ] attachment suggestions have healthy acceptance / override rates

---

## Next Steps

1. Pulse reviews and approves this implementation plan
2. Developer implements Phase 1
3. QA verifies Phase 1 before moving to Phase 2
4. Iterate through Phases 2-5 sequentially
5. Decide on Phase 6 based on Phase 1-5 results
6. Update `SMART_SUGGESTIONS_PHASED_PLAN.md` when Stage 13 ships

---

**End of Stage 13 Implementation Plan**
