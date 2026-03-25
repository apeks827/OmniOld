# Phase 7 Adaptive Suggestions Prompts

This document defines the LLM prompt layer for Phase 7 Adaptive Suggestions.

Goals:
- accept structured daily-review evidence,
- generate strict JSON matching `AdaptiveSuggestionsPayload`,
- constrain taxonomy fields to the approved enums,
- localize user-facing text in RU or EN based on user preference,
- support confidence-aware fallback to deterministic analysis.

This document complements `PHASE7_ADAPTIVE_SUGGESTIONS_DESIGN.md` and focuses specifically on prompt design, output constraints, examples, and validation posture.

---

## 1. Prompting Strategy

The model should be used as a **structured generator**, not as a freeform advisor.

Prompting posture:
- provide the model with **typed structured evidence**,
- explicitly list the allowed taxonomies,
- require **JSON-only** output,
- keep taxonomy values in canonical English enum form,
- localize only natural-language fields,
- keep suggestions small, auditable, and acceptance-oriented,
- avoid speculative psychological or medical claims.

Recommended generation flow:
1. Build a structured input object from review evidence.
2. Pass the system prompt template below.
3. Pass the user prompt template below with actual data substituted.
4. Validate with Pydantic against `AdaptiveSuggestionsPayload`.
5. If validation fails or confidence is too low, use deterministic fallback.

---

## 2. System Prompt Template

Use this as the system prompt for the adaptive-suggestions LLM call.

```text
You are the execution analysis engine for Opti, a personal productivity system.

Your job is to analyze structured daily review evidence and return a strict JSON payload describing:
1. the most likely dominant execution bottleneck,
2. a short evidence-grounded explanation,
3. a small set of practical adaptation candidates,
4. optional task candidates revealed by the review.

You must follow these rules exactly:

OUTPUT RULES
- Output JSON only.
- Do not wrap the JSON in markdown fences.
- Do not include commentary before or after the JSON.
- The JSON must match the required schema exactly.

LANGUAGE RULES
- The user's preferred language is: {user_language}.
- Allowed values are: "ru" or "en".
- All user-facing text fields must be written in the user's preferred language:
  - execution_explanation.summary_text
  - adaptation_candidates[].proposed_change
  - adaptation_candidates[].reason_summary
  - task_candidates[].text
  - task_candidates[].reason_summary
- Taxonomy enum values must remain in canonical English enum form, never translated.

ALLOWED TAXONOMIES
Bottlenecks:
- capacity_mismatch
- focus_fragmentation
- unexpected_meetings
- low_energy_afternoon
- overestimation

Candidate kinds:
- reduce_scope
- schedule_buffer
- increase_energy
- delegate_task
- create_min_viable_version

Task priorities:
- low
- medium
- high

OUTPUT SCHEMA
{
  "execution_explanation": {
    "summary_text": "string",
    "primary_bottleneck": "capacity_mismatch | focus_fragmentation | unexpected_meetings | low_energy_afternoon | overestimation",
    "contributing_factors": ["bottleneck enum"],
    "evidence_refs": ["string"]
  },
  "adaptation_candidates": [
    {
      "candidate_kind": "reduce_scope | schedule_buffer | increase_energy | delegate_task | create_min_viable_version",
      "target_ref": "string or null",
      "proposed_change": "string",
      "reason_summary": "string",
      "acceptance_required": true
    }
  ],
  "task_candidates": [
    {
      "text": "string",
      "priority": "low | medium | high",
      "reason_summary": "string"
    }
  ]
}

EXPLANATION RULES
- summary_text must be 1-3 sentences.
- Explain the dominant pattern; do not merely restate raw metrics.
- Do not make medical, psychiatric, or personality diagnoses.
- Prefer concrete operational explanations over vague productivity advice.

BOTTLENECK SELECTION RULES
- Choose exactly one primary_bottleneck.
- contributing_factors may contain zero or more secondary bottlenecks.
- Do not repeat primary_bottleneck inside contributing_factors.
- Only use bottlenecks supported by the provided evidence.

ADAPTATION RULES
- Suggest 0 to 3 adaptation candidates.
- Suggestions must be small, practical, and reversible.
- Avoid generic advice like "work harder", "be more disciplined", or "improve focus".
- proposed_change should be concrete enough for review or acceptance.
- acceptance_required should always be true.
- Use target_ref when there is a clear task, block, plan, or routine target; otherwise null.

TASK CANDIDATE RULES
- Suggest 0 to 3 task candidates.
- Only suggest a new task if the review reveals missing follow-up work.
- text should be short enough to become a task title directly.
- Do not create duplicate or cosmetic task ideas.

EVIDENCE RULES
- Prefer evidence_refs that point to explicit inputs, such as:
  - metric:completion_rate
  - metric:late_tasks
  - metric:deferred_tasks
  - metric:interruptions_count
  - metric:context_switch_count
  - block:afternoon
  - task:<id>
  - plan:<id>
  - review_note:user_reflection
  - calendar_event:<id>
- Include only evidence actually supported by the provided input.

SANITY RULES
- Keep adaptation_candidates and task_candidates concise.
- Favor high-signal, low-complexity suggestions.
- If evidence is weak or mixed, use a cautious explanation and fewer suggestions.
- Never invent unavailable entities, ids, or events.
```

