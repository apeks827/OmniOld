# Phase 7 Adaptive Suggestions Design

## Purpose

Phase 7 introduces **Adaptive Suggestions** for the daily review flow so Opti can do more than describe what happened. The system should:

1. explain **why execution quality degraded**,
2. propose **small concrete adaptations** for the current plan or working style,
3. optionally surface **new task candidates** when the review reveals missing work.

The design goal is to keep this layer **structured, typed, and auditable**. LLM output should be constrained into explicit contracts, while deterministic fallback logic must remain available when the model is unavailable, low-confidence, or produces invalid output.

---

## Scope

This document defines:

- typed schemas for explanation and suggestion payloads,
- taxonomy enums used by analysis and persistence,
- storage approach for review metadata and suggestion lifecycle,
- integration points for `LLMService`,
- deterministic fallback rules for bottleneck detection.

This document does **not** define:

- final UI rendering,
- acceptance workflow implementation details,
- migration DDL,
- prompt copy or localization text.

---

## Design Principles

1. **Structured over freeform** — model output must map to typed contracts.
2. **Explain before suggesting** — adaptations should be grounded in execution evidence.
3. **Suggestion lifecycle must be trackable** — candidates should persist with explicit status.
4. **Fallback must be deterministic** — basic insights should still work without LLM dependence.
5. **Personal-product pragmatism** — keep storage simple, SQLite-friendly, and inspectable.

---

## Data Contracts

### Taxonomies

#### Bottlenecks

Allowed bottleneck taxonomy:

- `capacity_mismatch`
- `focus_fragmentation`
- `unexpected_meetings`
- `low_energy_afternoon`
- `overestimation`

#### Candidate Kinds

Allowed adaptation candidate taxonomy:

- `reduce_scope`
- `schedule_buffer`
- `increase_energy`
- `delegate_task`
- `create_min_viable_version`

---

## Pydantic Schemas

The schemas below should be treated as the canonical application-layer contracts for Phase 7.

```python
from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class BottleneckType(str, Enum):
    CAPACITY_MISMATCH = "capacity_mismatch"
    FOCUS_FRAGMENTATION = "focus_fragmentation"
    UNEXPECTED_MEETINGS = "unexpected_meetings"
    LOW_ENERGY_AFTERNOON = "low_energy_afternoon"
    OVERESTIMATION = "overestimation"


class CandidateKind(str, Enum):
    REDUCE_SCOPE = "reduce_scope"
    SCHEDULE_BUFFER = "schedule_buffer"
    INCREASE_ENERGY = "increase_energy"
    DELEGATE_TASK = "delegate_task"
    CREATE_MIN_VIABLE_VERSION = "create_min_viable_version"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ExecutionExplanation(BaseModel):
    summary_text: str = Field(
        ..., description="Short natural-language explanation of what most likely limited execution quality."
    )
    primary_bottleneck: BottleneckType = Field(
        ..., description="Primary dominant bottleneck selected from the approved taxonomy."
    )
    contributing_factors: List[BottleneckType] = Field(
        default_factory=list,
        description="Secondary contributing bottlenecks. Should not duplicate primary_bottleneck.",
    )
    evidence_refs: List[str] = Field(
        default_factory=list,
        description="Opaque references to structured evidence, such as task ids, metric keys, or event ids.",
    )


class AdaptationCandidate(BaseModel):
    candidate_kind: CandidateKind = Field(
        ..., description="Type of suggested adaptation from the approved taxonomy."
    )
    target_ref: Optional[str] = Field(
        default=None,
        description="Reference to a target entity such as a task id, block id, day plan id, or routine id.",
    )
    proposed_change: str = Field(
        ..., description="Specific proposed change, written so it can later be reviewed or accepted by the user."
    )
    reason_summary: str = Field(
        ..., description="Brief reason connecting the adaptation to observed execution evidence."
    )
    acceptance_required: bool = Field(
        default=True,
        description="Whether explicit user approval is required before applying the change.",
    )


class TaskCandidate(BaseModel):
    text: str = Field(
        ..., description="Text for a proposed new task revealed by the review."
    )
    priority: TaskPriority = Field(
        ..., description="Suggested priority for the proposed task."
    )
    reason_summary: str = Field(
        ..., description="Short explanation for why this task should exist."
    )


class AdaptiveSuggestionsPayload(BaseModel):
    execution_explanation: ExecutionExplanation
    adaptation_candidates: List[AdaptationCandidate] = Field(default_factory=list)
    task_candidates: List[TaskCandidate] = Field(default_factory=list)
```

### Contract Notes

#### `ExecutionExplanation`

