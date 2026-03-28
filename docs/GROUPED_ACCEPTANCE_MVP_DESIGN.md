# Grouped Acceptance MVP Design

**Date:** 2026-03-28  
**Role:** architect  
**Context:** Post-Stage 13 Phase 5 (grouped rendering shipped; grouped acceptance not implemented)  
**Status:** Revised design approved in principle; **backend + frontend implementation still required**

---

## Executive Summary

**Current shipped state:**
- Group metadata (`task_candidate_groups`) is already exposed in the daily review API.
- Frontend already renders grouped sections.
- Acceptance is still single-candidate only.
- There is **no backend endpoint/service/model yet** for grouped acceptance.

**This document is not a “contract-only” note.** It now explicitly defines the implementation work that must be built for MVP:
1. New backend endpoint
2. New backend service orchestration method
3. New backend response model(s)
4. Frontend store/API/modal/group-state updates
5. Tests for full success, partial failure, and idempotent retry posture

**MVP decision:** still **SHIP**, but only after the implementation below is built and verified.

**Key revisions in this pass:**
- Clarifies that grouped acceptance is **not implemented yet** and requires concrete backend work
- Resolves batch tag format to **Option B: `batch-{date}` everywhere**
- Defines an explicit **partial-failure frontend contract** so failed candidates can be tracked, rendered, and retried deterministically

---

## 1. Problem Statement

Current grouped UX stops halfway:
- the user can visually understand that several suggestions belong together;
- but they still must accept them one by one;
- and there is no batch-safe, explicit recovery contract for partial failures.

That creates repetitive interaction for the common case:
> “Yes, these 3 errands are all valid — accept them together.”

The MVP should reduce that friction **without inventing fake hierarchy**.

---

## 2. MVP Scope

### 2.1 What Ships

#### Backend
Build the following new backend functionality:
1. `POST /api/v1/suggestions/task-candidate-groups/{group_id}/accept`
2. `TaskCandidateService.accept_group_and_materialize(...)`
3. New group-accept response model(s), including per-candidate success/failure mapping
4. Shared batch-tag generation for grouped acceptance using **`batch-{date}`**
5. Alignment of existing attachment materialization to the same batch-tag format

#### Frontend
Build the following frontend behavior:
1. Add **“Accept all N”** to each grouped section
2. Extend `AcceptanceModal.vue` with **group mode**
3. Add store/API support for grouped accept
4. On partial failure, remove successful candidates, keep failed ones visible, and attach per-candidate error state
5. Support retry by letting the user re-run grouped accept on the remaining failed candidates, or accept them individually

### 2.2 What Does NOT Ship

- Parent/subtask materialization
- Fake “group task” semantics
- Grouped dismiss
- Automatic scheduling/calendar mutation
- Cross-group bulk actions
- Automatic rollback/undo for partial success
- Planner expansion
- LLM-based group reasoning

### 2.3 Core Materialization Rule

Grouped accept creates **N independent tasks**.

That is the core honesty constraint:
- no parent task;
- no subtasks;
- no hidden structural relationship;
- only a shared batch tag indicating they were accepted/materialized together on the same day.

---

## 3. Mandatory Clarification: This Requires New Backend Implementation

The previous draft read too much like a contract proposal. To be explicit:

**None of the following grouped-accept artifacts exist yet and must be implemented:**
- the API endpoint;
- the service orchestration method;
- the response model for grouped acceptance;
- the controller logic that translates partial success into a structured response;
- the frontend client/store logic that consumes that response.

### 3.1 Required Backend Deliverables

#### API layer
Add a new endpoint in:
- `opti/api/v1/suggestions.py`

#### Domain/service layer
Add grouped orchestration in:
- `opti/domains/suggestions/task_candidate_service.py`

#### Models / response types
Add new model(s) in:
- `opti/domains/suggestions/models.py`

At minimum, grouped accept needs a response object richer than `created_task_ids`; it must carry **candidate-level mapping** so the frontend can deterministically update its state after a partial result.

