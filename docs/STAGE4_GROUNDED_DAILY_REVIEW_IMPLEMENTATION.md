# Stage 4: Grounded Daily Review Implementation

**Status:** Completed & Verified  
**Date:** 2026-03-26  
**Context:** Phase 9 Daily Orchestration

## Overview

Stage 4 transitions the Daily Orchestration pipeline from using heuristic placeholders to grounded, reality-based evidence. This ensures that the generated `daily_explanation` and resulting `daily_reviews` reflect the actual state of the system (tasks, calendar, orchestration context) rather than speculative patterns.

## Grounded Evidence in `daily_explanation`

The `daily_explanation` step now pulls live data to construct its narrative. This grounding is implemented in `opti/domains/explanation/service.py`.

### Evidence Sources
- **Task Repository**: Queries real counts for `planned_tasks`, `completed_tasks`, and `pending_tasks` for the target day.
- **Calendar Repository**: Queries `calendar_event_count` and `calendar_total_minutes` to assess schedule density.
- **Orchestration Context**: 
  - `inbox_materialized_count` (from `inbox_batch`)
  - `scored_task_count` (from `task_scoring`)

### Analysis Impact
The deterministic analysis layer uses this evidence to validate LLM-suggested bottlenecks. For example, `admin_leakage` or `capacity_mismatch` are now supported by concrete task completion ratios and calendar load data.

## Adaptive Suggestion Summaries

The `daily_review_materialization` step has been upgraded to include summaries of adaptive suggestions directly in the `daily_reviews.summary_text` field.

- **Extraction**: The `adaptive_suggestions_step_factory` extracts the top 3 proposals (both adaptation and task candidates).
- **Persistence**: These summaries are appended to the review's `summary_text` in the format: `Proposals: [Proposal 1]; [Proposal 2]; [Proposal 3]`.
- **Visibility**: This allows for immediate human review of suggested actions without deep-diving into the `adaptation_candidates` or `task_candidates` tables.

## Duration Persistence Contract

The contract for preserving `estimated_duration_minutes` from candidate generation through to task materialization was explicitly verified.

### Verified Path
1. **LLM/Service Generation**: `PlanExplanationService` extracts duration from the suggestion payload into `TaskCandidate`.
2. **Persistence**: `TaskCandidate` is stored in the database with the duration.
3. **Acceptance**: `TaskCandidateService.accept_and_materialize` retrieves the duration.
4. **Materialization**: `TaskService.create_task` receives the duration and passes it to the repository.
5. **Final State**: The resulting `tasks` record contains the original estimated duration.

This ensures that the "cost" of a suggestion is preserved throughout its lifecycle.

## Honest Caution: Product Truth vs. Forecasting

While Stage 4 significantly improves **Product Truth** (the system knows exactly what happened and why it's suggesting a change), it does not make the system a perfect predictor.

- **Directional Analysis**: The explanations and suggestions should be treated as directional. They are high-value analytical tools for the user, not infallible forecasts.
- **Grounded, Not Absolute**: Grounding ensures the system doesn't "hallucinate" workload, but the *interpretation* of that workload (the "why") remains a probabilistic model output.
- **User Agency**: The system provides the evidence and the proposal; the user remains the final arbiter of truth.

## Verification

Implementation is covered by integration tests in `tests/integration/test_stage4_grounding.py`, verifying:
- Real evidence gathering.
- Summary text inclusion.
- Duration persistence roundtrips.
- Orchestration context integration.