Purpose:
- explain the observed execution failure mode in a concise, user-readable way,
- anchor the rest of the suggestions in a dominant bottleneck,
- preserve references to evidence used by either deterministic or LLM analysis.

Field guidance:
- `summary_text`: 1-3 sentences, should summarize pattern rather than restate raw metrics.
- `primary_bottleneck`: exactly one taxonomy value.
- `contributing_factors`: zero or more secondary bottlenecks.
- `evidence_refs`: references such as `metric:completion_rate`, `task:123`, `calendar_event:456`, `session_block:afternoon`.

#### `AdaptationCandidate`

Purpose:
- describe a reversible adaptation proposal that can be shown, accepted, or dismissed.

Field guidance:
- `candidate_kind`: constrained taxonomy to keep downstream handling stable.
- `target_ref`: nullable because some suggestions are global rather than attached to one entity.
- `proposed_change`: should be implementation-ready or close to it.
- `reason_summary`: must connect proposal back to actual evidence.
- `acceptance_required`: defaults to `True`; auto-application should not be the default posture.

#### `TaskCandidate`

Purpose:
- capture missing follow-up work discovered during review.

Field guidance:
- `text`: should be short enough to become a task title directly.
- `priority`: intentionally simple for the first phase.
- `reason_summary`: explains why the task was generated, preventing “mystery tasks.”

---

## Example Payload

```json
{
  "execution_explanation": {
    "summary_text": "The day appears overplanned relative to available execution time, with several important tasks slipping late into the day and remaining unfinished.",
    "primary_bottleneck": "capacity_mismatch",
    "contributing_factors": ["overestimation", "low_energy_afternoon"],
    "evidence_refs": [
      "metric:completion_rate",
      "metric:late_tasks",
      "block:afternoon",
      "task:task_42"
    ]
  },
  "adaptation_candidates": [
    {
      "candidate_kind": "reduce_scope",
      "target_ref": "plan:2026-03-25",
      "proposed_change": "Cut tomorrow's must-do list from 7 items to the top 3 meaningful tasks.",
      "reason_summary": "Low completion and repeated spillover indicate the plan exceeds realistic capacity.",
      "acceptance_required": true
    },
    {
      "candidate_kind": "schedule_buffer",
      "target_ref": "block:afternoon",
      "proposed_change": "Reserve a 45-minute unscheduled buffer after lunch for overruns or interruptions.",
      "reason_summary": "The afternoon shows delay accumulation and unfinished work arriving too late.",
      "acceptance_required": true
    }
  ],
  "task_candidates": [
    {
      "text": "Review why afternoon tasks routinely start late",
      "priority": "medium",
      "reason_summary": "Repeated delay patterns suggest a persistent workflow issue worth investigating."
    }
  ]
}
```

---

## Storage Plan

Phase 7 needs to preserve both:

1. **review-level explanation metadata**, and
2. **individual adaptation candidates with lifecycle state**.

### Option A: New `daily_review_metadata` Table

Recommended when review enrichment is expected to grow beyond a single JSON blob.

Suggested responsibility:
- one row per review,
- stores explanation payload and related structured analysis metadata,
- keeps review table narrower and cleaner.

Example logical fields:

- `id`
- `review_id` (FK / unique)
- `execution_explanation_json`
- `task_candidates_json`
- `analysis_source` (`llm`, `deterministic`, `hybrid`)
- `analysis_version`
- `created_at`
- `updated_at`

Benefits:
- explicit boundary for post-review analytics,
- easier versioning of metadata format,
- avoids overloading base review row.

Tradeoff:
- adds one more table/join.

### Option B: JSON Column on Existing `reviews` Table

Recommended when implementation speed and minimal schema expansion matter more than normalization.

Possible columns:
- `execution_explanation_json`
- `task_candidates_json`
- `analysis_source`
- `analysis_version`

Benefits:
- simpler query path for initial rollout,
- fewer joins,
- pragmatic for a personal SQLite-first product.

Tradeoff:
- review table becomes responsible for both core review data and enrichment metadata.

### Recommendation

If the current `reviews` table is already broad or likely to gain more AI-derived review artifacts, prefer a dedicated **`daily_review_metadata`** table.

If the current schema is still lean and Phase 7 is being introduced incrementally, adding JSON columns to **`reviews`** is acceptable for the first implementation.

Either path is valid, but the contract should stay the same at the application layer.

---

## `adaptation_candidates` Persistence Table

Adaptive suggestions should not live only inside a review blob. They need lifecycle tracking because the user may accept, dismiss, or revisit them later.

### Required Table