### 3.2 Required Implementation Behavior

The grouped endpoint must do real orchestration, not just describe intent:
1. Resolve the target group and its currently pending candidate IDs
2. Validate `materialization_option` / `attach_to_task_id`
3. Iterate through candidates and call existing single-candidate acceptance/materialization logic where possible
4. Collect per-candidate success/failure results
5. Return a structured group result
6. Return full success vs partial success distinctly
7. Use the same batch-tag semantics as attach materialization

### 3.3 Why This Is Not “Doc-Only” Work

Without backend implementation, frontend cannot safely ship grouped accept because it would have no authoritative source for:
- which candidates succeeded;
- which candidates failed;
- which task IDs were created for which candidates;
- which shared batch tag was applied.

So this MVP is only complete when **endpoint + service + response model + frontend consumption + tests** all land together.

---

## 4. Batch Tag Decision

## 4.1 Chosen Option

**Choose Option B:** standardize on

```text
batch-{date}
```

Example:

```text
batch-2026-03-28
```

### 4.2 Why Option B Wins

The current code already uses attachment-specific shared-tag semantics via:
- `_apply_attachment_materialization()`
- current format: `batch-attachment-{date}`

The earlier proposal (`batch-{group_type}-{date}`) creates a mismatch and unnecessary branching:
- grouped accept would use one format;
- attachment materialization would use another;
- “same-day accepted together” semantics would fragment across multiple tag shapes;
- batch grouping in UI/queries becomes harder for low value.

`batch-{date}` is the simpler and more stable rule:
- one date-scoped batch format everywhere;
- no accidental semantic divergence between grouped accept and attach flows;
- no group-type naming drift;
- lower collision concern because same-day collision is acceptable by design for this MVP.

### 4.3 Meaning of the Batch Tag in MVP

`batch-{date}` does **not** mean “this exact logical group only.”

It means:
> these tasks were materialized/attached within the same batch context on that day.

That is sufficient for MVP, because the tag is only lightweight shared context, not a strong relational identity.

### 4.4 Required Code Change

To make the design internally consistent, existing attachment materialization must also be updated:

**Current behavior:**
```python
batch_tag = f"batch-attachment-{today_str}"
```

**Required behavior:**
```python
batch_tag = f"batch-{today_str}"
```

This means grouped accept and attach-to-task both converge on the same batch tag rule.

### 4.5 Test Impact

Update/add tests to assert:
- grouped accept applies `batch-{date}` to all created tasks;
- attach materialization also applies `batch-{date}`;
- same-day grouped and attached tasks may intentionally share the same batch tag.

That shared-tag overlap is acceptable and intentional in MVP.

---

## 5. Backend Contract

### 5.1 New Endpoint

```http
POST /api/v1/suggestions/task-candidate-groups/{group_id}/accept
```

**Query parameters:**
- `materialization_option`: `create_today` | `create_tomorrow` | `attach_to_task`
- `attach_to_task_id`: UUID, required only for `attach_to_task`

**Request body:** none

The backend resolves the group server-side and operates on its currently pending members.

### 5.2 Response Shape

The previous draft used only `created_task_ids`, which is insufficient for frontend partial-failure handling.

The grouped response must include **candidate-level result mapping**.

#### Full Success (`200 OK`)

```json
{
  "message": "Group acceptance completed",
  "group_id": "errand_batch",
  "accepted_count": 3,
  "failed_count": 0,
  "accepted": [
    {
      "candidate_id": "cand-1",
      "task_id": "task-1"
    },
    {
      "candidate_id": "cand-2",
      "task_id": "task-2"
    },
    {
      "candidate_id": "cand-3",
      "task_id": "task-3"
    }
  ],
  "failures": [],
  "shared_batch_tag": "batch-2026-03-28",
  "duplicate_warnings": [
    {
      "candidate_id": "cand-1",
      "detected": true,
      "similar_tasks": []
    }
  ],
  "placement_recommendations": [
    {
      "candidate_id": "cand-1",
      "task_id": "task-1",
      "placement_json": {}
    }
  ],
  "day_context_warning": null
}
```

