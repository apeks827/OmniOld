# Stage 13 Phase 6: Optional LLM Enhancement — Revised Bounded Design

**Date:** 2026-03-28  
**Status:** Revised after critic review  
**Context:** Phases 1-5 shipped; Phase 6 remains optional and must stay contract-honest  
**Author:** architect role

---

## Executive Summary

The previous Phase 6 design was too loose in five important ways:

1. it assumed a meaningful deterministic `0.50-0.79` borderline band already existed, but the current heuristics mostly produce either `>=0.80` or nothing;
2. it let the LLM act like a detector instead of a bounded evaluator;
3. it mixed attachment types that do **not** map cleanly to current `attach_to_task` semantics;
4. it understated the fact that attachment detection feeds **listing, grouping, and acceptance**;
5. it relied on the current `LLMService.generate_suggestions_raw()` path, which does **not** guarantee single-attempt hard-timeout fail-open behavior.

## Final Recommendation

**SHIP a much narrower Phase 6 slice** — but only in this revised form:

- **scope: `related_work` only**;
- **LLM evaluates only pre-supplied deterministic borderline opportunities**;
- **LLM may return only `promote | keep | drop` for supplied opportunity IDs**;
- **LLM-refined opportunities are surface-only and must not drive default `attach_to_task` recommendation**;
- **one bounded batch call per request**;
- **dedicated single-attempt LLM helper with explicit hard timeout, no retry, fail-open**.

If we are unwilling to add the new deterministic borderline prefilter and the dedicated no-retry LLM helper, then **Phase 6 should be deferred entirely**.

---

## 1. Exact Revised Scope

### In scope

A single optional enhancement:

- **LLM refinement of deterministic borderline `related_work` opportunities only**

This means:

- we keep all current deterministic detection;
- we add a new deterministic prefilter that creates a small, honest set of **borderline `related_work` candidate-to-task pairs**;
- we let the LLM evaluate those already-supplied pairs and decide whether each pair should be:
  - `promote` → surfaced to the user as an optional related-work attach choice;
  - `keep` → remain below surface threshold;
  - `drop` → discarded.

### Explicitly out of scope

- `errand_batch`
- `event_attached`
- day-context-enhanced generation prompt work
- any LLM invention of new targets, new attachment types, or new groupings
- any change to current `attach_to_task` materialization semantics
- any LLM-driven default recommendation of `attach_to_task`
- any per-candidate LLM loop

### Why only `related_work`

This is the only type that cleanly maps to current shipped semantics:

- `related_work` already points to an **existing task** via `target_task_id`
- current `attach_to_task` MVP materializes as **independent task + shared batch tag** against an existing task

The other types do not fit cleanly:

- `event_attached` points at a **calendar event**, not a task, so it is not contract-honest to treat it as `attach_to_task`
- `errand_batch` is a **cluster/category hint**, not a stable target task relation

So Phase 6 must not widen beyond `related_work`.

---

## 2. Exact Safe Prefilter Shape

## Hard truth about the current code

The current deterministic logic does **not** produce a meaningful borderline band for LLM refinement:

- `_detect_errands()` yields effectively `0.80+` when it matches, otherwise nothing useful
- `_detect_related_work()` currently yields `0.80+` when it matches, otherwise nothing
- `_detect_event_attached()` yields `0.85`

So the old idea of “refine existing `0.50-0.79` opportunities” is not real enough to ship.

## Required Phase 6 addition

Add a **new deterministic borderline prefilter** specifically for `related_work`.

### New internal concept

Introduce a pre-surface candidate type, e.g.:

```python
@dataclass
class BorderlineRelatedWorkOpportunity:
    opportunity_id: str
    candidate_id: str
    candidate_text: str
    candidate_tags: list[str]
    target_task_id: str
    target_task_title: str
    target_task_tags: list[str]
    deterministic_score: float  # always 0.60 - 0.79
    deterministic_reasons: list[str]
```

This object is **not** surfaced directly to the API.

### Prefilter rules

A borderline `related_work` pair is eligible only when all of the following are true:

1. target task status is `pending` or `in_progress`
2. the pair does **not** already produce a deterministic surfaced `related_work` opportunity (`>=0.80`)
3. the pair matches at least one bounded weak anchor below

### Weak anchors that may create a borderline pair

Use only current available data: candidate text/tags, target task title/tags.

#### Anchor A: exact shared `project:` tag

If candidate and task share at least one exact `project:*` tag:

- base score: **0.74**
- reason: `same_project_tag`

#### Anchor B: one shared non-generic tag

If they share exactly one tag after removing generic tags such as:

```python
GENERIC_TAGS = {"work", "personal", "task", "tasks", "todo", "admin"}
```

then:

- base score: **0.62**
- reason: `single_shared_specific_tag`