Create a separate `adaptation_candidates` table.

Suggested logical fields:

- `id`
- `review_id`
- `candidate_kind`
- `target_ref`
- `proposed_change`
- `reason_summary`
- `acceptance_required`
- `status` — enum-like text with allowed values:
  - `pending`
  - `accepted`
  - `dismissed`
- `accepted_at` (nullable)
- `dismissed_at` (nullable)
- `created_at`
- `updated_at`

### Why Separate Persistence Matters

This allows the system to:
- show unresolved suggestions later,
- avoid re-suggesting already dismissed items too aggressively,
- measure which suggestions are actually useful,
- create a clean handoff between analysis and execution/application flows.

### Status Semantics

- `pending`: candidate generated and shown, not yet resolved.
- `accepted`: user explicitly accepted it; downstream application may already be executed or queued.
- `dismissed`: user rejected it; system should keep history and potentially reduce repetition.

---

## Integration with `LLMService`

### Role of `LLMService`

`LLMService` should generate a structured adaptive review payload from:

- daily review metrics,
- task execution outcomes,
- lateness/spillover signals,
- calendar interruption signals if available,
- energy-related or time-block patterns if available,
- optionally the user’s written reflection.

### Expected Generation Flow

1. Collect structured review evidence.
2. Build a bounded prompt with:
   - allowed bottleneck taxonomy,
   - allowed candidate kinds,
   - instructions to return strict JSON matching the schema.
3. Ask `LLMService` to produce:
   - one `ExecutionExplanation`,
   - zero or more `AdaptationCandidate` items,
   - zero or more `TaskCandidate` items.
4. Validate the response through Pydantic.
5. If validation fails or confidence is insufficient, fall back to deterministic analysis.
6. Persist explanation metadata and candidate rows.

### Prompting Constraints

The prompt should explicitly require:
- selection only from approved taxonomies,
- concise grounded explanations,
- no speculative diagnosis unsupported by evidence,
- small practical proposals instead of generic productivity advice,
- no automatic application decisions.

### Suggested Service Boundary

A clean service boundary could look like:

```python
class AdaptiveSuggestionService:
    def generate_for_review(self, review_id: str) -> AdaptiveSuggestionsPayload:
        ...
```

Internally:
- read review evidence,
- call `LLMService` if enabled,
- validate response,
- run fallback if needed,
- persist outputs.

### Recommended `LLMService` Output Strategy

Use a response mode that is as close as possible to schema-constrained JSON. The application layer should never trust raw prose output.

Minimum validation checks:
- all enums are allowed,
- required fields are present,
- `contributing_factors` does not duplicate `primary_bottleneck`,
- candidate counts remain bounded,
- text lengths remain sane for UI display.

---

## Deterministic Fallback Analysis

Fallback logic should produce a minimal but reliable explanation even when the LLM path is unavailable.

### Purpose of Fallback

- preserve feature availability,
- ensure explainability remains stable,
- provide a baseline diagnosis that the LLM can later outperform but not replace operationally.

### Inputs

Possible deterministic inputs:
- `completion_rate`
- `late_tasks`
- `carryover_tasks`
- `context_switch_count`
- `calendar_interruptions`
- `afternoon_completion_rate`
- `estimated_vs_actual_ratio`
- `deep_work_blocks_completed`

### Example Classification Rules

These rules are intentionally simple and inspectable.

#### `capacity_mismatch`
Use when workload clearly exceeded realistic execution capacity.

Example rule:
- if `completion_rate < 0.5` and `late_tasks > 3`, then `capacity_mismatch`

Additional supporting signals:
- high carryover,
- many unfinished planned tasks,
- task volume significantly above historical median.

#### `focus_fragmentation`
Use when the day shows repeated interruption or excessive switching.

Example rule:
- if `context_switch_count >= 8` and `deep_work_blocks_completed == 0`, then `focus_fragmentation`

Supporting signals:
- many short task attempts,
- low completion across multiple categories rather than one overloaded block.

#### `unexpected_meetings`
Use when external events disrupted the plan.

Example rule:
- if `calendar_interruptions >= 2` and `planned_focus_time_lost_minutes >= 90`, then `unexpected_meetings`

Supporting signals:
- concentration of misses around meeting windows,
- substantial schedule displacement after noon.

#### `low_energy_afternoon`
Use when afternoon execution drops materially relative to morning.

Example rule:
- if `afternoon_completion_rate < 0.4` and `morning_completion_rate - afternoon_completion_rate >= 0.3`, then `low_energy_afternoon`

Supporting signals:
- heavy slippage after lunch,
- repeated deferment of cognitively demanding work into late hours.

