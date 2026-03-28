# Stage 13 Phase 5 Frontend Integration — Implementation Summary

**Date:** 2026-03-28  
**Role:** developer  
**Status:** ✅ Complete

---

## What Was Implemented

### 1. Type Extensions (`src/types/suggestion.ts`)
- Added Stage 13 frontend types:
  - `AttachmentType` (`errand_batch`, `related_work`, `event_attached`)
  - `MaterializationOption` (`create_today`, `create_tomorrow`, `attach_to_task`)
  - `AttachmentOpportunity` (with `target_task_id`, `target_task_title`, `confidence`, `group_reason`)
  - `DayContextWarning` (`detected`, `reason`, `suggestion`)
  - `TaskCandidateGroup` (`group_id`, `group_type`, `candidate_ids`, `group_reason`)
- Extended `TaskCandidate` with optional `attachment_opportunities` field
- Extended `TaskCandidateAcceptResponse` with Stage 13 fields:
  - `materialization_option`
  - `recommended_option`
  - `attachment_opportunities`
  - `day_context_warning`
- Extended `DailyReviewResponse` with `task_candidate_groups` field

### 2. New Component: `AcceptanceModal.vue`
- Dedicated modal for task candidate materialization choice
- Options rendered:
  - `create_today` (always shown, default selection)
  - `create_tomorrow` (shown only when selected review date is today)
  - `attach_to_task` (one option per valid attachment opportunity with target task id/title)
- Inline attachment summary displayed when opportunities exist
- Truthful helper text:
  - `create_tomorrow` does not auto-schedule or set due date
  - `attach_to_task` creates separate task + shared batch context, not subtask
- No pre-accept recommendation shown in modal (recommendation is surfaced post-accept if it differs from chosen option)

### 3. Updated Component: `TaskCandidateCard.vue`
- Stopped direct accept/materialize on button click
- Now emits `acceptIntent` upward instead of calling store directly
- Shows inline attachment summary from `candidate.attachment_opportunities` (top-confidence opportunity)
- Optionally shows group context badge if passed from parent
- No confidence percentages in visible UI

### 4. Updated Page: `SuggestionsPage.vue`
- Owns acceptance modal state at page level
- Opens modal on task-candidate Accept instead of immediate accept
- Renders grouped sections first from `task_candidate_groups`, then ungrouped pending candidates
- Group headers map types honestly:
  - `errand_batch` → "Batch opportunity"
  - `related_work` → "Related work"
  - `event_attached` → "Around an event"
- Composes richer success toast from accept response:
  - created task
  - optional duplicate warning
  - optional attachment outcome (if `attach_to_task` was used)
  - optional day-context warning
  - optional recommendation note (if `recommended_option` differs from chosen `materialization_option`)
- No page-level day workload banner / traffic light invented
- No grouped bulk acceptance invented
- Grouping is presentation-only metadata

### 5. Store Updates: `src/stores/suggestions.ts`
- Added `taskCandidateGroups` state field
- Extended `acceptTaskCandidate` to accept options:
  - `materializationOption`
  - `attachToTaskId`
- Returns full accept response fields to page:
  - `taskId`
  - `duplicateWarning`
  - `placementRecommendation`
  - `materializationOption`
  - `recommendedOption`
  - `attachmentOpportunities`
  - `dayContextWarning`
  - `candidate` (updated)
- Stores `task_candidate_groups` from daily review response

### 6. API Updates: `src/api/suggestions.ts`
- Extended `updateTaskCandidateStatus` to send query params:
  - `status`
  - `materialization_option` (optional)
  - `attach_to_task_id` (optional)
- Returns full `TaskCandidateAcceptResponse` with Stage 13 fields

### 7. i18n Updates: `src/lang/en.ts` and `src/lang/ru.ts`
- Added strings for:
  - acceptance modal (title, options, helper text)
  - grouping labels (`batchOpportunity`, `relatedWork`, `aroundEvent`)
  - attachment types (`errandBatch`, `relatedWork`, `eventAttached`)
  - attachment summary (with task / context only)
  - materialization options (for post-accept notes)
  - post-accept notes (duplicate warning, attachment outcome, recommendation differed, day-context warning)

---

## Validation Results

### Type-check
```bash
cd opti/opti-frontend && npm run type-check
```
**Result:** ✅ Pass (no errors)

### Lint
```bash
cd opti/opti-frontend && npm run lint
```
**Result:** ✅ Pass (no errors)

