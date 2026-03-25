# Calendar delete + drag-and-drop design

## Goal

Add two missing user capabilities to Opti calendar without breaking current working flows:

1. **Delete calendar events** from the UI
2. **Drag-and-drop calendar events to change their time**

Scope is intentionally practical:
- preserve existing create/update flow;
- reuse existing backend CRUD;
- avoid enterprise-grade calendar complexity;
- stay multilingual-first (RU/EN);
- do not redesign the whole product into a full Google Calendar clone.

---

## Current state analysis

### 1. `opti-frontend/src/pages/CalendarPage.vue`

Current page layout:
- page title + subtitle;
- deep-link notice when `?slot=` is opened;
- two-column layout:
  - left: `CalendarList`
  - right: `CalendarEditor`

Current behavior:
- loads slots once via `calendarStore.fetchSlots()` if store is empty;
- supports deep-link selection via `route.query.slot`;
- selecting a slot fetches full slot data into `currentSlot`;
- no date navigation, no timeline/grid, no delete flow.

Implication:
- current page is good for CRUD editing,
- but **not a natural surface for drag-and-drop time changes**, because drag-and-drop needs visible temporal positioning.

### 2. `opti-frontend/src/features/calendar/CalendarList.vue`

Current list:
- shows loading / error / empty states;
- renders all slots as simple clickable rows;
- each row shows title, optional description, start/end, location, all-day badge;
- emits only `select(slot.id)`.

Current limitations:
- no inline actions;
- no selected state styling;
- time formatted with hardcoded `en-US`, which is not multilingual-first;
- list is chronological, but not structured as a day/week calendar surface.

Implication:
- excellent for overview and selection,
- poor for time manipulation by drag-and-drop.

### 3. `opti-frontend/src/features/calendar/CalendarEditor.vue`

Current editor:
- handles both create and edit;
- form fields: title, description, start, end, location, all_day;
- uses `currentSlot` to switch between create/edit mode;
- submit calls `createSlot` or `updateSlot`;
- cancel resets `currentSlot` to null.

What already works well:
- edit flow is simple and clear;
- update API can already change times;
- drag-and-drop can reuse this same update path.

Current limitations:
- no delete button;
- no field-level validation message before submit;
- no success/error feedback near form;
- after create, it sets `currentSlot = created` and also resets form, which is slightly inconsistent but not in scope here.

### 4. `opti-frontend/src/stores/calendar.ts`

Already available:
- `fetchSlots`
- `fetchSlotById`
- `createSlot`
- `updateSlot`
- `deleteSlot`
- `clearError`
- `reset`

Important details:
- `deleteSlot(slotId)` already removes item from `slots` and decrements `total`;
- `updateSlot(slotId, patch)` already updates the list item and `currentSlot`;
- store uses one shared `loading` and one shared `error` for all operations.

Implication:
- backend contract for delete/update is already sufficient;
- no mandatory API change is needed for v1;
- but store ergonomics are weak for drag-and-drop because:
  - one global `loading` can lock the whole page for a small patch operation;
  - no explicit operation states like `deleting`, `dragUpdating`, `saving`;
  - no optimistic helper / rollback helper.

### 5. `opti/api/v1/calendar.py`

Backend API already supports:
- `GET /calendar/slots`
- `POST /calendar/slots`
- `GET /calendar/slots/{slot_id}`
- `PATCH /calendar/slots/{slot_id}`
- `DELETE /calendar/slots/{slot_id}`

Validation comes from service/domain:
- `start_time < end_time`
- title/description/location length constraints
- no overlap constraint
- patch semantics already supported

Implication:
- drag-and-drop should be implemented as a normal `PATCH` updating `start_time` and `end_time`;
- delete should use the existing `DELETE` endpoint;
- **do not invent new backend endpoints for v1**.

### Related frontend patterns already present

The app already has:
- a simple `confirm(...)` delete pattern in tasks;
- a drag-and-drop state pattern in `TaskBoard.vue` with optimistic update + rollback.

Implication:
- calendar should follow the same product style:
  - start simple;
  - optimistic UI where safe;
  - rollback on failure;
  - avoid introducing a separate complex DnD architecture.

---

## Product decision

## Should calendar remain list-only?

**No.**

For delete, list-only is fine.
For drag-and-drop time editing, list-only is not a good interaction surface.

A list can support:
- selection,
- quick inspection,
- delete action,
- maybe reorder in display order.