#### Partial Success (`207 Multi-Status`)

```json
{
  "message": "Group acceptance partially completed",
  "group_id": "errand_batch",
  "accepted_count": 2,
  "failed_count": 1,
  "accepted": [
    {
      "candidate_id": "cand-1",
      "task_id": "task-1"
    },
    {
      "candidate_id": "cand-2",
      "task_id": "task-2"
    }
  ],
  "failures": [
    {
      "candidate_id": "cand-3",
      "reason": "Task candidate not found"
    }
  ],
  "shared_batch_tag": "batch-2026-03-28",
  "duplicate_warnings": [],
  "placement_recommendations": [],
  "day_context_warning": null
}
```

### 5.3 Why `accepted[]` Is Required

The frontend must know which candidate IDs succeeded.

`created_task_ids` alone is not enough, because after a 207 the UI must:
- remove successful candidates from the visible pending list;
- keep failed candidates visible;
- attach error state to the failed candidates;
- allow retry only for those failed candidates.

So the canonical contract is:
- `accepted[]: [{ candidate_id, task_id }]`
- `failures[]: [{ candidate_id, reason }]`

A flat `created_task_ids` array may still be returned as a convenience field if desired, but it is not sufficient as the primary state-update contract.

### 5.4 Error Responses

- `404` — group not found, or group exists but no pending candidates remain
- `400` — invalid option / missing `attach_to_task_id`
- `500` — unexpected unhandled server failure before any structured result can be returned

### 5.5 Recommended Domain Models

Add a dedicated result type, for example:

```python
@dataclass
class GroupAcceptedItem:
    candidate_id: str
    task_id: str


@dataclass
class GroupFailureItem:
    candidate_id: str
    reason: str


@dataclass
class GroupMaterializedResult:
    group_id: str
    accepted_count: int
    failed_count: int
    accepted: list[GroupAcceptedItem]
    failures: list[GroupFailureItem]
    shared_batch_tag: str | None
    duplicate_warnings: list[DuplicateWarning]
    placement_recommendations: list[dict]
    day_context_warning: DayContextWarning | None
```

Exact typing can vary, but the candidate-level mapping is mandatory.

---

## 6. Backend Implementation Design

### 6.1 New Service Method

Add a real orchestration method in:
- `opti/domains/suggestions/task_candidate_service.py`

Example signature:

```python
async def accept_group_and_materialize(
    self,
    group_id: str,
    materialization_option: Optional[MaterializationOption] = None,
    attach_to_task_id: Optional[str] = None,
) -> GroupMaterializedResult:
    ...
```

### 6.2 Service Flow

1. Resolve all candidates belonging to `group_id`
2. Filter to pending candidates only
3. If none remain, return `404`
4. Precompute the shared batch tag for the request: `batch-{today}`
5. Iterate candidate-by-candidate
6. For each candidate:
   - call existing single-candidate `accept_and_materialize(...)`
   - if successful, ensure the created task receives `batch-{today}`
   - collect `{candidate_id, task_id}`
   - collect duplicate warning / placement output if present
7. If one candidate fails:
   - record `{candidate_id, reason}`
   - continue with the remaining candidates
8. Return:
   - `200` if all succeeded
   - `207` if some succeeded and some failed
   - `207` or `404` for edge cases where none succeed, depending on actual resolved state

### 6.3 Transaction Posture

Do **not** wrap the entire group in one cross-candidate transaction.

Reason:
- single-candidate materialization is already atomic;
- grouped acceptance should preserve successful task creations even if one later candidate fails;
- MVP must report partial success honestly, not rollback unrelated successes.

### 6.4 Shared Tag Application

Grouped acceptance needs a helper equivalent to attachment tagging.

Two valid implementation shapes:
1. apply `batch-{date}` after each successful materialization;
2. extend existing materialization helpers so grouped accept and attach both call a shared batch-tag function.

