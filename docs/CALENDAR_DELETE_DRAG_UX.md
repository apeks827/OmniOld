# Calendar Delete + Drag UX Design

## Goal

Define the concrete product-grade UX for:
1. Deleting calendar events
2. Drag-and-drop rescheduling

Based on architecture in `CALENDAR_DELETE_DRAG_DESIGN.md`.

---

## Delete Flow

### Where Delete Lives

**Primary location: CalendarEditor footer**

When a slot is selected (edit mode):
- Show a destructive delete button in the editor footer
- Position: after Cancel button, aligned left or right depending on layout
- Style: red text or red border, clearly destructive
- Label:
  - RU: `Удалить событие`
  - EN: `Delete event`

**Optional future enhancement:**
- Inline trash icon on list/timeline cards
- Not required for v1

### Confirmation

Use native `window.confirm()` for v1 simplicity.

**Confirmation copy:**
- RU: `Удалить событие "{title}"? Это действие нельзя отменить.`
- EN: `Delete event "{title}"? This action cannot be undone.`

### Success Behavior

After successful delete:
1. Remove slot from store (already implemented)
2. Clear `currentSlot` if deleted slot was selected
3. Remove `?slot=` query param from route if it matches deleted slot
4. Keep user on Calendar page
5. Optional: show lightweight success toast if app pattern exists

### Error Behavior

If delete fails:
- Keep editor open
- Do not clear selection
- Show error message near action area or in global error block
- Special case for 404:
  - Treat as effectively deleted
  - Remove from local list if still present
  - Clear selection
  - Show softer message: "Event no longer exists"

### Loading State

While delete is in progress:
- Disable all editor buttons (Submit, Cancel, Delete)
- Show loading indicator on Delete button
- Prevent form edits

---

## Drag-and-Drop Flow

### Timeline View

**New component: CalendarDayTimeline**

A single-day vertical timeline showing:
- Time axis: 00:00–23:59 (or configurable window like 06:00–22:00)
- Event cards positioned by start/end time
- Current selected event highlighted
- Optional: now-line indicator (not required for v1)

**Layout:**
- Desktop: timeline takes main column, editor stays in right column
- Mobile: timeline can be primary view, or list remains primary with timeline as optional tab

### What Gets Dragged

**Timed events only** in v1:
- Event cards on the day timeline
- Draggable by pointer (mouse/trackpad)
- Touch drag optional for v1 (can be desktop-first)

**Not draggable in v1:**
- All-day events
- Events outside currently selected day
- List rows

### Drag Behavior

**Visual feedback:**
- Card follows cursor vertically
- Semi-transparent or elevated style while dragging
- Drop target shows time preview
- Snap to 15-minute increments

**Time calculation:**
- Preserve event duration
- Update `start_time` and `end_time` based on drop position
- No cross-day movement in v1
- No resize handles in v1

**Optimistic update:**
- Update UI immediately on drop
- Send PATCH request to backend
- On success: keep new position
- On failure: revert to original position, show error

### All-Day Events

**Separate strip above timeline:**
- Show all-day events as badges or simple list
- Selectable but not draggable in v1
- Clicking opens in editor for manual editing

### Empty States

**No events for selected day:**
- Show empty state message in timeline
- RU: `Нет событий на этот день`
- EN: `No events for this day`
- Optional: CTA to create new event

**Loading:**
- Show skeleton or spinner in timeline area
- Disable drag interactions

**Error:**
- Show error message in timeline area
- Provide retry action if applicable

### Date Navigation

**Add date selector controls:**
- Previous/Next day buttons
- Date picker for jumping to specific date
- "Today" quick action
- Position: above timeline

**Labels:**
- RU: `Сегодня`, `Предыдущий день`, `Следующий день`
- EN: `Today`, `Previous day`, `Next day`

---

## Page Layout

### Desktop

