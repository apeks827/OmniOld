# Full Editable AI Draft for Inbox Materialization

## Goal
Make `MaterializeModal` a real final-review surface for AI-enriched inbox items: Sergey should be able to edit every **meaningful task field** the AI extracted before creating the task, without turning this into a giant schema project.

## Recommendation
Treat materialization as: **base task draft from AI + explicit user overrides + small amount of deterministic normalization**.

Do **not** expose confidence or metadata on the write path.
Do **not** promote every draft field into first-class task data.

---

## 1) Fields in `MaterializeModal`

### Editable now
These are meaningful task fields and should be editable in the modal now:

| Field | Why editable | Notes |
|---|---|---|
| `title` | Core task meaning | Required final field |
| `description` | AI often fills useful context | Must allow clearing it |
| `priority` | Real planning signal | Existing field |
| `due_date` | Canonical deadline field | Must be preferred over `deadline_hint` |
| `estimated_duration_minutes` | Useful for planning/scheduling | Existing field |
| `tags` | Meaningful user-facing categorization | Missing from current contract; should be added |

### Visible but read-only
These are useful for review/debugging, but should not be edited in the materialization contract:

| Field | Why visible | Why read-only |
|---|---|---|
| `deadline_hint` | Explains how AI interpreted phrases like “today” / “tomorrow” | It is not canonical task data; it is a parsing aid / fallback signal |
| `confidence.score` | Helps Sergey judge whether to trust the draft | Review-only, not task data |
| `confidence.reason` | Useful explanation when present | Review-only |
| `metadata.model` | Debug/traceability | Internal provenance |
| `metadata.source` | Debug/traceability | Internal provenance |
| `metadata.timestamp` | Debug/traceability | Internal provenance |

### Derived / internal only
These should **not** become editable task fields:

| Field | Why it should stay internal |
|---|---|
| `confidence.can_auto_materialize` | Routing/control flag, not user task data |
| `confidence.dimensions` | Internal scoring detail |
| `deadline_hint` as persisted task field | Should influence due-date derivation only, not live as parallel task state |
| arbitrary `metadata.*` | Provenance/audit data, not part of the created task |

---

## 2) Minimal product-grade contract

## Keep `MaterializeRequest` flat for backward compatibility
Do **not** introduce a new giant nested write schema just for this flow.

Recommended request shape:

```python
class MaterializeRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    estimated_duration_minutes: Optional[int] = None
    tags: Optional[List[str]] = None
```

### Why this is the right minimum
- Backward-compatible with current callers sending `{}` or the current flat overrides.
- Adds the only clearly missing meaningful task field: `tags`.
- Avoids exposing confidence/metadata/deadline_hint as write-time task fields.
- Keeps frontend store/API changes small.

---

## 3) Required materialization-flow changes

## 3.1 Build from draft first, then apply explicit overrides
Current flow is too lossy. The materialization path should:

1. Parse `task_draft_json`
2. Build a **base task payload** from `draft.task`
3. Apply user overrides from `MaterializeRequest`
4. Normalize final payload
5. Create task
6. Mark inbox item materialized

Conceptually:

```python
final_task = {
  "title": draft.task.title or inbox_item.text,
  "description": draft.task.description,
  "priority": draft.task.priority,
  "due_date": draft.task.due_date,
  "estimated_duration_minutes": draft.task.estimated_duration_minutes,
  "tags": draft.task.tags or [],
}

# only if due_date is still missing
if not final_task["due_date"] and draft.task.deadline_hint:
    final_task["due_date"] = derive_due_date_from_hint(draft.task.deadline_hint)

# explicit request fields override draft-derived values
apply_overrides(final_task, request, using field-set semantics)
```

## 3.2 Fix current due-date gap
Current `materialize_item()` uses:
- request `due_date`, or
- derived value from `deadline_hint`

But it does **not** reliably use `draft.task.due_date` as fallback.

That should be corrected. Canonical order must be:

1. explicit user `due_date`
2. AI `draft.task.due_date`
3. derived value from `draft.task.deadline_hint`
4. `None`

## 3.3 Support true clearing, not only overriding
For a real editable draft, user must be able to **remove** AI-filled values.

Important examples:
- clear `description`
- clear `due_date`
- clear `estimated_duration_minutes`
- clear all `tags`

So service logic must distinguish:
- **field omitted** → keep draft value
- **field provided as null / empty / []** → clear/replace draft value