**Recommendation:** factor shared tagging into one helper, so both grouped accept and `_apply_attachment_materialization()` use identical tag semantics.

### 6.5 Attach-to-Task Behavior in Group Mode

If the user selects `attach_to_task` in group mode:
- each accepted candidate still creates its own independent task;
- each new task is tagged with `batch-{date}`;
- the target task also receives the same `batch-{date}`;
- there is still no parent/subtask relationship.

That keeps grouped attach semantically aligned with existing Stage 13 attachment materialization.

---

## 7. Frontend Contract for Partial Failure

This section closes the biggest missing piece from the previous draft.

### 7.1 Required Frontend State Model

After a `207 Multi-Status`, frontend must not guess based on missing cards alone. It should explicitly track failure state by candidate ID.

Add store-level failure tracking, for example:

```typescript
const groupAcceptFailures = ref<Record<string, string>>({})
```

Where:
- key = `candidate_id`
- value = human-readable failure reason from backend

This state should be updated only from the structured response:
- remove/mark accepted candidates using `accepted[].candidate_id`
- keep failed candidates pending
- set `groupAcceptFailures[candidate_id] = reason`

### 7.2 Required Group Accept Store Behavior

For `acceptTaskCandidateGroup(...)`, the store must:

1. Submit the group accept request
2. On `200`:
   - clear prior failure markers for candidates in the group
   - mark/remove all accepted candidates
3. On `207`:
   - mark/remove accepted candidates using `accepted[]`
   - keep failed candidates in `pending` state
   - populate `groupAcceptFailures` for failed candidate IDs
4. On a later successful retry of a failed candidate:
   - clear that candidate’s failure marker

### 7.3 Why Existing Draft Logic Was Insufficient

The earlier draft tried to infer accepted candidates from `created_task_ids`. That is not reliable for UI reconciliation.

The UI needs candidate IDs, not only task IDs, because the visible items in `SuggestionsPage.vue` are candidate cards.

### 7.4 Required UI Rendering for Failed Candidates

After a partial success, failed candidates remain in the same grouped section, but each failed card should render an inline error state.

Minimum MVP rendering:
- candidate card stays visible;
- candidate gets a red or amber status container/badge;
- inline text: `Failed to accept: {reason}`;
- normal Accept button remains available for individual retry;
- group header button changes from “Accept all N” to reflect remaining pending items.

Example rendering intent:

```vue
<div v-if="groupAcceptFailures[candidate.id]" class="mt-2 rounded-md border border-red-200 bg-red-50 p-2 text-sm text-red-800">
  Failed to accept: {{ groupAcceptFailures[candidate.id] }}
</div>
```

### 7.5 Group Header Behavior After Partial Failure

After a partial result:
- successfully accepted candidates disappear from the pending group list;
- failed candidates remain;
- the group count shrinks to the remaining pending candidates;
- if more than one failed candidate remains, the group-level button still works and now effectively means “retry remaining failed candidates together.”

That gives MVP retry support **without adding a special new backend route**.

### 7.6 Retry Behavior

#### Individual retry
The user can click the normal per-candidate Accept action on a failed card.

#### Group retry
If multiple failed candidates remain in the same group, the user can click the group-level button again.

Because the backend resolves only currently pending group members, the retry request naturally applies only to the remaining failed candidates.

### 7.7 Failure-State Clearing Rules

Failure state should be cleared when:
- the candidate is successfully accepted later;
- the candidate is dismissed;
- the daily review is re-fetched/refreshed.

This prevents stale error decorations from lingering after state convergence.

---

## 8. Frontend Changes

### 8.1 Suggestions Page

Add **“Accept all N”** to grouped sections in `opti-frontend/src/pages/SuggestionsPage.vue`.

Behavior:
- opens `AcceptanceModal` in group mode;
- disabled immediately on submit to reduce duplicate clicks;
- after a partial result, button label/count reflects remaining pending items only.