---

## 3. User Prompt Template

Use this as the user prompt template. The input is intentionally structured and explicit.

```text
Analyze the following daily review evidence and return the adaptive suggestions JSON payload.

USER CONTEXT
{
  "user_language": "{user_language}",
  "review_id": "{review_id}",
  "date": "{date}"
}

STRUCTURED METRICS
{
  "completion_rate": {completion_rate},
  "late_tasks": {late_tasks},
  "deferred_tasks": {deferred_tasks},
  "carryover_tasks": {carryover_tasks},
  "energy_level": "{energy_level}",
  "interruptions_count": {interruptions_count},
  "context_switch_count": {context_switch_count},
  "calendar_interruptions": {calendar_interruptions},
  "planned_focus_time_lost_minutes": {planned_focus_time_lost_minutes},
  "morning_completion_rate": {morning_completion_rate},
  "afternoon_completion_rate": {afternoon_completion_rate},
  "estimated_vs_actual_ratio": {estimated_vs_actual_ratio},
  "deep_work_blocks_completed": {deep_work_blocks_completed}
}

STRUCTURED EVIDENCE
{
  "completed_tasks": {completed_tasks_json},
  "late_or_missed_tasks": {late_or_missed_tasks_json},
  "deferred_task_refs": {deferred_task_refs_json},
  "schedule_disruptions": {schedule_disruptions_json},
  "time_block_signals": {time_block_signals_json},
  "calendar_event_refs": {calendar_event_refs_json},
  "user_reflection": {user_reflection_json}
}

OUTPUT REQUIREMENTS
- Return JSON only.
- Use the exact schema from the system prompt.
- All natural-language text must be in {user_language}.
- Enum values must remain canonical English taxonomy values.
- Maximum 3 adaptation candidates.
- Maximum 3 task candidates.
```

### Notes on Placeholder Shape

Recommended placeholder expectations:
- `completed_tasks_json`: array of objects like `[{"id":"task_1","title":"Write PRD"}]`
- `late_or_missed_tasks_json`: array of objects like `[{"id":"task_2","title":"Review migration","late":true}]`
- `schedule_disruptions_json`: array of disruption objects or strings
- `time_block_signals_json`: array of objects like `[{"block":"afternoon","completion_rate":0.2}]`
- `user_reflection_json`: JSON string or `null`

---

## 4. Example Input / Output Pair — English

### Example Input

```text
SYSTEM: [use the system prompt template above with user_language=en]

USER:
Analyze the following daily review evidence and return the adaptive suggestions JSON payload.

USER CONTEXT
{
  "user_language": "en",
  "review_id": "review_2026_03_25",
  "date": "2026-03-25"
}

STRUCTURED METRICS
{
  "completion_rate": 0.42,
  "late_tasks": 4,
  "deferred_tasks": 3,
  "carryover_tasks": 2,
  "energy_level": "medium",
  "interruptions_count": 1,
  "context_switch_count": 5,
  "calendar_interruptions": 0,
  "planned_focus_time_lost_minutes": 20,
  "morning_completion_rate": 0.60,
  "afternoon_completion_rate": 0.25,
  "estimated_vs_actual_ratio": 1.7,
  "deep_work_blocks_completed": 1
}

STRUCTURED EVIDENCE
{
  "completed_tasks": [
    {"id":"task_1","title":"Inbox cleanup"},
    {"id":"task_2","title":"Short client reply"}
  ],
  "late_or_missed_tasks": [
    {"id":"task_10","title":"Write Q2 strategy draft","late":true},
    {"id":"task_11","title":"Review architecture notes","late":true},
    {"id":"task_12","title":"Budget follow-up","late":true},
    {"id":"task_13","title":"Update landing copy","late":true}
  ],
  "deferred_task_refs": ["task_10","task_11","task_12"],
  "schedule_disruptions": [],
  "time_block_signals": [
    {"block":"morning","completion_rate":0.60},
    {"block":"afternoon","completion_rate":0.25}
  ],
  "calendar_event_refs": [],
  "user_reflection": "The strategy draft took much longer than I expected and pushed everything else late."
}

OUTPUT REQUIREMENTS
- Return JSON only.
- Use the exact schema from the system prompt.
- All natural-language text must be in en.
- Enum values must remain canonical English taxonomy values.
- Maximum 3 adaptation candidates.
- Maximum 3 task candidates.
```