#### `overestimation`
Use when duration estimates are consistently too optimistic.

Example rule:
- if `estimated_vs_actual_ratio >= 1.5` across at least 3 tasks, then `overestimation`

Supporting signals:
- tasks marked as started but not completed within their planned windows,
- repeated manual rescheduling of the same work.

### Rule Ordering

Because multiple rules may trigger, fallback should use explicit priority ordering. Recommended order:

1. `unexpected_meetings`
2. `capacity_mismatch`
3. `focus_fragmentation`
4. `low_energy_afternoon`
5. `overestimation`

Rationale:
- external disruption should win over internal interpretation when clearly evidenced,
- capacity mismatch is a strong default when the plan simply does not fit,
- fragmentation and energy patterns are more behavioral/temporal refinements,
- overestimation often contributes but is not always the dominant daily bottleneck.

### Fallback Explanation Output

Fallback should still emit a valid `ExecutionExplanation`.

Example:

```python
ExecutionExplanation(
    summary_text="The plan appears larger than the day could realistically support, with multiple tasks finishing late or not finishing at all.",
    primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
    contributing_factors=[BottleneckType.OVERESTIMATION],
    evidence_refs=["metric:completion_rate", "metric:late_tasks"]
)
```

### Fallback Candidate Generation

Deterministic fallback may optionally generate a small number of adaptation candidates, for example:

- `capacity_mismatch` -> `reduce_scope`, `schedule_buffer`
- `focus_fragmentation` -> `schedule_buffer`
- `unexpected_meetings` -> `schedule_buffer`, `delegate_task`
- `low_energy_afternoon` -> `increase_energy`, `create_min_viable_version`
- `overestimation` -> `create_min_viable_version`, `reduce_scope`

These should remain conservative and easy to explain.

---

## Suggested Mapping from Bottlenecks to Candidate Kinds

This mapping is not a hard rule, but it provides a stable default behavior.

| Primary bottleneck | Likely candidate kinds |
|---|---|
| `capacity_mismatch` | `reduce_scope`, `schedule_buffer`, `create_min_viable_version` |
| `focus_fragmentation` | `schedule_buffer`, `reduce_scope` |
| `unexpected_meetings` | `schedule_buffer`, `delegate_task` |
| `low_energy_afternoon` | `increase_energy`, `create_min_viable_version` |
| `overestimation` | `create_min_viable_version`, `reduce_scope` |

This mapping is useful for:
- deterministic fallback generation,
- post-validation sanity checks on LLM output,
- future ranking logic.

---

## Evidence References

`evidence_refs` should use lightweight, inspectable identifiers rather than embedding raw evidence blobs in the explanation contract.

Examples:
- `metric:completion_rate`
- `metric:late_tasks`
- `metric:context_switch_count`
- `task:abc123`
- `calendar_event:evt_456`
- `block:afternoon`
- `review_note:user_reflection`

This keeps the explanation portable while still allowing drill-down in logs or UI.

---

## Validation and Guardrails

### Hard Requirements

- Only approved taxonomy values are valid.
- Empty or generic `summary_text` should be rejected if it does not reference the observed pattern.
- `proposed_change` must be concrete and action-oriented.
- Duplicate adaptation candidates should be deduplicated before persistence.
- Candidate count should be capped, e.g. maximum 3 adaptation candidates and 3 task candidates per review.

### Safety / Product Posture

- suggestions are advisory, not auto-executed by default,
- acceptance is explicit for plan-changing operations,
- stored rationale should remain human-auditable,
- avoid medical or strongly psychological interpretations from weak evidence.

---

## Recommended Rollout Sequence

1. Implement contracts and schema validation.
2. Add review metadata storage path (`daily_review_metadata` or JSON on `reviews`).
3. Add `adaptation_candidates` table and persistence lifecycle.
4. Implement deterministic fallback first.
5. Add `LLMService` generation with strict validation.
6. Add UI for display and accept/dismiss actions.
7. Add quality review based on acceptance/dismissal outcomes.

This order keeps the feature usable even before LLM quality is fully tuned.

---

## Final Recommendation

For Phase 7, the cleanest architecture is:

- **typed contracts in the domain/application layer**,
- **review-level explanation metadata stored either in `daily_review_metadata` or JSON columns on `reviews`**,
- **a dedicated `adaptation_candidates` table for lifecycle tracking**,
- **`LLMService` used as a structured generator, never as an unvalidated prose source**,
- **deterministic fallback rules that guarantee baseline functionality**.

This gives Opti a practical adaptive suggestion system that stays inspectable, bounded, and evolution-friendly.