### 8.2 Acceptance Modal Group Mode

Extend `opti-frontend/src/features/suggestions/AcceptanceModal.vue` to support:
- single-candidate mode (existing)
- grouped mode (new)

Group mode must show:
- group candidate list
- count preview
- explicit copy:
  - “This will create N separate tasks”
  - “All created tasks will receive shared batch tag `batch-{date}`”
- same materialization options as single-candidate mode

### 8.3 Store Additions

In `opti-frontend/src/stores/suggestions.ts`, add:
- `acceptTaskCandidateGroup(...)`
- `groupAcceptFailures`
- helper(s) to clear/update candidate-level failure markers

Recommended response type:

```typescript
type GroupAcceptResponse = {
  accepted_count: number
  failed_count: number
  accepted: Array<{ candidate_id: string; task_id: string }>
  failures: Array<{ candidate_id: string; reason: string }>
  shared_batch_tag: string | null
  duplicate_warnings?: Array<{ candidate_id: string; detected: boolean; similar_tasks: unknown[] }>
  placement_recommendations?: Array<{ candidate_id: string; task_id: string; placement_json: unknown }>
  day_context_warning?: DayContextWarning | null
}
```

### 8.4 API Client

Add `acceptTaskCandidateGroup(...)` in:
- `opti-frontend/src/api/suggestions.ts`

The client must treat `207` as a successful structured response path, not as a generic failure.

### 8.5 Toast Behavior

- `200`: `✅ 3 tasks created`
- `207`: `⚠️ 2 tasks created, 1 failed`
- complete failure without structured result: `❌ Group acceptance failed`

Toast is summary only. The real recovery surface is the inline failed-candidate state.

---

## 9. Idempotency and Retry Posture

These were optional critic improvements, but the minimum hardening should be called out in the MVP design.

### 9.1 Immediate Button Disable

On submit, disable the confirm button and the group header button immediately until the request resolves.

This reduces accidental double-submit without changing backend semantics.

### 9.2 Backend Idempotent Convergence

If some candidates in the group were already accepted before a retry:
- backend should operate only on currently pending candidates;
- already accepted candidates should not create duplicates;
- if no pending members remain, return `404` for the group accept call.

### 9.3 MVP Retry Rule

Retry is allowed, but not automatic.

The user may:
- retry the remaining group;
- retry failed candidates individually.

No automatic background retry loop is needed.

---

## 10. Optional Improvements (Not MVP-Blocking)

### 10.1 Undo for Partial Success

High UX value, but not required for MVP.

Reason to defer:
- requires reliable deletion/rollback semantics for already-created tasks;
- increases edge-case surface;
- not necessary to make grouped accept usable.

### 10.2 Dedicated “Retry Failed” Button

Nice enhancement, but not mandatory.

Because the remaining failed cards stay in the group, the existing group action can already serve as “retry remaining” after partial success.

A dedicated button may still be added later if Sergey wants a clearer recovery affordance.

---

## 11. Validation Plan

### 11.1 Backend Tests

Add/update tests for:
- full group success
- partial success with one failed candidate
- all remaining candidates already resolved / no pending members
- attach-to-task in group mode
- shared batch tag = `batch-{date}`
- attachment materialization also uses `batch-{date}` after refactor/alignment

### 11.2 Frontend Tests

Add/update tests for:
- grouped modal rendering
- partial success store reconciliation using `accepted[]` and `failures[]`
- failed candidate inline error rendering
- retry of remaining failed candidates
- immediate button disable during submission

### 11.3 Manual QA Checklist

- [ ] Group accept creates N independent tasks
- [ ] No parent/subtask structure is introduced
- [ ] All created tasks receive `batch-{date}`
- [ ] Attachment materialization also uses `batch-{date}`
- [ ] `207` response removes successful candidates and leaves failed ones visible
- [ ] Failed candidates show inline error reason
- [ ] User can retry failed candidates individually
- [ ] User can retry remaining failed candidates via the group button
- [ ] Double-clicking accept does not create duplicate tasks