A list cannot naturally support:
- moving an event from 10:00 to 12:30 by direct manipulation,
- seeing where the event lands in time,
- understanding duration while dragging.

### Decision

**Keep the list, but add a minimal day timeline view for drag-and-drop.**

This is the smallest practical product move that actually matches user expectation.

Not recommended for v1:
- full month calendar;
- full week scheduler with dense overlap layout;
- resize handles;
- cross-resource scheduling;
- recurrence;
- external calendar sync semantics.

Recommended v1 shape:
- **Calendar page becomes a hybrid view**:
  - **day timeline** for direct time manipulation;
  - **list** as secondary chronological overview for the selected day or current dataset;
  - existing **editor** remains on the right.

---

## Proposed UX

## High-level layout

Recommended page structure:

- Header
  - title/subtitle
  - date selector controls
  - view toggle if needed (`Timeline` / `List`), but this can also be implicit
- Main content
  - left/main column:
    - **Day timeline** (new)
    - optional compact list below or as alternate mobile view
  - right column:
    - existing `CalendarEditor`

### Desktop

Preferred desktop behavior:
- timeline is the primary scheduling surface;
- editor stays visible in right column;
- selecting an event from timeline or list opens it in editor.

### Mobile

Preferred mobile behavior:
- keep list as primary mobile surface for now;
- timeline may still exist, but if implementation cost is high, it can be desktop/tablet-first initially;
- delete must work on all screen sizes;
- drag-and-drop can be limited to pointer devices in v1 if necessary, with manual editing still available on touch.

This is acceptable because the requirement is practical, not perfectionist.

---

## Delete flow design

## UX decision

Delete belongs in the **editor**, not only in the list.

Why:
- delete is a destructive action;
- editor already represents “I am working with this event”; 
- this avoids accidental deletes from a dense list/timeline;
- confirmation copy can use the selected slot title.

Optional secondary affordance:
- a subtle trash icon on list/timeline cards for future convenience,
- but **not required in v1**.

## Proposed delete flow

### Entry point
When `currentSlot` is set (edit mode), show a destructive button in `CalendarEditor` footer:
- desktop: red text/border button aligned after Cancel
- label:
  - RU: `Удалить событие`
  - EN: `Delete event`

### Confirmation
Use a confirmation step before delete.

#### v1 minimum
Native `window.confirm(...)` is acceptable.

#### Preferred copy
RU:
- `Удалить событие "{title}"? Это действие нельзя отменить.`

EN:
- `Delete event "{title}"? This action cannot be undone.`

### Success behavior
On successful delete:
- remove slot from store (already implemented);
- clear `currentSlot` if deleted slot was selected;
- remove `slot` query param from route if it matches deleted slot;
- keep user on Calendar page;
- show lightweight success feedback if app already has a pattern, otherwise it is optional.

### Error behavior
If delete fails:
- keep editor open;
- do not clear selection;
- show error near action area or global error block;
- if 404, treat as effectively deleted from user perspective:
  - remove from local list if still present;
  - clear selection;
  - show softer message such as “event no longer exists”.

## Delete contract

### UI component changes

#### `CalendarEditor.vue`
Add:
- delete button visible only in edit mode;
- local `isDeleting` state or store-derived operation state;
- `handleDelete()` method;
- confirmation prompt;
- disabled submit/cancel/delete while delete request is in flight.

#### `CalendarPage.vue`
Add:
- handler for route cleanup after delete;
- if deep-linked deleted slot is removed, clear `?slot=`.

### Store changes

Existing `deleteSlot(slotId)` is enough functionally, but recommended improvements:
- if deleting `currentSlot.id`, set `currentSlot = null`;
- expose operation-specific state:
  - `saving`
  - `deleting`
  - `dragUpdating`
  - or a generic `activeOperation` string

Minimal acceptable change:
- keep current method, but ensure it also clears `currentSlot` when needed.

### API changes

**None required.**

---

## Drag-and-drop design

## Core product choice

### Minimal practical drag-and-drop

Implement drag-and-drop on a **single-day vertical timeline**.

Why this is the right minimum:
- user can see time directly;
- drag target is intuitive;
- existing backend patch model fits it perfectly;
- avoids full week/month complexity;
- preserves current list/editor flows.

### What gets dragged

A **timed calendar event card** on the day timeline.

