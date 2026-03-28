# Grouped Acceptance MVP UI Notes

**Date:** 2026-03-28  
**Role:** ui-designer  
**Status:** Ready for developer implementation

## Recommendation

Reuse `AcceptanceModal.vue` in a new **group mode** instead of creating a second modal.

Reason:
- keeps one mental model for "how suggestions become tasks";
- preserves current single-candidate flow;
- avoids duplicate option logic and translation drift;
- group mode only needs stronger framing and result handling, not a different interaction model.

---

## 1. Group accept entry point

Add a group-level secondary action in each grouped section header, aligned to the right of the group badge / count area:

- **EN:** `Accept all {n}`
- **RU:** `Принять все {n}`

Behavior:
- shown only when group has **2+ pending** candidates;
- opens `AcceptanceModal` in `group` mode;
- button label always reflects **remaining pending count**, not original group size;
- after partial success, if 1 candidate remains, hide the group CTA and leave only the normal per-card Accept action.

Do **not** put a bulk CTA on each card. The bulk affordance belongs to the grouped section header.

---

## 2. Modal behavior

Use `AcceptanceModal` with:
- existing **single mode**;
- new **group mode**.

### Group mode header
- **EN title:** `Accept grouped suggestions`
- **RU title:** `Принять группу рекомендаций`

### Group mode intro
- **EN:** `This will create {n} separate tasks.`
- **RU:** `Будет создано {n} отдельных задач.`

### Shared batch explanation
- **EN:** `All created tasks will receive a shared batch tag: {tag}.`
- **RU:** `Все созданные задачи получат общий batch-тег: {tag}.`

### Important honesty note
- **EN:** `This does not create a parent task or subtasks.`
- **RU:** `Это не создаёт родительскую задачу или подзадачи.`

### Candidate preview inside modal
Show a compact non-editable list:
- candidate title;
- optional small secondary line with reason summary;
- no per-item checkbox selection in MVP.

The modal stays a **confirm-the-materialization-mode** surface, not a mini planner.

### Materialization options in group mode
Reuse the same option set as single mode:
- `create_today`
- `create_tomorrow`
- `attach_to_task`

But copy must be pluralized / group-aware:

#### EN
- `Create all for today`
- `Create all (not for today)`
- `Create all and group with: {title}`

#### RU
- `Создать все на сегодня`
- `Создать все (не на сегодня)`
- `Создать все и сгруппировать с: {title}`

Helper text for attach option:

#### EN
`Creates separate tasks with shared batch context. Not subtasks.`

#### RU
`Создаёт отдельные задачи с общим batch-контекстом. Это не подзадачи.`

### Confirm button
- **EN default:** `Create {n} tasks`
- **RU default:** `Создать {n} задач`

If attach mode selected:
- **EN:** `Create {n} tasks`
- **RU:** `Создать {n} задач`

Keep the confirm label simple. Do not switch to "Accept batch" / "Materialize group".

---

## 3. Partial failure UX

On `207 Multi-Status`:

### Immediate visible result on page
- successful cards disappear from the grouped section;
- failed cards remain in place;
- group header count shrinks to remaining failed/pending items;
- inline error state appears on each failed card.

### Inline failure block on card
Use a compact warning/error container below the reason summary.

#### EN
- title: `Could not create this task`
- body: backend reason text

#### RU
- title: `Не удалось создать эту задачу`
- body: backend reason text

If backend reason is too technical, prefer a normalized fallback string:
- **EN:** `Please try again.`
- **RU:** `Попробуйте ещё раз.`

### Summary toast after partial success
- **EN:** `{accepted} tasks created, {failed} failed`
- **RU:** `Создано задач: {accepted}, ошибок: {failed}`

Toast is summary only. Recovery stays inline on the remaining cards.

### Recovery affordances
Failed cards should still show:
- normal per-card **Accept**;
- normal per-card **Dismiss**.

If group still has 2+ failed/pending items, keep the group CTA so user can retry the remainder together.

Do not add a separate "Retry failed" button in MVP.

---

## 4. Loading / disabled behavior

When group submit starts:
- disable modal close action;
- disable modal confirm button;
- disable all group-level `Accept all {n}` buttons on the page;
- disable per-card Accept buttons for cards belonging to the submitting group;
- keep the rest of the page visually stable (no full-page loading overlay).

Preferred feedback:
- group header button changes to a spinner + `Creating...` / `Создание...`;
- modal confirm button shows processing state;
- no duplicate in-flight requests for same group.

Do not disable unrelated dismiss actions globally unless implementation simplicity requires a short-lived whole-page lock.

---

## 5. Developer UX traps to avoid

1. **Do not imply one big task is created.**
   Never label this as a single batch task.

2. **Do not imply parent/subtask structure.**
   This is the main honesty constraint.

3. **Do not add per-item selection inside group modal for MVP.**
   That turns a clear bulk confirm into a mini bulk editor.

4. **Do not keep original group count after partial success.**
   Always show remaining actionable count.

5. **Do not hide failure details in toast only.**
   The user needs inline recovery context on the failed cards.

6. **Do not use planner-like copy** such as:
   - `Optimize this batch`
   - `Apply plan`
   - `Create grouped workflow`

7. **Do not silently auto-close ambiguity.**
   After partial success, closing the modal is fine, but the page must make the remaining failed items obvious immediately.

8. **Do not reuse single-candidate success toast for group mode.**
   Group mode needs count-based summary text.

---

## 6. Practical implementation shape

### Suggestions page
Grouped section header should become:
- left: group badge + count + reason;
- right: `Accept all {n}` button when `n >= 2`.

### TaskCandidateCard
Add optional props for:
- `groupFailureReason?: string | null`
- `acceptDisabled?: boolean`

So failed cards can render inline error state without changing accepted/dismissed card behavior.

### AcceptanceModal
Add props roughly like:
- `mode: 'single' | 'group'`
- `groupCandidates?: TaskCandidate[]`
- `groupMeta?: { groupId: string; count: number; batchTagPreview?: string | null }`

### Store
Add state for:
- `groupAcceptFailures: Record<string, string>`
- `submittingGroupId: string | null`

This is enough for clear rendering and double-submit protection.

---

## 7. Final recommendation

This is **ready for developer implementation**.

The correct MVP shape is:
- group CTA at grouped section header;
- reused `AcceptanceModal` in group mode;
- explicit copy that says **N separate tasks** + **shared batch tag**;
- inline failed-card recovery after partial success;
- reduced remaining-count retry behavior;
- no fake bulk magic, no planner semantics, no parent/subtask implication.

That keeps the surface honest, bounded, and consistent with the already shipped single-candidate acceptance flow.
