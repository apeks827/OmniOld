# Stage 7 Adaptive Suggestions Consolidation & Orchestration Integration - Implementation Summary

## Overview

Implemented Stage 7 to make the adaptive suggestions system feel orchestration-integrated and product-ready, without introducing new suggestion types or major architectural changes.

## What Was Implemented

### 1. Orchestration-to-Frontend Bridge / Visibility

**Backend contract enhancements:**
- Added `last_suggestions_generated_at` field to `DailyReview` model and API responses
- Added `orchestration_run_id` field to link suggestions to orchestration runs
- Created migration `0014_stage7_orchestration_integration.sql` to add these fields to `daily_reviews`
- Updated orchestration `adaptive_suggestions` step to pass `run_id` when generating suggestions

**Freshness and state handling:**
- Suggestions store now computes explicit states: `missing`, `stale`, `empty`, `processed`, `pending`
- Frontend can now distinguish between:
  - No review exists yet (`missing`)
  - Review exists but suggestions are stale (>24h old or missing generation timestamp) (`stale`)
  - Review generated with no suggestions (`empty`)
  - Suggestions exist but all have been processed (`processed`)
  - Pending actionable suggestions exist (`pending`)

**Dashboard prominence:**
- Enhanced `AdaptiveSuggestionsWidget` to show state-aware UI instead of generic empty state
- Added freshness indicators like "Just refreshed by orchestration" / "Refreshed 2h ago"
- Added 5-minute auto-refresh polling to keep dashboard widget current
- Shows top 3 pending suggestions with clearer status presentation

### 2. Explanation Integration

**Suggestions page improvements:**
- Added orchestration/freshness metadata badge to explanation section
- Added explicit product-language explanation text connecting bottleneck → suggestions
- Shows when suggestions were generated and whether they are orchestration-linked
- Better framing of daily review explanation as execution analysis

### 3. Acceptance UX Polish

**Clear non-acceptability reasons:**
- Existing backend acceptance detail contract is now surfaced more clearly in UI
- `AdaptationCandidateCard` now displays explicit reason text for non-acceptable candidates
- Manual-only / legacy candidates now show a visible explanation instead of only a vague disabled badge

**Deterministic regeneration behavior:**
- Added repository method to delete only pending candidates before regeneration
- Preserves already accepted/dismissed history while avoiding duplicate pending suggestions on refresh/regeneration

### 4. Product Surface Strengthening

**Dashboard widget upgrades:**
- More prominent and stateful suggestions summary on dashboard
- Better empty/missing/stale/processed/pending distinctions
- Existing product surface strengthened without adding new top-level navigation or feature theater

### 5. Minimal Necessary Persistence Support

**Pragmatic persistence changes only:**
- Added only the minimal fields needed for orchestration visibility and freshness
- No analytics/event-log subsystem was introduced
- No suggestion history dashboards or extra taxonomies were added

## Files Changed

### Backend
- `opti/db/migrations/0014_stage7_orchestration_integration.sql`
- `opti/domains/suggestions/models.py`
- `opti/domains/suggestions/repository.py`
- `opti/domains/suggestions/service.py`
- `opti/domains/orchestration/registry.py`
- `opti/api/v1/suggestions.py`

### Frontend
- `opti-frontend/src/stores/suggestions.ts`
- `opti-frontend/src/types/suggestion.ts`
- `opti-frontend/src/pages/SuggestionsPage.vue`
- `opti-frontend/src/components/dashboard/AdaptiveSuggestionsWidget.vue`
- `opti-frontend/src/features/suggestions/AdaptationCandidateCard.vue`
- `opti-frontend/src/lang/en.ts`
- `opti-frontend/src/lang/ru.ts`

## Validation

### Passed
- `npm run type-check`
- `pytest -q tests/integration/api/test_adaptive_suggestions_contract.py tests/integration/api/test_adaptation_materialization.py tests/integration/api/test_task_to_calendar_suggestions.py`
  - Result: **19 passed**
- Backend restarted successfully with `uvicorn opti.app:app --host 0.0.0.0 --port 8000 --reload`
- Frontend restarted successfully with `npm run dev -- --host 0.0.0.0`

## Remaining Caveats / QA Notes

1. **Processed state wording**
   - Dashboard widget currently uses simple hardcoded English text for "X suggestions processed" / stale heading.
   - Functional, but should be localized if polished further.

2. **Suggestion freshness heuristic**
   - `stale` is currently defined as older than 24 hours or missing generation timestamp.
   - This is intentionally practical and bounded, but QA should verify it feels right for actual daily usage.

3. **No feedback-loop analytics/event log**
   - Stage 7 intentionally did not add acceptance analytics/history tables.
   - Orchestration linkage and freshness are covered; broader feedback-loop persistence remains out of scope.

4. **Existing unrelated dirty files in repo**
   - Repo had pre-existing unrelated changes from another track; Stage 7 work was confined to suggestions/orchestration surfaces listed above.

## Generation Timeout / In-Progress Behavior Note

**Original issue observed during implementation:**
`POST /api/v1/suggestions/daily-review/{date}` could hang for a long time when the LLM endpoint was misconfigured or non-responsive.

**Earlier temporary mitigation:**
A short product-facing timeout was briefly introduced to force fast deterministic fallback.

**Updated product direction (final behavior):**
Longer LLM processing is acceptable **as long as the product remains truthful about in-progress generation**.
Therefore, the aggressive 3-second fallback was **removed** from the Stage 7 critic fix pass.