Not draggable in v1:
- all-day events;
- events outside currently selected day view;
- list rows.

This keeps the first version sane.

### What drag does

Dragging changes:
- `start_time`
- `end_time`

while preserving:
- duration
- title
- description
- location
- all_day flag

### Timeline behavior

Selected day timeline shows:
- hours, e.g. 00:00–23:59 or a reduced window such as 06:00–22:00;
- cards positioned by `start_time` and `end_time`;
- current selected event highlighted;
- optional now-line if easy, but not necessary.

### Drag semantics

For timed events:
- event block can be dragged vertically;
- drop target snaps to fixed increments;
- recommended snap interval: **15 minutes**;
- event duration remains unchanged;
- after drop, UI updates event time immediately.

### Cross-day movement

**Do not support cross-day dragging in v1.**

Reason:
- adds complexity around day boundaries, date navigation, and all-day conversion;
- not required for the first practical version;
- user can still change the date/time through the existing editor.

### Resize semantics

**Do not implement resize handles in v1.**

Reason:
- user asked for drag-and-drop to change time;
- moving the event is enough for first value;
- duration editing already works in form fields.

### All-day events

All-day events should:
- appear in a separate all-day strip or simple badge/list above the timeline;
- be selectable;
- not be draggable in v1;
- continue to be editable manually in editor.

Rationale:
- all-day semantics are different from timed-slot dragging;
- avoids awkward conversion between all-day and timed events.

---

## Proposed timeline UX

## Selected day model

Introduce page-level `selectedDate`.

Behavior:
- default = today;
- if deep-linked slot is loaded, selected date should switch to that slot’s start date;
- timeline shows events for `selectedDate` only;
- list can either:
  - also show selected-day events only, or
  - show broader chronological results.

Recommended v1:
- **timeline = selected day only**
- **list = selected day only**

This keeps mental model simple and aligned.

Optional future improvement:
- switch list to “all upcoming” while timeline stays day-based.

## Interaction flow

1. User selects a day
2. Timeline renders timed slots for that day
3. User drags an event card
4. On drop, frontend calculates new start/end
5. Frontend sends `PATCH /calendar/slots/{id}` with new `start_time` and `end_time`
6. On success:
   - update store item
   - keep event selected
   - timeline and list re-render in new order
7. On failure:
   - rollback card position
   - keep selection
   - show error message

## Visual states

Required states:
- idle
- selected
- dragging
- drag target hover/ghost position
- saving after drop
- failed rollback

Minimal acceptable visuals:
- dragged card reduced opacity;
- drop shadow while dragging;
- highlighted snap target line/block;
- disabled repeated drag while update is in progress.

---

## Data and update contract for drag-and-drop

## Frontend calculation rules

Given dragged slot:
- `originalStart`
- `originalEnd`
- `durationMs = originalEnd - originalStart`

On drop:
- compute `newStart` from timeline position, snapped to 15 min;
- compute `newEnd = newStart + durationMs`;
- reject if invalid for selected day rules;
- call `updateSlot(slot.id, { start_time: newStartISO, end_time: newEndISO })`

## Backend contract

Use existing endpoint:
- `PATCH /api/v1/calendar/slots/{slot_id}`

Payload example:

```json
{
  "start_time": "2026-03-25T12:30:00.000Z",
  "end_time": "2026-03-25T13:30:00.000Z"
}
```

No backend change required.

## Store behavior

Recommended drag update flow in store:

### Option A — minimal reuse
Reuse existing `updateSlot()`.

Pros:
- no new API/store method;
- lower implementation cost.

Cons:
- shared `loading` blocks whole page;
- less precise UI states.

### Option B — recommended small improvement
Add a dedicated helper such as:
- `moveSlot(slotId, startTime, endTime)`

Internally it still calls `calendarApi.updateSlot(...)`, but gives cleaner semantics for timeline drag.

Pros:
- explicit intent;
- easier operation-specific state;
- cleaner rollback integration.

### Recommendation

Add a small dedicated store helper:
- `moveSlot(slotId: string, startTime: string, endTime: string): Promise<CalendarSlot | null>`

This is not required by backend, but it is the cleanest frontend contract.

---

## Validation rules

## Existing backend validation to preserve

Already enforced:
- `start_time < end_time`
- title length
- description length
- location length

Must remain source of truth.

## Additional frontend validation for delete

