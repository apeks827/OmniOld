# Stage 13: Backend + Frontend Scope Summary

**Date:** 2026-03-28  
**Status:** Phases 1-5 shipped; Phase 6 remains future work

---

## What Was Actually Shipped (2026-03-28)

**Phase 1: DayContext Foundation (✅ shipped)**
- Truthful overlap-safe workload calculation
- Deterministic rentability thresholds
- Integrated into suggestion generation flow

**Phase 2: Attachment Detection (✅ shipped)**
- Deterministic errand batch, related work, event-attached detection
- Confidence thresholds enforced (≥0.80 to surface, ≥0.90 to recommend)

**Phase 3: Day-Aware Acceptance Backend (✅ shipped)**
- API accepts `materialization_option` and `attach_to_task_id`
- Returns `recommended_option`, `attachment_opportunities`, `day_context_warning`
- **Shipped behavior:** `create_tomorrow` is recommendation metadata only, NOT automatic due-date scheduling
- **Shipped behavior:** `attach_to_task` MVP materializes as independent task + shared batch tag, NOT parent/subtask

**Phase 4: Grouped Suggestions Backend (✅ shipped, presentation-only)**
- Daily review API payload includes `task_candidate_groups` metadata
- `event_attached` grouping is now end-to-end real in daily review payloads
- **Shipped behavior:** grouped acceptance behavior is NOT yet implemented; Phase 4 only exposes metadata

**Phase 5: Frontend Integration (✅ shipped)**
- New `AcceptanceModal.vue` for explicit materialization choice
- `SuggestionsPage.vue` renders grouped sections first, then ungrouped candidates
- `TaskCandidateCard.vue` shows inline attachment summary and emits accept intent upward
- Store/API extended to pass/return Stage 13 fields
- i18n strings added for grouping, modal, attachment summaries, truthful helper text
- **Shipped behavior:** no page-level day workload banner, no grouped bulk acceptance, no planner-style UI
- **Shipped behavior:** `create_tomorrow` labeled as "Create (not for today)" with truthful helper text
- **Shipped behavior:** `attach_to_task` labeled as "Group with {title}" with truthful helper text

**What Did NOT Ship:**
- Phase 6: Optional LLM enhancement (all behavior remains deterministic-only)
- Grouped bulk acceptance (Phase 4 metadata is presentation-only)
- Page-level day-context indicator / workload banner

---

## Original Architect Summary (2026-03-28)

**Role:** architect  
**Task:** Revise Stage 13 docs after critic feedback

---

## What I Accomplished

I revised the Stage 13 design docs into a tighter, implementation-ready contract.

The main result: **Stage 13 is now explicitly framed as a bounded extension of Stage 12, not a new autonomous planner.**

### Files Updated

1. `docs/STAGE13_WHOLE_DAY_PLANNING_DESIGN.md`
2. `docs/STAGE13_IMPLEMENTATION_PLAN.md`
3. `docs/STAGE13_SUMMARY.md`
4. `docs/SMART_SUGGESTIONS_PHASED_PLAN.md`

---

## How the Three Critic Corrections Were Addressed

### 1. Clarified "Whole-Day Suggestion Generation" scope

**Problem critic found:** parts of the docs still implied "whole-day optimization" or a bigger planner than intended.

**What I changed:**
- Reframed Stage 13 as **day-context-aware suggestions**, not whole-day autonomous planning
- Made the canonical contract explicit:
  - Stage 12 generation remains the base flow
  - Stage 13 adds `DayContext` fields to the same prompt / generation context
  - Output schema stays the same bounded candidate list as Stage 12
- Removed / replaced wording that implied:
  - autonomous replanning
  - full-day plan generation
  - planner replacement behavior
- Updated the phased plan so Stage 13 no longer contradicts the canonical design with older "optimization" language

**Result:** developer handoff is now bounded around enriching the existing generation pipeline, not building a new planner.

### 2. Specified deterministic acceptance thresholds / contract

**Problem critic found:** the docs said Stage 13 is deterministic-first, but did not define the actual thresholds and option rules clearly enough.

**What I changed:**
- Added explicit deterministic rentability thresholds:
  - `rentable`: `workload_ratio < 0.90`
  - `tight`: `0.90 <= workload_ratio <= 1.20`
  - `overloaded`: `workload_ratio > 1.20`
- Defined `candidate_fits_today` and `meaningful_today_floor = 30 minutes`
- Defined when to offer / recommend:
  - `create_today`
  - `create_tomorrow`
  - `attach_to_task`
- Added attachment confidence thresholds:
  - surface attach option at `>= 0.80`
  - recommend attach by default only at `>= 0.90`
- Made the user-control rule explicit everywhere relevant:
  - system recommends
  - user chooses
  - today remains an override even when tomorrow is recommended

**Result:** acceptance semantics are now deterministic enough to implement directly without interpretation gaps.

### 3. Resolved grouped acceptance materialization contradiction

**Problem critic found:** docs still contained contradictory language about grouped acceptance creating parent/subtasks versus shared-tag independent tasks.

**What I changed:**
- Made Stage 13 MVP contract explicit and repeated consistently:
  - grouped acceptance creates **N independent tasks**
  - all created tasks receive the same shared batch tag
  - **no parent task** in MVP
  - **no subtasks** in MVP
- Removed parent/subtask materialization from the active Stage 13 contract
- Kept parent/subtask only as explicit future work if shared tags later prove insufficient
- Updated success criteria, rollout phases, risks, and phased plan wording to match that contract

**Result:** there is now one unambiguous materialization model for Stage 13 MVP.

---

## Additional Small Cleanup Performed

Yes. A few extra ambiguity cleanups were needed to make the docs internally consistent:

- Replaced leftover "whole-day optimization" framing in the historical phased plan where it still conflicted with the canonical doc
- Normalized terminology across docs to use:
  - **day-context-aware suggestions**
  - **recommendation-first**
  - **shared batch tag**
- Made recommendation vs chosen option explicit in the API / UI contract (`recommended_option` vs `materialization_option`)
- Tightened success criteria and validation gates so they verify the actual Stage 13 MVP contract instead of older broader ideas
- Removed lingering schema implications that could mislead implementation toward parent/subtask work

---

## Final Architectural Posture

Stage 13 is now clearly defined as:
- an extension of Stage 12
- deterministic-first
- recommendation-first
- single-day only
- bounded in output and materialization
- implementation-ready without widening scope

Phases 1-5 are now shipped.

---

**End of Summary**
