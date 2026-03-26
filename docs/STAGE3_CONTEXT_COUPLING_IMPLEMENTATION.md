# Stage 3: Context Coupling Implementation

**Status:** ✅ Complete and QA-verified  
**Completed:** 2026-03-26

## Overview

Stage 3 introduced meaningful context coupling between orchestration steps and materialized the daily review record from aggregated step outputs. This stage bridges the gap between isolated step execution and coherent daily review generation.

## What Was Delivered

### 1. Context Aggregation in OrchestrationService

**File:** `opti/domains/orchestration/service.py`

The orchestration service now aggregates `output_summary_json` from all completed steps into a shared execution context:

```python
async def _build_execution_context(self, run_id: str, base_context: Dict[str, Any]) -> Dict[str, Any]:
    """Aggregate output_summary_json from completed steps into context."""
    context = base_context.copy()
    steps = await self.repository.list_steps(run_id)
    
    for step in steps:
        if step.status == OrchestrationStatus.COMPLETED and step.output_summary_json:
            try:
                summary = json.loads(step.output_summary_json)
                if isinstance(summary, dict):
                    # Merge step summary into context under its own name
                    context[step.step_name] = summary
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse output_summary_json for step {step.step_name}")
    
    return context
```

Each step now receives the outputs of all previously completed steps, enabling downstream steps to make decisions based on upstream results.

### 2. Dependency Graph with `depends_on`

**File:** `opti/domains/orchestration/pipeline_definitions.py`

Steps now declare explicit dependencies:

```python
DAILY_PIPELINE_STEPS = [
    StepDefinition(name="inbox_batch", depends_on=[]),
    StepDefinition(name="task_scoring", depends_on=["inbox_batch"]),
    StepDefinition(name="daily_explanation", depends_on=["inbox_batch", "task_scoring"]),
    StepDefinition(name="adaptive_suggestions", depends_on=["daily_explanation"]),
    StepDefinition(name="daily_review_materialization", depends_on=["inbox_batch", "task_scoring", "daily_explanation"]),
]
```

The orchestration service enforces these dependencies and only executes a step when all its dependencies have completed successfully.

### 3. Daily Review Materialization Step

**File:** `opti/domains/orchestration/materialization.py`

New step `daily_review_materialization` reads aggregated context and creates/updates a `daily_reviews` record:

- Extracts `inbox_batch` results (processed count, failed count)
- Extracts `task_scoring` results (scored count, top tasks)
- Extracts `daily_explanation` results (bottleneck, narrative)
- Builds a coherent summary from all sources
- Preserves the bottleneck taxonomy from `daily_explanation`
- Creates or updates the `daily_reviews` record for the day

**Key behavior:**
- Idempotent: can safely re-run without duplicating records
- Graceful fallback: uses `capacity_mismatch` as default bottleneck if upstream data is missing or invalid
- Evidence linking: stores `orchestration_run:<run_id>` in `evidence_refs` for audit trail

### 4. Bottleneck Taxonomy Alignment (Enum Drift Fix)

**Issue:** `admin_leakage` was present in `PrimaryBottleneck` (explanation domain) but missing from `BottleneckType` (suggestions domain), causing enum drift and materialization failures.

**Fix:** Added `ADMIN_LEAKAGE = "admin_leakage"` to `BottleneckType` in `opti/domains/suggestions/models.py`.

**Files changed:**
- `opti/domains/suggestions/models.py`
- `opti/opti-frontend/src/types/suggestion.ts`
- `opti/opti-frontend/src/lang/en.ts`
- `opti/opti-frontend/src/lang/ru.ts`

All bottleneck enums are now aligned end-to-end:
- `capacity_mismatch`
- `focus_fragmentation`
- `unexpected_meetings`
- `low_energy_afternoon`
- `overestimation`
- `switching_overload`
- `admin_leakage` ✅
- `unexpected_events`
- `procrastination`
- `technical_blocks`

### 5. Step Output Contracts (Stage 3)

Each step now returns structured output that downstream steps can consume:

**inbox_batch:**
```json
{
  "step": "inbox_batch",
  "processed_count": 5,
  "failed_count": 0,
  "total_items": 5,
  "materialized_task_ids": ["id1", "id2"],
  "materialized_summary": "Processed 5 inbox items..."
}
```

**task_scoring:**
```json
{
  "step": "task_scoring",
  "scored_count": 10,
  "top_scoring_tasks": [
    {"id": "task1", "score": 0.85, "reason": "High priority and urgency"}
  ]
}
```

**daily_explanation:**
```json
{
  "step": "daily_explanation",
  "day_key": "2026-03-26",
  "bottleneck": "admin_leakage",
  "narrative": "Administrative tasks consumed excessive time.",
  "adaptation_vector": ["Batch admin tasks"]
}
```

**daily_review_materialization:**
```json
{
  "step": "daily_review_materialization",
  "review_id": "uuid",
  "date": "2026-03-26",
  "primary_bottleneck": "admin_leakage",
  "context_sources_used": ["inbox_batch", "task_scoring", "daily_explanation"],
  "created_new": true
}
```

## Testing

**Integration tests:** `tests/integration/orchestration/test_daily_review_materialization.py`

- ✅ Preserves `admin_leakage` bottleneck from `daily_explanation`
- ✅ Preserves `unexpected_events` bottleneck
- ✅ Handles invalid bottleneck values gracefully (falls back to default)
- ✅ Handles missing bottleneck field (falls back to default)
- ✅ All extended bottleneck values are preserved correctly

**Manual test:** `tests/manual/test_context_coupling.py`

End-to-end verification that context flows correctly through the pipeline and materializes into a coherent daily review record.

## Known MVP Debt

**No adaptive suggestion content in review yet.**

The `daily_review_materialization` step currently does not include adaptive suggestion candidates or task candidates in the materialized review summary. This is intentional MVP scope:

- `adaptive_suggestions` step runs and generates candidates
- Candidates are stored in `adaptation_candidates` and `task_candidates` tables
- But the materialization step does not yet pull this data into the review summary text

**Why this is acceptable:**
- The review record exists and is queryable
- The candidates exist and are queryable
- They are linked via `review_id` foreign key
- Frontend can join them when rendering the review page
- Adding them to the summary text is a future polish step, not a blocker

## What This Enables

1. **Coherent daily reviews:** The system can now generate a single daily review record that reflects the full day's orchestration results.
2. **Downstream decision-making:** Steps like `adaptive_suggestions` can now see what happened in `inbox_batch` and `task_scoring` and adjust their behavior accordingly.
3. **Audit trail:** Every daily review links back to its orchestration run via `evidence_refs`.
4. **Resumability foundation:** Because context is aggregated from completed steps, a resumed run will have access to all prior step outputs.

## Next Steps (Stage 4+)

- **Stage 4:** Scheduling integration (cron triggers for morning/evening runs)
- **Stage 5:** Frontend visibility (orchestration run history, step status, manual triggers)
- **Future polish:** Include adaptive suggestion content in review summary text
