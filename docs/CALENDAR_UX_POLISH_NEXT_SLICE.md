# Calendar UX Polish — Next Slice

## Problem Framing

Calendar delete + drag-reschedule is now implemented and working. Four candidate improvements remain:

1. **Resize duration with mouse** — drag event bottom edge to change end time
2. **Week view** — show 7-day grid instead of single-day timeline
3. **Nicer mobile behavior** — improve touch/small-screen UX
4. **Better overlap layout** — improve visual clarity when events overlap

Current state:
- Day timeline works well on desktop
- Drag-reschedule preserves duration, snaps to 15min
- Overlap layout uses simple column-based positioning
- Mobile uses list-first approach

## Recommended Priority Order

### 1. Resize duration with mouse (HIGHEST VALUE)
**Why first:**
- Natural extension of existing drag interaction
- Reuses existing timeline surface and drag infrastructure
- Small implementation scope (one new drag mode)
- High user value: duration editing is common, manual time input is slow
- No new components or views required

**Effort:** Low (1-2 files touched, reuse existing drag patterns)

### 2. Better overlap layout (MEDIUM VALUE)
**Why second:**
- Improves existing timeline readability
- Contained to layout calculation logic
- No new interaction patterns
- Visible quality improvement

**Effort:** Low-Medium (layout algorithm refinement in CalendarDayTimeline.vue)

### 3. Week view (LOWER VALUE for personal use)
**Why third:**
- Adds new view mode and navigation complexity
- Personal calendar typically focuses on today/tomorrow, not full week planning
- Requires new component or significant CalendarDayTimeline refactor
- Mobile layout becomes harder

**Effort:** Medium-High (new component or major refactor, responsive layout challenges)

### 4. Nicer mobile behavior (LOWEST PRIORITY for now)
**Why last:**
- Current list-first mobile approach already works
- Timeline drag is desktop/pointer-first by design
- Mobile calendar UX is complex (touch drag, small screen, keyboard)
- Better to stabilize desktop interactions first

**Effort:** Medium (touch event handling, responsive layout, mobile-specific patterns)

---

## Next Slice: Resize Duration with Mouse

### Scope

Add resize handles to timed event cards on CalendarDayTimeline:
- Bottom edge becomes draggable resize handle
- Dragging bottom edge changes `end_time`, preserves `start_time`
- Snap to 15-minute increments (same as drag-reschedule)
- Optimistic update + rollback on failure (same pattern as drag-reschedule)
- Minimum duration: 15 minutes
- No cross-day resize in v1

### UX Behavior

**Visual affordance:**
- Show subtle resize cursor on hover over bottom 8-12px of event card
- Optional: small resize grip indicator (3 horizontal dots or handle icon)

**Resize interaction:**
1. User hovers bottom edge → cursor changes to `ns-resize`
2. User mousedown on bottom edge → enter resize mode
3. User drags vertically → preview new end time with visual feedback
4. User releases → send PATCH request with new `end_time`
5. On success: keep new duration
6. On failure: revert to original duration, show error

**Constraints:**
- Minimum duration: 15 minutes (prevent collapse to zero)
- Snap to 15-minute grid
- Cannot resize past 23:59 of current day
- Cannot resize all-day events (they have no timeline representation)

**Feedback:**
- Show time preview label during resize (similar to drag preview)
- Disable other interactions while resizing
- Show error message if resize fails

### Technical Impact

**Files to modify:**

1. **`opti-frontend/src/features/calendar/CalendarDayTimeline.vue`**
   - Add resize detection in card template (detect bottom edge hover/mousedown)
   - Add resize state: `resizingSlotId`, `resizeOriginalEndMinutes`, `resizeCurrentEndMinutes`
   - Add `handleResizeStart()`, `handleResizeMove()`, `handleResizeEnd()`
   - Reuse existing `dragPreviewTop` / `dragPreviewLabel` for resize preview
   - Call `calendarStore.updateSlot()` with `operation: 'drag'` on resize end
   - Reuse existing optimistic update + rollback pattern

2. **`opti-frontend/src/stores/calendar.ts`**
   - No changes required (already supports `updateSlot()` with `operation: 'drag'`)

3. **`opti-frontend/src/lang/ru.ts` + `en.ts`**
   - Add resize-specific labels if needed (optional, can reuse existing drag labels)

**Backend:**
- No changes required (PATCH `/calendar/slots/{id}` already supports `end_time` update)

### Risks / Edge Cases

**Risk: Resize conflicts with drag-reschedule**
- Mitigation: detect mousedown position (top 80% = drag, bottom 20% = resize)
- Clear visual affordance (cursor change) prevents confusion

**Risk: Minimum duration enforcement**
- Mitigation: clamp `end_time` to `start_time + 15min` in resize logic

**Risk: Resize past day boundary**
- Mitigation: clamp `end_time` to 23:59 of current day

**Risk: Overlapping events after resize**
- Mitigation: no collision detection in v1 (same as current drag-reschedule)
- User can manually fix overlaps via editor

**Risk: Touch device confusion**
- Mitigation: resize is pointer-first in v1, touch users can use editor

### Explicit Non-Goals

- ❌ Resize all-day events
- ❌ Resize by dragging top edge (start time change)
- ❌ Cross-day resize
- ❌ Collision detection / auto-snap to adjacent events
- ❌ Resize in week view (week view doesn't exist yet)
- ❌ Touch-optimized resize handles
- ❌ Keyboard-based resize
- ❌ Undo/redo for resize

---

## Implementation Checklist

- [ ] Add resize cursor affordance on bottom edge hover
- [ ] Detect resize vs drag based on mousedown position
- [ ] Implement resize state management (resizingSlotId, resizeCurrentEndMinutes)
- [ ] Add resize preview label
- [ ] Clamp minimum duration to 15 minutes
- [ ] Clamp maximum end time to 23:59 of current day
- [ ] Send PATCH request on resize end
- [ ] Implement optimistic update + rollback
- [ ] Test resize with overlapping events
- [ ] Test resize near day boundary
- [ ] Test resize with minimum duration
- [ ] Verify error handling and rollback

---

## Why Not Week View Next?

Week view is tempting but adds significant complexity:
- 7x more data to render
- Responsive layout challenges (7 columns on mobile?)
- Navigation becomes more complex (week boundaries, month transitions)
- Overlap layout becomes denser and harder to read
- Personal calendar usage typically focuses on today/tomorrow, not full week

Resize duration is a better next step because:
- Builds on existing timeline surface
- Reuses existing drag infrastructure
- Small scope, high user value
- No new views or navigation complexity

Week view can come later after resize + overlap improvements stabilize the single-day experience.

---

## Summary

**Next slice: Resize duration with mouse**

- Smallest high-value improvement
- Natural extension of existing drag interaction
- Low implementation risk
- Reuses existing patterns and infrastructure
- No new components or views required

After resize is stable, revisit overlap layout improvements before considering week view or mobile-specific enhancements.