#### Anchor C: weak lexical overlap

If title/token overlap is between **0.25 and 0.49** inclusive, and there is at least one overlapping token with length `>= 5`:

- base score: **0.60 + min((overlap - 0.25), 0.24) / 0.24 * 0.09**
- resulting range: **0.60 - 0.69**
- reason: `weak_token_overlap`

### Boost rule

Add **+0.05** if either of these combinations exists:

- `same_project_tag` + `weak_token_overlap`
- `single_shared_specific_tag` + `weak_token_overlap`

### Cap rule

Cap borderline deterministic score at **0.79**.

### Selection limits

To keep the later LLM call bounded:

- keep at most **2 borderline opportunities per candidate**
- keep at most **8 borderline opportunities per request** total
- sort by deterministic score descending, then by stable tuple `(candidate_id, target_task_id)`

### Important non-rule

Do **not** create borderline opportunities for:

- `errand_batch`
- `event_attached`
- tasks already surfaced deterministically at `>=0.80`

That is the honest prefilter needed to make Phase 6 real.

---

## 3. Exact LLM I/O Contract

The LLM is **not** allowed to detect anything from scratch.
It is only allowed to evaluate already-supplied deterministic borderline `related_work` pairs.

### Request shape

One batch request per API/service request:

```json
{
  "version": "stage13_phase6_related_work_v1",
  "mode": "evaluate_supplied_related_work_candidates_only",
  "opportunities": [
    {
      "opportunity_id": "cand-1::task-3",
      "candidate": {
        "id": "cand-1",
        "text": "Update alpha rollout notes",
        "tags": ["project:alpha", "planning"]
      },
      "target_task": {
        "id": "task-3",
        "title": "Finalize project alpha documentation",
        "tags": ["work", "project:alpha", "documentation"]
      },
      "deterministic_score": 0.74,
      "deterministic_reasons": ["same_project_tag"]
    }
  ]
}
```

### Response shape

```json
{
  "decisions": [
    {
      "opportunity_id": "cand-1::task-3",
      "action": "promote",
      "confidence": 0.86,
      "reason": "Both items are clearly part of the same alpha work stream."
    }
  ]
}
```

### Allowed actions

- `promote`
- `keep`
- `drop`

### Server-side interpretation

- `promote`
  - server converts the deterministic borderline pair into a surfaced `AttachmentOpportunity`
  - attachment type remains **exactly** `related_work`
  - target task remains **exactly** the supplied `target_task_id` / `target_task_title`
  - final surfaced confidence is clamped to **`0.80 - 0.89`**
- `keep`
  - do not surface; retain only for logs/debugging
- `drop`
  - discard

### Non-negotiable contract restrictions

The LLM must **not**:

- invent a new `target_task_id`
- invent a new `target_task_title`
- invent a new attachment type
- change `related_work` to `event_attached` or `errand_batch`
- invent new candidate IDs
- add new opportunities not present in input
- decide or imply materialization behavior

### Validation rules on the server

Any response item is rejected unless all are true:

1. `opportunity_id` exists in the request
2. `action` is one of `promote|keep|drop`
3. if `action == "promote"`, confidence is present and numeric
4. promoted confidence is clamped to `0.80 - 0.89`
5. output maps back to the original deterministic pair exactly

Anything invalid is treated as **no-op / fail-open**.

---

## 4. Exact Insertion Point(s)

The previous design understated this: attachment detection is a **shared upstream surface** for listing, grouping, and acceptance.
So the insertion must be explicit.

## Required split in attachment detection

### Keep existing deterministic method as recommendation-safe baseline

Current method stays recommendation-safe and deterministic, e.g.:

```python
async def detect_attachment_opportunities(...)
```

This method continues to return only deterministic surfaced opportunities (`>=0.80`) and remains the source of truth for recommendation-eligible attachment logic.

### Add a second presentation-oriented method

Add a new method, e.g.:

```python
async def detect_attachment_opportunities_for_presentation(
    self,
    candidates: list[dict],
    existing_tasks: list[Task],
    calendar_events: Optional[list[dict]] = None,
    enable_llm_related_work_refinement: bool = False,
) -> list[AttachmentOpportunity]
```

Behavior:

1. call the existing deterministic baseline method;
2. if LLM refinement is disabled/unavailable, return baseline result;
3. otherwise build borderline `related_work` pairs;
4. run one bounded LLM batch refinement;
5. append validated promoted related-work opportunities as **surface-only** opportunities;
6. return combined presentation list.

## Exact call sites

### A. Candidate listing API

**File:** `opti/api/v1/suggestions.py`

Where task candidates are serialized with `attachment_opportunities`, switch from the deterministic-only call to the new presentation method.

Reason:
- this is a read/presentation surface;
- LLM-refined related-work hints are acceptable here if clearly bounded.