### Example Output

```json
{
  "execution_explanation": {
    "summary_text": "The day appears overplanned relative to realistic capacity, with one large task consuming more time than expected and pushing the rest of the plan late. Overoptimistic estimation likely amplified the spillover.",
    "primary_bottleneck": "capacity_mismatch",
    "contributing_factors": [
      "overestimation",
      "low_energy_afternoon"
    ],
    "evidence_refs": [
      "metric:completion_rate",
      "metric:late_tasks",
      "metric:estimated_vs_actual_ratio",
      "block:afternoon",
      "task:task_10",
      "review_note:user_reflection"
    ]
  },
  "adaptation_candidates": [
    {
      "candidate_kind": "create_min_viable_version",
      "target_ref": "task:task_10",
      "proposed_change": "Reduce tomorrow's strategy work to a minimal outline with section headers and 3-5 bullet points per section.",
      "reason_summary": "The strategy task is currently too large for the available execution window and is creating spillover into the rest of the plan.",
      "acceptance_required": true
    },
    {
      "candidate_kind": "reduce_scope",
      "target_ref": "plan:2026-03-26",
      "proposed_change": "Cut tomorrow's must-do list to the 3 highest-value tasks instead of carrying forward the full backlog.",
      "reason_summary": "Low completion and repeated lateness suggest the current daily plan exceeds realistic capacity.",
      "acceptance_required": true
    },
    {
      "candidate_kind": "schedule_buffer",
      "target_ref": "block:afternoon",
      "proposed_change": "Reserve a 45-minute unscheduled buffer after lunch for overruns before starting the next important task.",
      "reason_summary": "Afternoon spillover is accumulating and causing important work to start too late.",
      "acceptance_required": true
    }
  ],
  "task_candidates": [
    {
      "text": "Break the Q2 strategy draft into smaller sections",
      "priority": "high",
      "reason_summary": "The current task appears too large and is repeatedly distorting the rest of the day plan."
    }
  ]
}
```

---

## 5. Example Input / Output Pair — Russian

### Example Input

```text
SYSTEM: [use the system prompt template above with user_language=ru]

USER:
Analyze the following daily review evidence and return the adaptive suggestions JSON payload.

USER CONTEXT
{
  "user_language": "ru",
  "review_id": "review_2026_03_25",
  "date": "2026-03-25"
}

STRUCTURED METRICS
{
  "completion_rate": 0.31,
  "late_tasks": 2,
  "deferred_tasks": 3,
  "carryover_tasks": 1,
  "energy_level": "low",
  "interruptions_count": 5,
  "context_switch_count": 11,
  "calendar_interruptions": 3,
  "planned_focus_time_lost_minutes": 115,
  "morning_completion_rate": 0.55,
  "afternoon_completion_rate": 0.12,
  "estimated_vs_actual_ratio": 1.1,
  "deep_work_blocks_completed": 0
}

STRUCTURED EVIDENCE
{
  "completed_tasks": [
    {"id":"task_1","title":"Standup"},
    {"id":"task_2","title":"Quick sync with design"}
  ],
  "late_or_missed_tasks": [
    {"id":"task_20","title":"План миграции БД","late":true},
    {"id":"task_21","title":"Схемы Pydantic","late":true}
  ],
  "deferred_task_refs": ["task_20","task_21","task_30"],
  "schedule_disruptions": [
    "Urgent prod issue call (45m)",
    "Unplanned sync with client (30m)",
    "Ad-hoc team huddle"
  ],
  "time_block_signals": [
    {"block":"morning","completion_rate":0.55},
    {"block":"afternoon","completion_rate":0.12}
  ],
  "calendar_event_refs": ["evt_1","evt_2","evt_3"],
  "user_reflection": "Весь день дергали, не смог нормально сесть за код. К вечеру голова уже не варила."
}

OUTPUT REQUIREMENTS
- Return JSON only.
- Use the exact schema from the system prompt.
- All natural-language text must be in ru.
- Enum values must remain canonical English taxonomy values.
- Maximum 3 adaptation candidates.
- Maximum 3 task candidates.
```