Very small:
- delete only allowed when event has an `id` and is in edit mode;
- ignore repeated clicks while delete is in progress.

## Additional frontend validation for drag-and-drop

Required rules:

1. **Timed events only**
   - if `all_day === true`, drag disabled.

2. **Duration preserved**
   - drag moves the event, does not resize it.

3. **15-minute snap**
   - round drop position to 15-minute increments.

4. **No invalid time range**
   - if computed `newEnd <= newStart`, reject locally before API call.

5. **Keep within selected day in v1**
   - if a drop would move event outside selected day boundaries, reject and snap back.

6. **No overlap validation in v1**
   - backend does not enforce it;
   - do not add conflicting frontend-only business rules.

7. **All-day conversion not supported via drag**
   - changing between all-day and timed remains a form-based edit.

## Optional validation hints in editor

Although out of strict scope, implementation would benefit from showing inline validation before submit:
- start must be before end;
- title must not be empty.

This helps both manual edits and post-drag correction.

---

## Error handling

## Delete errors

### Expected cases
- network error
- backend 404 (already deleted elsewhere)
- backend validation/infrastructure error

### UX response
- keep current page and editor state unless deletion effectively succeeded elsewhere;
- show concise user-facing message;
- keep destructive action available for retry unless 404.

### Recommended user copy
RU:
- `Не удалось удалить событие.`
- `Событие уже отсутствует.`

EN:
- `Failed to delete event.`
- `Event no longer exists.`

## Drag-and-drop errors

### Expected cases
- network error after drop
- backend rejects new time range
- slot deleted/not found

### UX response
- immediate rollback to original position;
- preserve selection;
- show non-blocking error;
- do not silently keep wrong optimistic position.

### Important principle

**Optimistic movement is acceptable only with rollback.**

If rollback is not implemented, then use non-optimistic update:
- keep card in original position until PATCH succeeds.

But recommended v1 is optimistic + rollback because it feels much better and there is already a similar pattern in tasks.

---

## Multilingual-first requirements

Current calendar components are partly translatable, but not fully multilingual-first because formatting and new copy are incomplete.

## Required i18n additions

Add translation keys for both RU and EN.

Suggested keys:

```ts
calendar: {
  ...,
  deleteButton: string,
  deleteConfirmTitle: string,
  deleteConfirmMessage: string,
  deleteError: string,
  deleteGone: string,
  timelineTitle: string,
  timelineEmpty: string,
  allDaySectionTitle: string,
  dragHint: string,
  dragUpdateError: string,
  dragDisabledAllDay: string,
  previousDay: string,
  nextDay: string,
  todayButton: string,
  timelineView: string,
  listView: string
}
```

### Formatting requirement

Replace hardcoded `toLocaleString('en-US', ...)` in `CalendarList.vue` with locale-aware formatting based on selected language.

Recommended mapping:
- RU -> `ru-RU`
- EN -> `en-US`

This applies to:
- list timestamps;
- timeline hour labels;
- selected date heading.

---

## Recommended component changes

## 1. `CalendarPage.vue`

### Add responsibilities
- own `selectedDate` state;
- sync `selectedDate` from deep-linked slot when opened;
- fetch slots for selected day (recommended) rather than one broad undifferentiated fetch;
- handle route cleanup after delete;
- coordinate selection across timeline/list/editor.

### New events/handlers
- `selectSlot(slotId)` — existing
- `handleSlotDeleted(slotId)`
- `handleSlotMoved(slotId, newStart, newEnd)`
- `changeSelectedDate(direction | explicitDate)`

### Route recommendation
Optional but useful:
- support `?date=YYYY-MM-DD` alongside `?slot=`

Not mandatory for v1, but good if adding day timeline.

## 2. `CalendarList.vue`

### Keep role
- secondary overview and selection surface;
- not primary DnD surface.

### Changes
- selected item styling;
- locale-aware date formatting;
- optional day-scoped heading;
- optionally small delete icon later, but not required in v1.

### Emits
Keep:
- `select(slotId)`

Optional future:
- `delete(slotId)`

Not required now.

## 3. `CalendarEditor.vue`

### Add
- delete button in edit mode;
- `handleDelete()`;
- local confirmation;
- local operation state or store-derived state;
- display for action error near footer.

### Emits / dependencies
Two acceptable patterns:

#### Simpler pattern
Editor calls store directly for delete, same as create/update.

