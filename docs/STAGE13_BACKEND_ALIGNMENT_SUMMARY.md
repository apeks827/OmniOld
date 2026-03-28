# Stage 13: Backend Scope Alignment Summary

**Date:** 2026-03-28  
**Role:** tech-writer  
**Task:** Align Stage 13 docs to shipped Phases 1-4 backend scope

---

## Files Changed

1. `docs/SMART_SUGGESTIONS_PHASED_PLAN.md`
2. `docs/STAGE13_IMPLEMENTATION_PLAN.md`
3. `docs/STAGE13_WHOLE_DAY_PLANNING_DESIGN.md`
4. `docs/STAGE13_SUMMARY.md`

---

## What Was Corrected

### 1. Shipped vs Not-Yet-Shipped Status

**Before:** docs implied Stage 13 was "not shipped" or "design only"

**After:** docs now clearly state:
- ✅ **Phases 1-4 backend complete** (shipped 2026-03-28)
- ❌ **Phases 5-6 remain future work** (frontend integration + LLM enhancement)

### 2. `create_tomorrow` Behavior Clarification

**Before:** docs did not explicitly state what happens when user chooses `create_tomorrow`

**After:** docs now clearly state:
- `create_tomorrow` is **recommendation metadata only**
- Does **NOT** automatically set `due_date` on created task
- User must manually schedule if they want a due date

**Why this matters:** prevents misunderstanding that acceptance auto-schedules tasks for tomorrow

### 3. `attach_to_task` Materialization Contract

**Before:** docs contained mixed signals about parent/subtask vs shared-tag materialization

**After:** docs now consistently state:
- `attach_to_task` MVP materializes as **independent task + shared batch tag**
- **NOT** parent/subtask relationship
- Parent/subtask is explicitly marked as future work only

**Why this matters:** prevents implementation drift toward premature schema expansion

### 4. Grouped Acceptance Status

**Before:** docs implied grouped acceptance was fully shipped or ready to use

**After:** docs now clearly state:
- **Phase 4 shipped:** grouping metadata exposed in API payload (`task_candidate_groups`)
- **Phase 5 NOT shipped:** grouped acceptance behavior and UI not yet implemented
- Current acceptance flow remains **single-candidate only**

**Why this matters:** prevents frontend team from expecting a grouped acceptance API that doesn't exist yet

### 5. `event_attached` Grouping Reality

**Before:** docs did not clarify whether event-attached grouping was theoretical or real

**After:** docs now state:
- `event_attached` grouping is **end-to-end real** in daily review payloads
- Works when same-day calendar slots exist
- Deterministic detection and grouping metadata fully functional

**Why this matters:** confirms this grouping type is production-ready, not placeholder

---

## Explicit Shipped vs Not-Shipped Summary

### ✅ Shipped (Phases 1-4 Backend)

**Phase 1: DayContext Foundation**
- `DayContextService` with overlap-safe workload calculation
- Deterministic rentability thresholds (`rentable`, `tight`, `overloaded`)
- Integrated into suggestion generation flow

**Phase 2: Attachment Detection**
- `AttachmentDetectionService` with deterministic rules
- Errand batch, related work, event-attached detection
- Confidence thresholds enforced (≥0.80 to surface, ≥0.90 to recommend)

**Phase 3: Day-Aware Acceptance Backend**
- `DayAwareAcceptanceService` implemented
- API accepts `materialization_option` and `attach_to_task_id`
- Returns `recommended_option`, `attachment_opportunities`, `day_context_warning`
- **Important:** `create_tomorrow` is recommendation metadata only
- **Important:** `attach_to_task` materializes as independent task + shared batch tag

**Phase 4: Grouped Suggestions Backend (Presentation-Only)**
- `GroupingService` implemented
- Daily review API payload includes `task_candidate_groups` metadata
- Grouping by errand_batch, related_work, event_attached working end-to-end
- **Important:** grouped acceptance behavior NOT implemented; Phase 4 only exposes metadata

### ❌ Not Yet Shipped

**Phase 5: Frontend Integration**
- No UI for day context indicator
- No UI for attachment visualization
- No UI for grouped suggestion display
- No UI for bulk grouped acceptance
- Acceptance flow remains single-candidate only in UI

**Phase 6: Optional LLM Enhancement**
- No LLM-assisted attachment detection
- No day-context-enhanced generation prompt
- All behavior remains deterministic-only

---

## Key Wording Corrections

### Before → After

1. **"Stage 13: not shipped"** → **"Stage 13: partially shipped (Phases 1-4 backend complete)"**

2. **"grouped accept creates N independent tasks"** → **"when grouped acceptance is implemented in Phase 5, it will create N independent tasks"**

3. **"user can accept multiple related tasks at once"** → **"grouping metadata exposed in API; grouped acceptance UI not yet implemented"**

4. **"create_tomorrow recommended when overloaded"** → **"create_tomorrow is recommendation metadata only; does NOT automatically set due_date"**

5. **"attach_to_task creates shared batch tag"** → **"attach_to_task MVP materializes as independent task + shared batch tag, NOT parent/subtask"**

6. **"event_attached grouping"** (ambiguous) → **"event_attached grouping is now end-to-end real in daily review payloads"**

---

## Contract Drift Prevented

### 1. Automatic Due-Date Scheduling

**Risk:** docs could be read as "create_tomorrow automatically schedules task for tomorrow"

**Reality:** `create_tomorrow` is recommendation metadata only; no automatic due_date mutation

**Fix:** explicit clarification added in all relevant sections

### 2. Parent/Subtask Materialization

**Risk:** docs contained mixed signals about whether grouped acceptance creates parent tasks

**Reality:** Phase 4 MVP uses shared batch tags only; no parent/subtask schema

**Fix:** consistent wording across all docs; parent/subtask marked as explicit future work

### 3. Grouped Acceptance Availability

**Risk:** docs could be read as "grouped acceptance is ready to use"

**Reality:** Phase 4 only exposes metadata; no grouped acceptance behavior or UI exists yet

**Fix:** explicit status markers added; Phase 5 clearly marked as not shipped

### 4. LLM Enhancement Scope

**Risk:** docs could be read as "Stage 13 includes LLM-enhanced generation"

**Reality:** all shipped behavior is deterministic-only; Phase 6 LLM work not started

**Fix:** Phase 6 explicitly marked as optional and not shipped

---

## Validation

All corrections verified against:
- Shipped code in `opti/domains/suggestions/`
- API contract in `opti/api/v1/suggestions.py`
- Integration tests in `tests/integration/api/test_day_aware_acceptance.py` and `test_grouped_suggestions.py`
- Models in `opti/domains/suggestions/models.py`

---

## Summary for Pulse

**What shipped:**
- Phases 1-4 backend complete
- Day context, attachment detection, day-aware acceptance, grouped metadata all working
- All behavior deterministic-only
- `event_attached` grouping end-to-end real

**What did NOT ship:**
- Phase 5 frontend integration (no UI)
- Phase 6 LLM enhancement (all deterministic)
- Grouped acceptance behavior (metadata only)

**Key clarifications:**
- `create_tomorrow` is recommendation metadata only, NOT automatic due-date scheduling
- `attach_to_task` MVP materializes as independent task + shared batch tag, NOT parent/subtask
- Grouped acceptance behavior NOT yet implemented; Phase 4 only exposes grouping metadata
- `event_attached` grouping is now end-to-end real in daily review payloads

**Docs now aligned to reality.**