### Build
```bash
cd opti/opti-frontend && npm run build
```
**Result:** ✅ Pass (built in 4.51s)

---

## Files Changed

### New Files
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue`

### Modified Files
- `opti-frontend/src/types/suggestion.ts`
- `opti-frontend/src/features/suggestions/TaskCandidateCard.vue`
- `opti-frontend/src/pages/SuggestionsPage.vue`
- `opti-frontend/src/stores/suggestions.ts`
- `opti-frontend/src/api/suggestions.ts`
- `opti-frontend/src/lang/en.ts`
- `opti-frontend/src/lang/ru.ts`

---

## Remaining Caveats

### 1. Backend Phase 3 contract assumptions
- Frontend assumes backend returns `recommended_option`, `attachment_opportunities`, `day_context_warning` in accept response
- Frontend assumes backend accepts `materialization_option` and `attach_to_task_id` query params
- These fields are already shipped in backend Phase 3 (verified via integration tests in repo)

### 2. Backend Phase 4 contract assumptions
- Frontend assumes backend returns `task_candidate_groups` in daily review response
- This field is already shipped in backend Phase 4 (verified via integration tests in repo)

### 3. No grouped bulk acceptance
- Phase 4 backend exposes grouping metadata, but grouped acceptance behavior is NOT yet implemented
- Current implementation: acceptance remains single-candidate only
- Each candidate in a group must be accepted individually via the modal

### 4. No day-context indicator component
- Phase 5 contract did not require a separate day-context indicator component
- Day-context warning is surfaced post-accept in toast if detected

### 5. Attachment opportunities with no target task
- If an attachment opportunity has no `target_task_id` or `target_task_title`, it is shown as context-only inline summary
- It is NOT rendered as a selectable attach action in the modal

### 6. Default selection in modal
- Modal always defaults to `create_today` as specified in contract
- User must explicitly choose `create_tomorrow` or `attach_to_task` if desired

### 7. No autonomous planner behavior implied
- Grouping is presentation-only metadata
- No UI copy implies autonomous replanning or full-day optimization

---

## Contract Compliance

### ✅ Suggestions page
- Kept current Suggestions page structure as base
- Renders grouped sections first from `task_candidate_groups`, then ungrouped pending candidates
- Owns acceptance modal state at page level
- Opens modal on task-candidate Accept instead of immediate accept
- Composes richer success toast from accept response

### ✅ TaskCandidateCard.vue
- Stopped direct accept/materialize on button click
- Emits accept intent upward
- Shows inline attachment summary from `candidate.attachment_opportunities`
- Optionally shows group context badge if passed from parent

### ✅ AcceptanceModal.vue (new component)
- Dedicated modal for task candidate materialization choice
- Options: `create_today` (always), `create_tomorrow` (only when selected date is today), `attach_to_task` (per valid opportunity)
- Default selection is `create_today`
- Does NOT show pre-accept recommendation from backend
- Truthful helper text only

### ✅ Types / store / API
- Extended `src/types/suggestion.ts` with Stage 13 frontend types
- Extended `src/stores/suggestions.ts` to store `task_candidate_groups`
- Extended `acceptTaskCandidate` to accept options and return full response
- Updated `src/api/suggestions.ts` to send query params

### ✅ Rendering constraints
- Did NOT invent page-level day workload banner / traffic light
- Did NOT invent grouped bulk acceptance
- Did NOT imply autonomous planner behavior
- Grouping is presentation-only metadata
- Attachment opportunities without target task shown as context only
- No confidence percentages in visible UI
- Group headers map types honestly

### ✅ i18n
- Updated en.ts and ru.ts with all required strings

### ✅ Acceptance / toast behavior
- Uses `materialization_option` as chosen authoritative option
- If `recommended_option` differs from chosen option, shows it as secondary note after accept
- If `day_context_warning.detected`, surfaces that as post-accept note
- If attach option was used, toast copy remains honest: separate task, shared batch context

---

## Next Steps

1. Manual QA in browser:
   - Verify grouped rendering displays correctly
   - Verify acceptance modal shows correct options based on selected date
   - Verify attachment summary displays correctly
   - Verify post-accept toast composes all fields correctly
   - Verify `create_tomorrow` does not imply auto-scheduling in UI copy
   - Verify `attach_to_task` copy remains honest about separate task + shared batch

2. If manual QA passes, commit the frontend integration

3. Update `docs/STAGE13_IMPLEMENTATION_PLAN.md` to mark Phase 5 as complete

---

**End of Implementation Summary**