**Final Stage 7 position:**
- do **not** force premature fallback just to make the request appear fast;
- allow normal LLM generation to complete naturally when the backend is functioning;
- keep fallback behavior for genuine failure/invalid output paths;
- treat any timeout that remains at lower layers/config level as a **safety bound**, not a product-facing fast-cutoff optimization;
- preserve truthful UI wording around generation origin (manual vs orchestration) and freshness.

**What changed from the earlier timeout fix:**
- removed the explicit 3-second `asyncio.wait_for(...)` wrapper in `PlanExplanationService._try_llm_generation()`;
- retained the critic-required fixes for:
  - dashboard truthfulness,
  - same-date generation coordination,
  - atomic persistence;
- kept timing logs useful for diagnosis, without turning them into an aggressive fallback policy.

**Product implication:**
If generation takes longer because the LLM is still working, the correct product response is to surface that generation is still in progress rather than pretending it failed quickly.

**Validation impact:**
The critic fix pass validation remains focused on correctness and state integrity, not on forcing sub-5-second completion.
## Runtime Notes

- Backend is running on: `http://0.0.0.0:8000`
- Frontend is running on: `http://localhost:5173/`
- Migration applied automatically on backend startup

## Outcome

Stage 7 is now implemented as a bounded consolidation pass:
- suggestions feel linked to orchestration,
- freshness is visible,
- UI can distinguish important states,
- explanations are better connected to the product surface,
- and non-acceptable candidates communicate clear reasons.

This strengthens the existing system into a more product-ready daily orchestration surface without redesigning the feature or expanding scope.

---

## Critic Fix Pass (Pre-Commit)

After critic review, a bounded fix pass was applied to address three high-value correctness issues without expanding Stage 7 scope.

### 1. Dashboard truthfulness fix

**Problem:**
The dashboard widget could say "Just refreshed by orchestration" based only on freshness/recency, even when the suggestions were generated manually.

**Fix applied:**
- `AdaptiveSuggestionsWidget.vue` now checks real orchestration linkage via `dailyReview.orchestration_run_id`
- orchestration-specific wording is shown only when `orchestration_run_id` is present
- manual refreshes now use neutral wording (`Just refreshed` / `Только что обновлено`)

**Result:**
Product copy is now truthful and does not imply orchestration when the refresh was manual.

### 2. Same-date generation coordination

**Problem:**
Concurrent generation requests for the same date could race through:
- load existing review
- delete pending candidates
- regenerate payload
- persist new candidates

That created risk of duplicate or corrupted pending candidate state.

**Fix applied:**
- added a simple in-process async lock keyed by `target_date` in `opti/domains/suggestions/service.py`
- `generate_for_review()` now runs under bounded same-date request coordination
- solution is intentionally monolith/SQLite-appropriate and avoids distributed locking complexity

**Result:**
Same-date concurrent generation requests are serialized within the app process, preventing the known race during regeneration.

### 3. Atomic persistence

**Problem:**
Suggestion persistence could leave partially written state if a failure occurred in the middle of review/candidate writes.

**Fix applied:**
- `_persist_suggestions()` now wraps the full persistence flow in an explicit transaction
- repository write helpers were updated to support `commit=False` so the service can control a single transaction boundary
- regeneration still preserves intended semantics:
  - pending candidates are replaced
  - accepted/dismissed history is preserved

**Result:**
Daily review update + pending-candidate replacement now commits atomically or rolls back as a unit.

### Additional validation added

A focused test file was added:
- `tests/integration/api/test_stage7_critic_fixes.py`

It validates:
- concurrent same-date generation does not corrupt pending candidate state
- regeneration updates remain consistent under atomic persistence
- accepted/dismissed history is preserved across regeneration
- manual generation keeps `orchestration_run_id = null`, enabling truthful frontend wording

### Fix-pass validation results

Passed:
- `python -m pytest tests/integration/api/test_stage7_critic_fixes.py -v`
- `python -m pytest tests/integration/api/test_adaptive_suggestions_contract.py -v`
- `npm run type-check`

### QA re-check focus

QA should specifically re-check:
1. **Dashboard copy truthfulness**
   - manual generation must not say "by orchestration"
   - orchestration-linked generation should still say "by orchestration"
2. **Concurrent same-date generation**
   - repeated fast refresh/generate actions should not create duplicate pending candidates
3. **Regeneration semantics**
   - pending candidates are replaced
   - accepted/dismissed candidates remain in history
   - no partially empty/corrupted review state appears after regeneration
4. **Orchestration materialization preservation**
   - `daily_review_materialization` must preserve `orchestration_run_id` from the existing review
   - `last_suggestions_generated_at` must not be reset to `NULL` during final materialization
   - orchestration-generated reviews must remain correctly linked after the full pipeline completes

### Final blocker fix after QA

QA found a critical end-to-end regression that was not covered by the earlier Stage 7 integration tests:
- the `adaptive_suggestions` orchestration step correctly persisted `orchestration_run_id` and `last_suggestions_generated_at`
- but the final `daily_review_materialization` orchestration step rebuilt the `DailyReview` object without preserving those fields
- as a result, the final persisted review lost orchestration linkage and freshness timestamp

**Fix applied:**
- updated `opti/domains/orchestration/materialization.py`
- when a review already exists, `daily_review_materialization` now preserves:
  - `existing_review.orchestration_run_id`
  - `existing_review.last_suggestions_generated_at`
- all other materialization behavior remains unchanged

**Result:**
- orchestration-generated suggestions now remain truthfully marked as orchestration-linked after the full pipeline completes
- dashboard wording can remain accurate for both manual and orchestration generation paths
- audit trail and generation timestamp are no longer lost at the final materialization step

This fix pass stays within Stage 7 scope and does not introduce analytics/event systems, new suggestion taxonomies, or architectural redesign.