### B. Grouping metadata API path

**File:** `opti/api/v1/suggestions.py` → `_compute_task_candidate_groups()`

Use the same presentation-oriented method.

Reason:
- grouping is already presentation metadata only;
- related-work grouping based on the same surfaced hints is acceptable.

### C. Day-aware acceptance service

**File:** `opti/domains/suggestions/day_aware_acceptance_service.py`

Use **both** paths explicitly:

1. deterministic baseline path for `recommended_option`
2. presentation path for returned `attachment_opportunities`

That means:

- `recommended_option` uses only deterministic recommendation-safe opportunities
- returned `attachment_opportunities` may include LLM-promoted related-work opportunities

This is the key guardrail against semantic drift.

---

## 5. Exact Guardrails to Prevent Recommendation / Semantic Drift

These guardrails are mandatory.

### Guardrail 1: `related_work` only

LLM refinement may operate only on borderline `related_work` pairs.

### Guardrail 2: explicit provenance on surfaced opportunities

Extend `AttachmentOpportunity` with provenance metadata, e.g.:

```python
class AttachmentOrigin(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM_REFINED = "llm_refined"
```

and add fields such as:

```python
origin: AttachmentOrigin = AttachmentOrigin.DETERMINISTIC
recommendation_eligible: bool = True
```

### Guardrail 3: LLM-promoted opportunities are not recommendation-eligible

All LLM-promoted opportunities must be emitted as:

- `origin = llm_refined`
- `recommendation_eligible = False`

### Guardrail 4: confidence cap below recommendation threshold

Even if the model returns `0.95`, server clamps promoted confidence to **max `0.89`**.

This ensures:

- surfaced option: yes
- default `attach_to_task` recommendation: no

### Guardrail 5: acceptance recommendation uses deterministic opportunities only

In `DayAwareAcceptanceService`, change the current attach recommendation rule from:

- `any opportunity with confidence >= 0.90`

to:

- `any opportunity with confidence >= 0.90 and recommendation_eligible is True`

### Guardrail 6: no contract widening of materialization

LLM refinement must not change what `attach_to_task` means.
It remains:

- create independent task
- apply shared batch tag to created task and chosen existing target task
- no parent/subtask semantics

### Guardrail 7: no LLM event / errand attach path

Do not let LLM output affect:

- `event_attached`
- `errand_batch`
- any event-based or cluster-only grouping that lacks a clean `attach_to_task` target

---

## 6. Exact Timeout / No-Retry / Fail-Open Mechanics

## Hard truth about current `LLMService`

The current `LLMService.generate_suggestions_raw()` path is **not sufficient** for this Phase 6 contract because it delegates to `_chat_json()`, which may do a second network call without `response_format` if the first call returns empty content.

That violates the promised posture:

- not strictly one attempt
- not strictly bounded by a single hard timeout budget

## Required dedicated helper

Add a new dedicated helper in `opti/core/llm_service.py`, for example:

```python
async def chat_json_once(
    self,
    sys_prompt: str,
    usr_prompt: str,
    *,
    timeout_seconds: float,
) -> Optional[str]:
```

### Required behavior

1. if LLM is disabled or base URL missing, return `None`
2. make **exactly one** HTTP request
3. do **not** retry
4. do **not** perform the current response-format fallback second request
5. enforce a hard wall-clock timeout
6. on timeout / HTTP error / invalid JSON / invalid shape, return `None`

### Exact timeout posture

Use both:

- `asyncio.timeout(2.5)` around the whole call
- `httpx.AsyncClient(timeout=2.0)` for the HTTP client

This gives a real hard upper bound for the Phase 6 path.

### Fail-open behavior

If anything goes wrong:

- listing still returns deterministic opportunities only
- grouping still returns deterministic groups only
- acceptance still computes recommendation from deterministic opportunities only
- no user-visible error is raised for this optional enhancement

### Logging

Add distinct log lines such as:

```text
INFO  phase6.related_work_llm batch_start request_opportunity_count=6
INFO  phase6.related_work_llm batch_complete promoted=2 kept=3 dropped=1
WARNING phase6.related_work_llm timeout fail_open=true
WARNING phase6.related_work_llm invalid_response fail_open=true
```

---

## 7. Implementation Shape

## Attachment models

Extend `AttachmentOpportunity` minimally:

```python
@dataclass
class AttachmentOpportunity:
    candidate_id: str
    candidate_text: str
    attachment_type: AttachmentType
    confidence: float
    target_task_id: Optional[str] = None
    target_task_title: Optional[str] = None
    group_id: Optional[str] = None
    group_reason: Optional[str] = None
    reason: str = ""
    origin: AttachmentOrigin = AttachmentOrigin.DETERMINISTIC
    recommendation_eligible: bool = True
```

## Attachment detection service

