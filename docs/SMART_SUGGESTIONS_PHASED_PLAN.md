# Smart Suggestions: Phased Implementation Plan

**Date:** 2026-03-27  
**Context:** Post-Stage 8 (Notification Integration), addressing UX gaps in adaptive suggestions  
**Author:** architect role  
**Status:** Historical phased plan — Stage 11 and Stage 12 are now shipped; this doc reflects what was implemented vs what remains future work

---

## Executive Summary

**Problem:** Current adaptive suggestions implementation had several UX gaps:
1. Suggestions could duplicate (same semantic intent proposed multiple times)
2. After accepting a suggestion, user was redirected to `/calendar` instead of staying in context
3. No automatic enrichment (duration, context) for accepted tasks
4. No smart placement: accepted tasks didn’t consider current time, available windows, or context
5. No day-context-aware suggestion generation or attachment/grouping support

**Sergey’s vision, translated into bounded stages:**
- After accept: look at free windows, nearby context, and rentability
- Enrich tasks with estimated duration
- Detect when a task should be batched with an existing outing/task
- Let suggestions benefit from seeing the current day context
- Keep outputs bounded and user-controlled

**Approach:** Split this into separate stages (11, 12, 13) with clear boundaries.

**Shipped status as of 2026-03-28:**
- Stage 11: shipped (task enrichment, duration estimation, post-accept UX fix, advisory duplicate guard)
- Stage 12: shipped (generation-time dedup, accept-time duplicate advisory, accept-time placement recommendation)
- Stage 13: **mostly shipped** — Phases 1-5 complete; Phase 6 optional LLM enhancement remains future work

---

## Stage 11: Task Enrichment & Smart Duration

**Status:** Shipped

**Delivered:**
- duration estimation for task candidates
- tag extraction / context enrichment
- post-accept UX fix (stay on suggestions page)
- visible toast feedback
- advisory duplicate guard

**Out of Scope:**
- smart placement
- semantic deduplication
- day-context-aware generation
- task attachment

---

## Stage 12: Smart Placement & Semantic Deduplication

**Status:** Shipped

**Delivered:**
- free-window detection
- context-aware placement recommendation
- rentability check for accept-time recommendation
- generation-time duplicate detection
- accept-time duplicate advisory

**What did NOT ship in Stage 12:**
- automatic slot creation from recommendation
- cross-day planner behavior
- task attachment to existing tasks
- grouped acceptance

---

## Stage 13: Day-Context Suggestions & Task Attachment

**Status:** Mostly shipped (Phases 1-5 complete as of 2026-03-28)  
**Canonical design:** `STAGE13_WHOLE_DAY_PLANNING_DESIGN.md`

### What Shipped in This Cycle (Phases 1-5)

**Phase 1: DayContext Foundation (✅ shipped)**
- `DayContextService` implemented with truthful overlap-safe workload calculation
- Deterministic rentability thresholds defined and tested
- Day context assembly integrated into suggestion generation flow

**Phase 2: Attachment Detection (✅ shipped)**
- `AttachmentDetectionService` implemented with deterministic rules
- Errand batch, related work, and event-attached detection working
- Confidence thresholds enforced (surface at ≥0.80, recommend at ≥0.90)

**Phase 3: Day-Aware Acceptance Backend (✅ shipped)**
- `DayAwareAcceptanceService` implemented
- `create_today`, `create_tomorrow`, `attach_to_task` materialization options available via API
- `recommended_option` computed deterministically and returned in API response
- `attach_to_task` MVP materializes as independent task + shared batch tag (no parent/subtask)
- **Important:** `create_tomorrow` is recommendation metadata only; does NOT automatically set due_date

**Phase 4: Grouped Suggestions Backend (✅ shipped, presentation-only)**
- `GroupingService` implemented
- `task_candidate_groups` metadata exposed in daily review API payload
- Grouping by errand_batch, related_work, event_attached working end-to-end
- **Important:** grouped acceptance behavior is NOT yet implemented; Phase 4 only exposes grouping metadata for future UI use

### What Shipped in Phase 5 Frontend Integration (✅ shipped)

- `AcceptanceModal.vue` added for explicit materialization choice
- Suggestions page now renders grouped sections first, then ungrouped candidates
- Task candidate cards show inline attachment context and emit accept intent upward
- Frontend passes `materialization_option` and `attach_to_task_id` to backend
- Frontend surfaces returned `recommended_option`, `day_context_warning`, and grouping metadata honestly
- UI wording remains bounded:
  - `create_tomorrow` is presented as "Create (not for today)"
  - grouping uses "group with" semantics, not structural attachment semantics
- Acceptance remains single-candidate only
- No page-level day workload banner / traffic light was introduced
- No grouped bulk acceptance was introduced

### What Did NOT Ship in This Cycle

**Phase 6: Optional LLM Enhancement (❌ not shipped)**
- No LLM-assisted attachment detection
- No day-context-enhanced generation prompt
- All behavior remains deterministic-only

### Canonical Stage 13 Contract

Stage 13 is a **bounded extension of Stage 12**, not a replacement for it.

**Meaning of “whole-day” in Stage 13:**
- Stage 12 generation remains the base flow
- Stage 13 adds `DayContext` fields to the same generation context / prompt inputs
- output remains the same bounded candidate schema as Stage 12
- Stage 13 does **not** produce a full autonomous day plan

### Stage 13 Scope

**In scope:**
1. **Day context assembly**
   - pending tasks
   - calendar events
   - free windows
   - current time / remaining free minutes
   - workload ratio and rentability status

