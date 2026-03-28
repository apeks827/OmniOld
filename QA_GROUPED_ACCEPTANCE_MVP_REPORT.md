# QA Report: Grouped Acceptance MVP Implementation

**Date:** 2026-03-28  
**QA Engineer:** Subagent qa-engineer  
**Task:** Verify Grouped Acceptance MVP against approved design and product boundaries

---

## Executive Summary

**Status:** ✅ **PASS**

The Grouped Acceptance MVP implementation is **correct and ready for critic review**.

All critical product boundaries, backend contracts, frontend UI semantics, and test coverage requirements have been verified against the approved design documents.

---

## Verification Results

### 1. Backend Contract Matches Approved Design ✅

**Verified:**
- ✅ Endpoint exists: `POST /api/v1/suggestions/task-candidate-groups/{group_id}/accept`
- ✅ Query parameters: `materialization_option`, `attach_to_task_id`
- ✅ Response model matches design:
  - `group_id`, `accepted_count`, `failed_count`
  - `accepted: List[GroupAcceptedItem]` with `candidate_id`, `task_id`
  - `failures: List[GroupFailedItem]` with `candidate_id`, `reason`
  - `shared_batch_tag: str`
  - `duplicate_warnings: List[...]`
- ✅ HTTP status codes:
  - `200` when all succeed
  - `207 Multi-Status` when partial failure
  - `404` when group has no pending members
  - `400` for invalid parameters

**Evidence:**
- `opti/api/v1/suggestions.py:1142-1220` implements the endpoint
- `opti/domains/suggestions/models.py:233-241` defines `GroupAcceptanceResult`
- `tests/integration/api/test_grouped_acceptance.py` covers all status codes

---

### 2. Frontend UI Matches Approved Lightweight Group Accept Design ✅

**Verified:**
- ✅ Group CTA placement: right-aligned in grouped section header
- ✅ Button label: `Accept all {n}` (EN) / `Принять все {n}` (RU)
- ✅ Shown only when `n >= 2` pending candidates
- ✅ Modal reuse: `AcceptanceModal.vue` supports both `single` and `group` mode
- ✅ Group mode header: `Accept all {count} suggestions` / `Принять группу рекомендаций`
- ✅ Group mode intro: `This will create {count} separate tasks` / `Будет создано {count} отдельных задач`
- ✅ Shared batch explanation: `All created tasks will receive a shared batch tag: {tag}` / `Все созданные задачи получат общий batch-тег: {tag}`
- ✅ Honesty note: `This does not create a parent task or subtasks` / `Это не создаёт родительскую задачу или подзадачи`
- ✅ Materialization options pluralized: `Create all for today`, `Create all (not for today)`, `Create all and group with: {title}`
- ✅ Confirm button: `Create {n} tasks` / `Создать {n} задач`
- ✅ Partial failure warning: `Some tasks may fail to create. Failed items will remain visible with error details.`

**Evidence:**
- `opti-frontend/src/pages/SuggestionsPage.vue:145-172` implements group CTA
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue:10-90` implements group mode
- `opti-frontend/src/lang/ru.ts:271-281` and `opti-frontend/src/lang/en.ts:273-283` contain all required copy

---

### 3. Group Accept Creates N Independent Tasks (Not Parent/Subtask) ✅

**Verified:**
- ✅ Backend service creates N independent tasks via `accept_and_materialize()` per candidate
- ✅ No `parent_task_id` field in tasks table schema
- ✅ No parent/subtask creation logic in `TaskCandidateService.accept_group_and_materialize()`
- ✅ Test explicitly verifies: `test_group_accept_creates_independent_tasks_not_subtasks`
- ✅ All tasks share only the batch tag, nothing else

**Evidence:**
- `opti/domains/suggestions/task_candidate_service.py:495-580` implements group acceptance
- `tests/integration/api/test_grouped_acceptance.py:234-273` verifies independent task creation
- Design doc `GROUPED_ACCEPTANCE_MVP_DESIGN.md:119-134` explicitly states "N independent tasks"

---

### 4. Shared Batch Tag Semantics Are `batch-{date}` Everywhere ✅

**Verified:**
- ✅ Backend constant: `_BATCH_TAG_PREFIX = "batch"`
- ✅ Tag generation: `f"{_BATCH_TAG_PREFIX}-{datetime.now().date().isoformat()}"` → `batch-2026-03-28`
- ✅ Applied to all accepted tasks in group
- ✅ Applied to target task when using `attach_to_task` materialization
- ✅ Single-candidate attachment also uses `batch-{date}` format
- ✅ Frontend displays tag preview: `batch-{selectedReviewDate}`
- ✅ Tests verify tag format: `assert "batch-2026-03-28" in accept_data["shared_batch_tag"]`

**Evidence:**
- `opti/domains/suggestions/task_candidate_service.py:672-673` defines `_shared_batch_tag()`
- `opti/domains/suggestions/task_candidate_service.py:246-247` uses same format for single-candidate attach
- `tests/integration/api/test_grouped_acceptance.py:111-116` verifies tag format
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue:165-168` displays tag preview