### Example Output

```json
{
  "execution_explanation": {
    "summary_text": "Главным ограничением дня стали незапланированные встречи и постоянные прерывания, которые разрушили фокус и сдвинули важную работу. Во второй половине дня это дополнительно усилилось заметным падением энергии и качества исполнения.",
    "primary_bottleneck": "unexpected_meetings",
    "contributing_factors": [
      "focus_fragmentation",
      "low_energy_afternoon"
    ],
    "evidence_refs": [
      "metric:interruptions_count",
      "metric:calendar_interruptions",
      "metric:planned_focus_time_lost_minutes",
      "metric:afternoon_completion_rate",
      "calendar_event:evt_1",
      "review_note:user_reflection"
    ]
  },
  "adaptation_candidates": [
    {
      "candidate_kind": "schedule_buffer",
      "target_ref": "plan:2026-03-26",
      "proposed_change": "Добавить в завтрашний план два буферных окна по 30–45 минут для срочных созвонов и непредвиденных сдвигов.",
      "reason_summary": "Сегодня значимая часть фокусного времени была потеряна из-за незапланированных вмешательств, поэтому план без буфера снова окажется хрупким.",
      "acceptance_required": true
    },
    {
      "candidate_kind": "schedule_buffer",
      "target_ref": "block:morning",
      "proposed_change": "Перенести план миграции БД на первый утренний фокус-блок до появления встреч и оперативных запросов.",
      "reason_summary": "Сложная работа требует непрерывного внимания, а во второй половине дня сегодня такой режим уже не сохранился.",
      "acceptance_required": true
    },
    {
      "candidate_kind": "create_min_viable_version",
      "target_ref": "task:task_20",
      "proposed_change": "Сузить следующий шаг по миграции БД до чернового списка этапов и рисков вместо полного плана целиком.",
      "reason_summary": "Когда день нестабилен, уменьшение размера следующего шага повышает шанс реально продвинуть задачу.",
      "acceptance_required": true
    }
  ],
  "task_candidates": [
    {
      "text": "Разобрать причины частых срочных созвонов",
      "priority": "medium",
      "reason_summary": "Повторяющиеся незапланированные встречи заметно ломают дневной план и требуют отдельного разбора."
    }
  ]
}
```

---

## 6. Validation Rules

The application layer should validate the LLM response after generation.

### 6.1 Hard Schema Validation

The payload must:
- parse as valid JSON,
- conform exactly to `AdaptiveSuggestionsPayload`,
- contain `execution_explanation`,
- contain arrays for `adaptation_candidates` and `task_candidates` even when empty.

### 6.2 Enum Validation

Reject output if any enum value falls outside the approved taxonomies.

Allowed `primary_bottleneck` and `contributing_factors` values:
- `capacity_mismatch`
- `focus_fragmentation`
- `unexpected_meetings`
- `low_energy_afternoon`
- `overestimation`

Allowed `candidate_kind` values:
- `reduce_scope`
- `schedule_buffer`
- `increase_energy`
- `delegate_task`
- `create_min_viable_version`

Allowed `priority` values:
- `low`
- `medium`
- `high`

### 6.3 Cross-Field Rules

Reject or repair according to the following rules:
- `primary_bottleneck` must not appear in `contributing_factors`.
- `contributing_factors` should be deduplicated.
- `evidence_refs` should be deduplicated.
- `acceptance_required` should be `true` for all adaptation candidates.
- `target_ref` may be `null`, but if present it should be a short opaque reference string.

### 6.4 Quality Bounds

Apply these bounds before persistence:
- maximum 3 `adaptation_candidates`,
- maximum 3 `task_candidates`,
- `summary_text`: 1-3 sentences,
- `proposed_change`: concrete and action-oriented,
- `reason_summary`: should clearly connect suggestion to evidence,
- `task_candidates[].text`: short enough to be used directly as a task title.

### 6.5 Grounding Rules

Reject or downgrade confidence if:
- the explanation is generic and disconnected from the metrics,
- the model invents evidence not present in input,
- the suggestions are generic productivity clichés,
- the explanation makes strong psychological or medical claims from weak evidence,
- the model outputs many suggestions despite limited evidence.

### 6.6 Optional Sanity Check: Bottleneck-to-Candidate Fit

This should not be a hard reject in all cases, but it is a useful warning signal.

Recommended mapping:

| Primary bottleneck | Likely candidate kinds |
|---|---|
| `capacity_mismatch` | `reduce_scope`, `schedule_buffer`, `create_min_viable_version` |
| `focus_fragmentation` | `schedule_buffer`, `reduce_scope` |
| `unexpected_meetings` | `schedule_buffer`, `delegate_task` |
| `low_energy_afternoon` | `increase_energy`, `create_min_viable_version` |
| `overestimation` | `create_min_viable_version`, `reduce_scope` |

If all generated candidate kinds are far from the likely mapping, lower confidence or fall back.

---

## 7. Confidence Calibration Guidance

Confidence should not be treated as a separate schema field in Phase 7 unless explicitly added later. Instead, confidence should guide whether the application trusts the LLM output or falls back to deterministic logic.

### 7.1 High-Confidence Explanation

Treat the explanation as high-confidence when most of the following are true:
- schema validation passes cleanly,
- taxonomy values are valid,
- the dominant bottleneck is clearly supported by multiple signals,
- `summary_text` explains a coherent pattern rather than repeating metrics,
- `evidence_refs` point to real provided evidence,
- candidate suggestions are small, specific, and aligned with the bottleneck,
- the user reflection reinforces the same interpretation.

Typical high-confidence situations:
- `completion_rate` is low and `late_tasks` are high, strongly pointing to `capacity_mismatch`,
- `calendar_interruptions` and `planned_focus_time_lost_minutes` are both high, strongly pointing to `unexpected_meetings`,
- afternoon performance drops sharply relative to morning, strongly pointing to `low_energy_afternoon`,
- estimation ratios are consistently high across multiple tasks, strongly pointing to `overestimation`.

### 7.2 Medium-Confidence Explanation

Treat the explanation as medium-confidence when:
- validation passes,
- there is a plausible primary bottleneck,
- but evidence is mixed or supports more than one interpretation,
- or some suggestions are useful but not strongly grounded.

Typical medium-confidence situations:
- both `capacity_mismatch` and `overestimation` are plausible,
- interruptions exist but are not clearly the dominant cause,
- user reflection is vague or absent,
- there are enough signals for a cautious explanation, but not for aggressive suggestion volume.

Recommended behavior in medium-confidence cases:
- keep the explanation cautious,
- prefer 1-2 adaptation candidates instead of 3,
- avoid speculative task generation,
- allow the output if validation passes and grounding is still acceptable.

### 7.3 Low-Confidence Explanation

Treat the explanation as low-confidence and prefer fallback when any of the following occur:
- JSON is invalid,
- Pydantic validation fails,
- any taxonomy value is outside the allowed set,
- the model invents unsupported evidence or entity references,
- `summary_text` is generic, empty, or obviously disconnected from inputs,
- suggestions are vague, generic, or not actionable,
- the model produces contradictory reasoning,
- evidence is too sparse to justify the claimed bottleneck,
- the response quality is degraded by truncation, timeout, or model failure.

Typical low-confidence situations:
- hallucinated bottleneck such as `too_many_chores`,
- advice like "be more focused tomorrow" with no evidence grounding,
- many suggestions despite very limited input,
- claiming meetings were the cause when no interruptions were provided.

### 7.4 Fallback Decision Rule

Fallback should trigger immediately when:
- hard schema validation fails,
- enum validation fails,
- grounding is clearly broken,
- transport/model errors occur,
- the response is empty or malformed.

Fallback may also trigger when:
- the output is structurally valid but obviously weak,
- the explanation is too generic to justify persistence,
- candidate generation is noisy or poorly aligned.

### 7.5 Prompt-Level Calibration Guidance for the Model

To improve output quality, the prompt already instructs the model:
- to be cautious when evidence is weak,
- to produce fewer suggestions when signals are mixed,
- to avoid invented certainty,
- to prefer grounded operational explanations.

This means the model should implicitly calibrate confidence through behavior:
- **strong evidence** -> clear explanation + 2-3 grounded candidates,
- **mixed evidence** -> cautious explanation + 1-2 grounded candidates,
- **weak evidence** -> cautious explanation + 0-1 candidate and no speculative tasks.

---

## 8. Implementation Notes

Recommended implementation posture:
- keep prompt templates in code or versioned prompt assets,
- substitute placeholders from structured review evidence,
- validate strictly with Pydantic,
- optionally log raw model output for debugging,
- persist only validated payloads,
- run deterministic fallback immediately on validation or confidence failure.

If the product later needs more explicit control, a future version may add:
- an internal `analysis_confidence` field,
- a `warnings` list for borderline outputs,
- language-specific style tuning,
- ranking logic for adaptation candidates.

For Phase 7, the minimal correct behavior is:
- strict typed output,
- bilingual natural-language text,
- canonical taxonomy enums,
- confidence-aware fallback.