```
┌─────────────────────────────────────────────────────┐
│ Calendar                                            │
│ [Date: Mar 25, 2026] [< Today >]                   │
├──────────────────────────────┬─────────────────────┤
│                              │                     │
│  CalendarDayTimeline         │  CalendarEditor     │
│  (main column)               │  (right column)     │
│                              │                     │
│  - Time axis                 │  - Form fields      │
│  - Draggable event cards     │  - Submit/Cancel    │
│  - All-day strip             │  - Delete button    │
│                              │                     │
│  Optional: CalendarList      │                     │
│  (compact, below timeline)   │                     │
│                              │                     │
└──────────────────────────────┴─────────────────────┘
```

### Mobile

**Option A: Timeline-first**
- Timeline takes full width
- Editor opens as modal/sheet when event selected
- List accessible via tab or secondary view

**Option B: List-first (safer for v1)**
- List remains primary mobile view
- Timeline accessible via tab or desktop-only
- Editor opens as modal/sheet
- Delete works in editor modal

Recommendation: **Option B for v1** (less risk, preserves current mobile UX)

---

## Translation Keys

### New keys needed in `ru.ts` and `en.ts`:

```typescript
calendar: {
  // ... existing keys ...
  
  // Delete
  deleteEvent: 'Удалить событие' | 'Delete event',
  confirmDelete: 'Удалить событие "{title}"? Это действие нельзя отменить.' | 'Delete event "{title}"? This action cannot be undone.',
  eventDeleted: 'Событие удалено' | 'Event deleted',
  eventNotFound: 'Событие больше не существует' | 'Event no longer exists',
  
  // Timeline
  timeline: 'Расписание' | 'Timeline',
  noEventsToday: 'Нет событий на этот день' | 'No events for this day',
  today: 'Сегодня' | 'Today',
  previousDay: 'Предыдущий день' | 'Previous day',
  nextDay: 'Следующий день' | 'Next day',
  
  // Drag
  dragToReschedule: 'Перетащите для изменения времени' | 'Drag to reschedule',
  rescheduleFailed: 'Не удалось изменить время события' | 'Failed to reschedule event',
  
  // All-day
  allDayEvents: 'События на весь день' | 'All-day events',
}
```

---

## Implementation Priority

### Phase 1: Delete (highest priority)
- Add delete button to CalendarEditor
- Wire to existing store.deleteSlot()
- Add confirmation
- Handle success/error/loading states
- Add translation keys
- Test on desktop and mobile

### Phase 2: Timeline View (medium priority)
- Create CalendarDayTimeline component
- Add date navigation
- Render events by time
- Add empty/loading/error states
- Wire selection to editor

### Phase 3: Drag-and-Drop (lower priority)
- Implement drag handlers on timeline cards
- Add optimistic update + rollback
- Add 15-minute snapping
- Test on desktop (touch optional for v1)

---

## Acceptance Criteria

### Delete
- [ ] Delete button visible in editor when slot is selected
- [ ] Confirmation prompt shows event title
- [ ] Successful delete removes event from list and clears selection
- [ ] Failed delete shows error and keeps editor open
- [ ] Loading state disables all editor actions
- [ ] Works on desktop and mobile
- [ ] RU/EN labels correct

### Timeline
- [ ] Timeline shows events for selected day
- [ ] Events positioned by start/end time
- [ ] All-day events shown separately
- [ ] Date navigation works (prev/next/today)
- [ ] Empty state shows when no events
- [ ] Clicking event opens in editor
- [ ] Selected event highlighted
- [ ] Works on desktop (mobile optional for v1)

### Drag-and-Drop
- [ ] Timed events draggable on timeline
- [ ] Drag updates start/end time, preserves duration
- [ ] Snaps to 15-minute increments
- [ ] Optimistic update + rollback on failure
- [ ] All-day events not draggable
- [ ] No cross-day movement
- [ ] Works on desktop with pointer
- [ ] Error handling shows message and reverts

---

## Notes

- Keep it minimal and implementable
- Preserve existing create/update flows
- Backend API requires no changes
- Use existing store methods where possible
- Follow app's existing patterns for confirmation, errors, loading states
- Desktop-first is acceptable for timeline/drag in v1
- Mobile can stay list-focused initially