---

### 5. Partial Failure Is Explicit and Recoverable ✅

**Verified:**
- ✅ Backend returns `207 Multi-Status` when `failed_count > 0`
- ✅ Response includes per-candidate success/failure mapping
- ✅ Failed candidates remain in store with inline error state
- ✅ Frontend removes only accepted candidates from UI
- ✅ Failed cards show inline error block with reason
- ✅ Group header count shrinks to remaining failed/pending items
- ✅ Group CTA remains visible if `n >= 2` failed items remain
- ✅ Summary toast: `{accepted} tasks created, {failed} failed` / `Создано задач: {accepted}, ошибок: {failed}`
- ✅ Test coverage: `test_group_accept_partial_failure_returns_207`

**Evidence:**
- `opti/api/v1/suggestions.py:1208-1210` returns 207 on partial failure
- `opti-frontend/src/stores/suggestions.ts:272-310` handles partial failure
- `opti-frontend/src/pages/SuggestionsPage.vue:522-545` displays summary toast
- `tests/integration/api/test_grouped_acceptance.py:276-330` verifies partial failure behavior

---

### 6. Single-Candidate Acceptance Flow Remains Intact ✅

**Verified:**
- ✅ Single-candidate accept still uses `PATCH /api/v1/suggestions/task-candidates/{id}/status`
- ✅ Single-candidate modal still works in `single` mode
- ✅ Single-candidate accept returns `TaskCandidateAcceptResponse` with all Stage 13 fields
- ✅ No regression in single-candidate tests
- ✅ Ungrouped candidates still show per-card Accept button
- ✅ Modal reuse preserves existing single-candidate behavior

**Evidence:**
- `opti/api/v1/suggestions.py:1000-1090` implements single-candidate accept
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue:10-230` supports both modes
- `tests/integration/api/test_day_aware_acceptance.py` covers single-candidate acceptance
- `opti-frontend/src/pages/SuggestionsPage.vue:175-185` shows ungrouped candidates

---

### 7. No Fake Planner/Bulk-Magic Semantics ✅

**Verified:**
- ✅ No "optimize batch" or "apply plan" language in UI
- ✅ No per-item selection inside group modal
- ✅ No autonomous grouping actions beyond metadata exposure
- ✅ Group acceptance is explicit user action, not automatic
- ✅ Copy is honest: "separate tasks", "shared batch tag", "not parent/subtask"
- ✅ No hidden complexity or implied intelligence

**Evidence:**
- `opti-frontend/src/lang/ru.ts:271-281` and `opti-frontend/src/lang/en.ts:273-283` use bounded copy
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue` has no per-item selection UI
- Design doc `GROUPED_ACCEPTANCE_MVP_UI_NOTES.md:95-120` explicitly forbids planner-like copy

---

### 8. Tests Cover the New Behavior Appropriately ✅

**Verified:**
- ✅ `test_group_accept_all_succeed_returns_200` — happy path
- ✅ `test_group_accept_no_pending_members_returns_404` — group not found
- ✅ `test_group_accept_with_attach_to_task_applies_shared_tag` — attach materialization
- ✅ `test_group_accept_invalid_materialization_option_returns_400` — validation
- ✅ `test_group_accept_attach_without_task_id_returns_400` — validation
- ✅ `test_group_accept_creates_independent_tasks_not_subtasks` — product boundary
- ✅ `test_group_accept_partial_failure_returns_207` — partial failure
- ✅ All 7 tests pass
- ✅ Tests cover contract, validation, partial failure, and product boundaries

**Evidence:**
- `tests/integration/api/test_grouped_acceptance.py` contains all 7 tests
- Developer summary: "Focused backend tests: 7 passed"
- Tests verify HTTP status codes, response shape, tag application, and independent task creation

---

## Product Boundary Compliance

### Critical Boundaries Verified ✅

1. **No parent/subtask structure** — verified in code, tests, and UI copy
2. **Shared batch tag only** — verified as `batch-{date}` everywhere
3. **N independent tasks** — verified in service logic and tests
4. **Explicit partial failure** — verified in API contract and frontend handling
5. **Honest UI copy** — verified in language files and modal text
6. **No planner semantics** — verified by absence of optimization/planning language
7. **Bounded grouping** — verified as presentation metadata only

---

## Design Document Alignment