---

## 12. Effort Estimate

### Backend
- endpoint + response model(s): 3-5 hours
- grouped orchestration method: 4-6 hours
- shared batch-tag alignment/refactor: 1-2 hours
- tests: 4-6 hours

**Backend subtotal:** 12-19 hours

### Frontend
- group button + modal mode: 3-4 hours
- store/API integration: 3-5 hours
- partial-failure error rendering + retry behavior: 2-4 hours
- tests: 3-5 hours

**Frontend subtotal:** 11-18 hours

### QA / doc updates
- manual QA + final doc/status updates: 3-5 hours

**Total:** 26-42 hours

---

## 13. Risks and Mitigations

### Risk 1: Partial Failure UX Confusion
**Mitigation:** candidate-level `failures[]` contract + inline per-card error state + retry on remaining group

### Risk 2: Duplicate Creation via Double Submit
**Mitigation:** disable buttons immediately + backend resolves only pending candidates

### Risk 3: Batch Tag Semantics Drift
**Mitigation:** standardize all same-day batch tagging on `batch-{date}` and update `_apply_attachment_materialization()` accordingly

### Risk 4: Over-designing Group Identity
**Mitigation:** keep batch tag as lightweight context only; do not overload it as a strong relational key

---

## 14. Success Criteria

### Must Have
- [ ] Backend grouped accept endpoint exists
- [ ] Backend grouped orchestration service exists
- [ ] Backend grouped response model exists
- [ ] Grouped accept returns candidate-level success/failure mapping
- [ ] Shared batch tag is standardized to `batch-{date}`
- [ ] `_apply_attachment_materialization()` is aligned to the same tag format
- [ ] Frontend removes accepted candidates after partial success
- [ ] Frontend keeps failed candidates visible with inline error state
- [ ] User can retry failed candidates individually or by re-running the reduced group
- [ ] Tests cover 200 and 207 flows

### Post-MVP
- [ ] Dedicated retry-failed button
- [ ] Undo partial success
- [ ] Grouped dismiss
- [ ] Larger-scale batch optimization

---

## 15. Implementation Order

1. **Backend first**
   - add response model(s)
   - add grouped service method
   - add endpoint
   - align attachment batch-tag format
   - add backend tests

2. **Frontend second**
   - add group API client/store flow
   - add group modal mode
   - add candidate-level failure rendering
   - add retry behavior on remaining candidates
   - add frontend tests

3. **QA and final doc/status updates**

This order matters because frontend partial-failure handling depends on the final backend response shape.

---

## 16. Files to Change

### Backend
- `opti/domains/suggestions/models.py`
- `opti/domains/suggestions/task_candidate_service.py`
- `opti/api/v1/suggestions.py`

### Backend tests
- `tests/unit/domains/suggestions/test_task_candidate_service.py`
- `tests/integration/api/test_suggestions.py`
- any existing attachment/day-aware acceptance tests that assert old batch-tag behavior

### Frontend
- `opti-frontend/src/pages/SuggestionsPage.vue`
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue`
- `opti-frontend/src/stores/suggestions.ts`
- `opti-frontend/src/api/suggestions.ts`
- `opti-frontend/src/types/suggestion.ts`
- locale files for new copy

### Docs after implementation lands
- `docs/STAGE13_SUMMARY.md`
- `docs/SMART_SUGGESTIONS_PHASED_PLAN.md`

---

## 17. Final Recommendation

**Recommendation: SHIP after implementation**

The feature remains a good MVP because it is:
- high-value for a repeated user action;
- bounded in scope;
- honest about materialization semantics;
- recoverable under partial failure;
- aligned with existing deterministic acceptance logic.

But the critical correction is this:

> grouped acceptance is **not** already real just because the design names an endpoint.

It becomes shippable only when the concrete backend and frontend work above is built, and when batch-tag semantics and partial-failure UI are implemented exactly enough to avoid ambiguity.

---

**End of revised design**