2. **Day-context-aware suggestion generation**
   - enrich the existing Stage 12 generation flow with `DayContext`
   - improve candidate relevance using the same bounded output contract

3. **Task attachment detection**
   - errands / outings
   - related work clusters
   - event-attached tasks

4. **Day-aware acceptance**
   - explicit materialization options:
     - `create_today`
     - `create_tomorrow`
     - `attach_to_task`
   - system recommends, user chooses

5. **Grouped suggestion presentation**
   - **Phase 4 shipped:** grouping metadata exposed in API (`task_candidate_groups`)
   - **Phase 5 not shipped:** grouped acceptance UI and bulk accept behavior not yet implemented
   - When Phase 5 ships, grouped accept will create multiple independent tasks with one shared batch tag

### Deterministic Acceptance Contract

**Rentability thresholds:**
- `rentable`: `workload_ratio < 0.90`
- `tight`: `0.90 <= workload_ratio <= 1.20`
- `overloaded`: `workload_ratio > 1.20`

**Offer rules:**
- `create_today`: always available as explicit override; recommended when rentable and the task fits today
- `create_tomorrow`: **recommendation metadata only** — does NOT automatically set due_date; recommended when overloaded, when the task no longer fits today, or when remaining free time is below 30 minutes
- `attach_to_task`: surfaced only when `confidence >= 0.80`; recommended only when `confidence >= 0.90`; MVP materializes as independent task + shared batch tag, NOT parent/subtask

### Grouped Acceptance MVP Contract

**Stage 13 Phase 4 status (as of 2026-03-28):**
- Grouping metadata is exposed in daily review API payload (`task_candidate_groups`)
- Grouped acceptance behavior is **NOT yet implemented**
- Current acceptance flow remains single-candidate only
- When grouped acceptance is implemented in Phase 5, it will create **N independent tasks** with shared batch tag
- **no parent task** in MVP
- **no subtasks** in MVP

**Future work only:** parent/subtask relationships if shared tags later prove insufficient.

### Out of Scope for Stage 13

- replacing Stage 12 generation with a separate planner
- full autonomous day-plan generation
- automatic replanning of existing commitments
- multi-day planning
- route optimization / geocoding
- automatic task merging
- automatic calendar mutation from recommendation
- parent/subtask materialization in MVP

### Recommended Implementation Order

1. Day context assembly
2. Deterministic attachment detection
3. Day-aware acceptance contract
4. Grouped suggestion presentation
5. Frontend integration
6. Optional bounded LLM enhancement

**Estimated effort:** see canonical Stage 13 design doc (`~58-80h`)

---

## Stage-by-Stage Boundary Summary

### Stage 11 Boundaries

**In Scope:**
- duration estimation for task candidates
- context enrichment (tags)
- advisory duplicate guard
- post-accept UX fix
- toast feedback

**Out of Scope:**
- smart placement
- semantic deduplication
- day-context-aware generation
- task attachment

### Stage 12 Boundaries

**In Scope:**
- free-window detection
- context-aware placement recommendation
- rentability check
- generation-time semantic deduplication
- accept-time duplicate advisory

**Out of Scope:**
- day-context-aware generation
- task attachment
- grouped acceptance
- multi-day planning
- automatic replanning

### Stage 13 Boundaries

**Shipped in Phases 1-5:**
- day context assembly (Phase 1)
- attachment detection (Phase 2)
- day-aware acceptance backend options (Phase 3)
- grouped presentation metadata (Phase 4)
- frontend integration (Phase 5)

**Not yet shipped:**
- day-context-enhanced generation prompt (Phase 6)
- LLM-assisted attachment detection (Phase 6)

**Out of Scope:**
- autonomous planner behavior
- full day-plan generation
- multi-day planning
- route optimization
- parent/subtask materialization in MVP
- automatic scheduling / replanning

---

## Integration Notes

### Existing Domains

**Suggestions Domain:**
- Stage 13 extends existing suggestion generation and task-candidate acceptance surfaces

**Calendar Domain:**
- Stage 13 reuses Stage 12 free-window and temporal-context logic

**Tasks Domain:**
- Stage 13 uses normal task creation plus shared batch tags
- no new task-relationship schema in MVP

### Expected New / Modified Services for Stage 13

- `DayContextService` — assemble day context
- `AttachmentDetectionService` — deterministic grouping / attachment detection
- updates to suggestion generation service to include `DayContext`
- updates to task-candidate acceptance to support deterministic materialization options

---

## Success Criteria

### Stage 11 Success
- [ ] task candidates have estimated duration before materialization
- [ ] accepting suggestion stays on `/suggestions`
- [ ] toast notification shows created task

### Stage 12 Success
- [ ] accepted tasks get useful placement recommendation
- [ ] temporal hints are matched to calendar context
- [ ] duplicate suggestions are reduced materially

### Stage 13 Success
- [ ] Stage 12 generation is enhanced with `DayContext` without changing output schema
- [ ] day-aware acceptance uses deterministic thresholds
- [ ] attach suggestions respect confidence thresholds
- [ ] grouped accept creates independent tasks with shared batch tags
- [ ] user override remains explicit

---

## Conclusion

**Recommended staged evolution:**
1. Stage 11 — enrichment and UX repair
2. Stage 12 — placement recommendation and deduplication
3. Stage 13 — day-context-aware suggestions, attachment, and grouped acceptance

**Why this works:**
- each stage is independently valuable
- Stage 13 now stays bounded
- deterministic-first posture is preserved
- user stays in control
- implementation can proceed without planner-scope ambiguity

---

**End of Phased Plan**