Add internal helpers roughly like:

```python
def _collect_borderline_related_work_opportunities(...)
async def _refine_related_work_borderline_batch(...)
async def detect_attachment_opportunities_for_presentation(...)
```

## API serialization

Optionally serialize provenance fields for debugging/UI honesty:

```json
{
  "origin": "deterministic" | "llm_refined",
  "recommendation_eligible": true | false
}
```

This is useful but not strictly required for user-facing copy if backend semantics are already enforced.

## Day-aware acceptance service

Internally separate:

- `recommendation_opportunities` ← deterministic baseline only
- `presented_attachment_opportunities` ← presentation path with optional LLM refinement

Then:

- compute `recommended_option` from `recommendation_opportunities`
- return `presented_attachment_opportunities` in API payload

---

## 8. Validation Plan

### Unit tests: deterministic prefilter

Add tests proving the new prefilter is real and bounded.

1. **creates borderline pair for exact shared `project:` tag only**
2. **creates borderline pair for one shared non-generic tag**
3. **creates borderline pair for weak token overlap in 0.25-0.49 range**
4. **does not create borderline pair when a deterministic surfaced `>=0.80` match already exists**
5. **does not create borderline pair for completed tasks**
6. **caps at 2 per candidate and 8 per request**

### Unit tests: LLM contract enforcement

1. rejects invented `opportunity_id`
2. rejects invalid actions
3. rejects promote without numeric confidence
4. clamps promoted confidence to `<=0.89`
5. rejects attempts to change attachment type or target task

### Unit tests: recommendation guardrails

1. LLM-promoted `0.89` related-work opportunity is surfaced but **not** recommended
2. deterministic `0.90+` related-work opportunity is still recommended
3. `recommended_option` ignores `recommendation_eligible=False`

### Unit tests: timeout / no retry

1. Phase 6 path uses the new single-attempt helper, not `generate_suggestions_raw()`
2. helper performs exactly one HTTP call
3. timeout returns `None` and listing/acceptance stay deterministic

### Integration tests

#### Listing
- candidate list includes deterministic opportunities when LLM disabled
- candidate list includes validated `llm_refined` related-work opportunity when mock LLM promotes
- invalid LLM response does not break endpoint

#### Grouping
- related-work groups may include LLM-promoted surfaced opportunities
- errand/event groups remain deterministic-only

#### Acceptance
- response may include `llm_refined` related-work option in `attachment_opportunities`
- `recommended_option` remains `create_today` / `create_tomorrow` unless deterministic `>=0.90` attach exists
- `attach_to_task` materialization semantics remain unchanged

---

## 9. Rollout / Flags

Recommended flag posture:

- default: **off**
- enable only behind a dedicated Phase 6 flag, e.g. `suggestions_phase6_related_work_llm_enabled`

Behavior by flag:

- off → all current shipped behavior remains deterministic-only
- on but LLM unavailable → deterministic-only, fail-open
- on and LLM available → presentation surfaces may include bounded `llm_refined` related-work options

No schema migration is required.

---

## 10. Cost / Value Assessment

### Value

This revised slice still has user value:

- catches semantically related work that deterministic tags/title overlap miss
- improves optional attach choices without altering the deterministic core

### Cost

This is more work than the previous doc admitted because it requires:

1. a new deterministic borderline prefilter
2. a new single-attempt LLM helper
3. provenance / recommendation-eligibility guardrails
4. tests across listing, grouping, and acceptance

### Honest assessment

This is no longer “just refine existing low-confidence opportunities.”
It is a small but real feature.
Still, it remains bounded enough to ship because:

- it touches only `related_work`
- it does not widen materialization semantics
- it does not let the LLM become a detector or recommender

---

## 11. Final Recommendation

**SHIP this revised narrow slice.**

But only with all of the following intact:

- real deterministic borderline prefilter first
- `related_work` only
- single batch call per request
- strict `promote | keep | drop` contract on supplied opportunity IDs only
- dedicated single-attempt hard-timeout LLM helper
- LLM-promoted opportunities marked `recommendation_eligible=False`
- promoted confidence capped below `0.90`
- deterministic baseline remains the only source for default `attach_to_task` recommendation

If any of those guardrails are dropped, the correct decision becomes **DEFER**.

---

## 12. What Changed From the Previous Phase 6 Draft

The revised design makes these corrections explicit:

- removed `errand_batch` and `event_attached` from LLM scope
- removed any ability for the LLM to invent targets or attachment types
- admitted that a real borderline deterministic prefilter must be added first
- admitted that the insertion point affects listing, grouping, and acceptance
- prevented LLM-refined opportunities from becoming default `attach_to_task` recommendations
- replaced use of `generate_suggestions_raw()` with a required dedicated one-shot helper

---

**End of Revised Phase 6 Design**