#### Cleaner pattern
Editor emits:
- `delete(slotId)`

and page coordinates route cleanup.

### Recommendation
Use the cleaner pattern if refactor cost is acceptable; otherwise let editor call store and let page watch `currentSlot` cleanup.

## 4. New component: `CalendarDayTimeline.vue`

This should be introduced as the dedicated drag-and-drop surface.

### Responsibilities
- render all-day section;
- render hourly grid for selected day;
- place event blocks by time;
- support slot selection;
- support drag start / drag over / drop;
- emit semantic events instead of directly owning API logic.

### Suggested props
- `date: string` or `Date`
- `slots: CalendarSlot[]`
- `selectedSlotId?: string | null`
- `loading?: boolean`
- `dragUpdatingSlotId?: string | null`

### Suggested emits
- `select(slotId: string)`
- `move(payload: { slotId: string; start_time: string; end_time: string })`

Optional:
- `change-date(...)` if navigation sits inside component.

### Important boundary
Timeline should not own business rules beyond UI calculations.
Store/page remains the source of mutation.

---

## Store contract changes

## Minimum required

### `deleteSlot(slotId)`
Enhance current behavior so that on success:
- removes slot from list;
- decrements total safely;
- clears `currentSlot` when deleted slot is selected.

### `updateSlot(slotId, patch)`
Keep existing behavior.

## Recommended additions

Add operation-specific refs:

```ts
const savingSlotId = ref<string | null>(null)
const deletingSlotId = ref<string | null>(null)
const movingSlotId = ref<string | null>(null)
```

Or a more generic map if desired, but simple explicit refs are enough.

Add helper:

```ts
async function moveSlot(slotId: string, startTime: string, endTime: string)
```

Behavior:
- store original slot snapshot;
- optimistically patch local `slots` and `currentSlot`;
- call `calendarApi.updateSlot`;
- on failure rollback original values;
- set `error` appropriately.

### Re-sorting requirement
Because repository returns slots ordered by `start_time ASC`, frontend must also maintain that expectation after local mutations.

After create/update/move, ensure `slots` is sorted by `start_time ASC`.

This matters especially for drag-and-drop, otherwise list/timeline order can drift.

---

## API contract changes

## Required changes

**None.**

## Optional future additions

Not needed now, but possible later if calendar surface grows:
- date-scoped list helpers in frontend client;
- bulk move endpoint;
- recurrence endpoints.

These are explicitly out of scope for this feature.

---

## Rollout recommendation

## Phase 1 — delete
Implement first:
- delete button in editor;
- confirmation;
- route cleanup;
- selected slot cleanup;
- translations.

Reason:
- very small, immediate value;
- validates UX direction without introducing timeline complexity.

## Phase 2 — minimal day timeline + drag move
Implement second:
- selected date controls;
- new `CalendarDayTimeline.vue`;
- timed-event drag within selected day;
- all-day non-draggable section;
- optimistic move + rollback;
- locale-aware formatting.

## Phase 3 — polish (only if needed)
Optional:
- better empty states;
- visible drag hint;
- timeline/list toggle for mobile;
- improved error surface;
- resize handles later.

---

## Explicit non-goals

To avoid scope creep, this design does **not** include:
- recurring events;
- attendee management;
- overlap prevention engine;
- week/month calendar views;
- drag between days/weeks;
- resizing event duration by handles;
- converting all-day <-> timed by drag;
- external calendar provider sync.

---

## Final recommendation

### Summary

1. **Delete**: add a destructive delete button inside `CalendarEditor`, with confirmation and proper route/selection cleanup.
2. **Drag-and-drop**: do **not** try to force this into the existing plain list. Add a **minimal single-day vertical timeline** as the drag surface.
3. **Preserve existing flows**:
   - list remains useful for overview/selection;
   - editor remains the source for create/update and fallback manual time editing;
   - backend API remains unchanged.
4. **Keep v1 narrow**:
   - timed events draggable;
   - all-day events selectable but not draggable;
   - move only, no resize;
   - same-day movement only.

### Why this is the right tradeoff

This gives Sergey exactly the two expected capabilities in the smallest product shape that actually makes sense:
- delete is straightforward and safe;
- drag-and-drop becomes understandable and reliable;
- existing CRUD foundation is reused instead of replaced;
- no fake “calendar DnD” is bolted onto a list where it would feel awkward.

This is the practical path, not the fancy one.