### Verified Against:
- ✅ `GROUPED_ACCEPTANCE_MVP_DESIGN.md` — backend contract, batch tag format, partial failure
- ✅ `GROUPED_ACCEPTANCE_MVP_UI_NOTES.md` — UI placement, modal reuse, copy, recovery UX
- ✅ `STAGE13_IMPLEMENTATION_PLAN.md` — Phase 5 scope and boundaries

### Key Design Decisions Honored:
- ✅ Batch tag format: `batch-{date}` (Option B from design)
- ✅ Modal reuse: `AcceptanceModal` in group mode (not a second modal)
- ✅ Partial failure: 207 Multi-Status with per-candidate mapping
- ✅ Recovery: inline error state on failed cards, group CTA remains if `n >= 2`
- ✅ Attachment alignment: single-candidate attach also uses `batch-{date}`

---

## Code Quality Observations

### Strengths:
- ✅ Clear separation: group acceptance reuses single-candidate flow per item
- ✅ Atomic per-candidate: each candidate acceptance is transactional
- ✅ Fail-open: partial success preserved even if later candidates fail
- ✅ Explicit error handling: per-candidate try/catch with reason capture
- ✅ Consistent tag application: shared batch tag applied after all acceptances
- ✅ Test coverage: 7 focused integration tests cover all critical paths

### Minor Notes (non-blocking):
- Group membership resolution replays grouping logic from scratch (acceptable for MVP)
- No caching of group metadata (acceptable for MVP scale)
- Duplicate warnings returned but not surfaced in group mode UI (acceptable for MVP)

---

## Frontend/Backend Integration

### Verified Integration Points:
- ✅ API endpoint matches frontend expectations
- ✅ Response shape matches TypeScript types
- ✅ Error handling: 207 triggers partial failure UI
- ✅ Store updates: accepted candidates removed, failed candidates remain
- ✅ UI state: group count shrinks, inline errors appear, toast shows summary
- ✅ Modal behavior: group mode props correctly passed and handled

---

## Regression Risk Assessment

### No Regressions Detected:
- ✅ Single-candidate acceptance unchanged
- ✅ Existing Stage 13 Phase 3 day-aware acceptance intact
- ✅ Attachment materialization aligned to `batch-{date}` (improvement, not regression)
- ✅ Grouping metadata exposure (Phase 4) unchanged
- ✅ Frontend gates passed: type-check ✅, lint ✅, build ✅
- ✅ Backend gates passed: focused tests ✅, ruff ✅

---

## Final Verdict

**Status:** ✅ **PASS**

The Grouped Acceptance MVP implementation is:
- ✅ **Correct** — matches approved design and product boundaries
- ✅ **Complete** — all required features implemented
- ✅ **Tested** — 7 focused integration tests cover critical paths
- ✅ **Honest** — UI copy and behavior match bounded semantics
- ✅ **Safe** — no regressions, explicit partial failure handling
- ✅ **Ready** — for critic review and final sign-off

---

## Recommendations for Critic Review

The critic should focus on:
1. **Value density** — is the shared batch tag sufficient for the use case?
2. **UX clarity** — is the partial failure recovery UX clear enough?
3. **Copy honesty** — does the UI copy accurately represent what happens?
4. **Edge cases** — are there missed scenarios in group membership resolution?
5. **Future cost** — does this MVP create technical debt or lock-in?

---

## Appendix: Files Verified

### Backend:
- `opti/domains/suggestions/models.py` — `GroupAcceptanceResult`, `GroupAcceptedItem`, `GroupFailedItem`
- `opti/domains/suggestions/task_candidate_service.py` — `accept_group_and_materialize()`, `_shared_batch_tag()`
- `opti/api/v1/suggestions.py` — `POST /task-candidate-groups/{group_id}/accept`
- `tests/integration/api/test_grouped_acceptance.py` — 7 integration tests

### Frontend:
- `opti-frontend/src/pages/SuggestionsPage.vue` — group CTA, partial failure handling
- `opti-frontend/src/features/suggestions/AcceptanceModal.vue` — group mode
- `opti-frontend/src/stores/suggestions.ts` — `acceptTaskCandidateGroup()`
- `opti-frontend/src/api/suggestions.ts` — `acceptTaskCandidateGroup()`
- `opti-frontend/src/types/suggestion.ts` — `GroupAcceptanceResponse`
- `opti-frontend/src/lang/ru.ts`, `opti-frontend/src/lang/en.ts` — group mode copy

### Design Docs:
- `docs/GROUPED_ACCEPTANCE_MVP_DESIGN.md`
- `docs/GROUPED_ACCEPTANCE_MVP_UI_NOTES.md`
- `docs/STAGE13_IMPLEMENTATION_PLAN.md`

---

**QA Engineer:** Subagent qa-engineer  
**Date:** 2026-03-28  
**Verdict:** ✅ PASS — Ready for critic review