Implementation note: use Pydantic field-set semantics (`model_fields_set` / `exclude_unset`) instead of `value or fallback` logic.

This matters because current patterns like:

```python
final_description = description or task_draft.get('description')
```

make clearing impossible.

## 3.4 Keep `deadline_hint` one-way only
`deadline_hint` should be used only as a fallback derivation input when `due_date` is absent.

It should **not**:
- be written into the task as a separate field;
- override an explicit due date;
- stay user-editable after materialization.

## 3.5 Tags need actual task-domain support
If `tags` are editable in the modal, they must survive materialization.

So materialization requires task-domain support for tags as well:
- task create/update/read contract must include `tags`;
- task persistence must store them.

### Smallest practical persistence option
For this project, prefer the smallest useful option:
- add `tags_json TEXT NULL` (or equivalent JSON/text field) to `tasks`;
- serialize list of strings;
- normalize on write: trim, drop empties, dedupe, preserve order.

This is preferable here to introducing a normalized `task_tags` relational model right now.

---

## 4) UI behavior recommendation

`MaterializeModal` should present:

### Editable section
- Title
- Description
- Priority
- Due date
- Estimated duration
- Tags

### Review-only AI context section
- Original captured text
- Deadline hint (only if due date is absent or was derived from hint)
- Confidence score / reason
- Model / source / timestamp in a compact secondary block

### Practical rule
Show **one authoritative editable form** seeded from the AI draft.
Do not make Sergey compare two large duplicated blocks of nearly identical data.

---

## 5) Backward compatibility

Keep compatibility by:
- preserving existing flat `POST /api/v1/inbox/{item_id}/materialize` request shape;
- making all new fields optional;
- allowing empty `{}` payloads for quick/manual materialization;
- continuing to materialize legacy drafts that may not contain nested `task/confidence/metadata`.

Legacy behavior should continue to work, but improved flow should stop silently dropping draft fields.

---

## 6) Recommended implementation order

### Phase 1 — fix materialization correctness
1. Update `MaterializeRequest` to support `tags`.
2. Refactor `InboxService.materialize_item()` to:
   - build from `draft.task` first;
   - use `draft.task.due_date` before `deadline_hint`;
   - apply explicit override semantics;
   - allow clearing nullable fields.
3. Add tests for full merge behavior.

### Phase 2 — task-domain support for tags
4. Add minimal task persistence/support for `tags`.
5. Extend task schemas/API/response objects to include `tags`.
6. Ensure inbox materialization passes tags through to created task.

### Phase 3 — modal upgrade
7. Add editable tags UI to `MaterializeModal`.
8. Add compact read-only display for:
   - `deadline_hint`
   - `confidence.score`
   - `confidence.reason`
   - `metadata.model/source/timestamp`
9. Remove duplicated/partial AI preview if it makes the modal visually noisy.

---

## 7) Acceptance criteria

### Contract / backend
- `POST /api/v1/inbox/{id}/materialize` accepts `tags` in addition to current fields.
- Empty `{}` still works.
- If request omits a field, draft value is used.
- If request explicitly clears a nullable field, the created task reflects that cleared value.
- Materialization uses `draft.task.due_date` before falling back to `deadline_hint`.
- `deadline_hint`, confidence, and metadata are not written into canonical task fields.

### Data correctness
- AI draft with `tags` produces task tags after materialization.
- AI draft with `due_date` materializes to that due date even if modal sends no override.
- AI draft with only `deadline_hint` derives due date deterministically.
- User-edited title/description/priority/due_date/duration/tags all persist to the created task.

### UI
- Modal lets Sergey edit all canonical task fields extracted by AI: title, description, priority, due date, duration, tags.
- Modal shows deadline hint, confidence, and provenance without making them look editable.
- Sergey can remove an AI-filled description, due date, duration, or tags before creating the task.

---

## Final recommendation
The smallest good product-grade version is:
- **editable:** `title`, `description`, `priority`, `due_date`, `estimated_duration_minutes`, `tags`
- **visible read-only:** `deadline_hint`, `confidence`, `metadata`
- **internal/derived only:** `can_auto_materialize`, confidence dimensions, provenance internals

The key architectural rule is: **materialization should create a canonical task from the AI draft, not re-interpret the draft and accidentally drop fields.**

That gives Sergey a trustworthy final-review step without introducing enterprise-grade schema sprawl.

*** End Patch
PATCH
