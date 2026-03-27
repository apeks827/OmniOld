# Stage 11 PASS 3 Status

**Last Updated:** 2026-03-27  
**Status:** ✅ PASS 3 complete  
**Stage 11 overall:** ✅ complete through PASS 4
**Note:** Calendar View MVP follow-up is recorded in PASS 4.

---

## What PASS 3 finalized

PASS 3 makes the Apple Calendar projection semantics explicit and authoritative.

Current truthful state:
- **Opti is the source of truth** for Opti-owned plan blocks.
- **Apple Calendar is outbound display/projection only** for those Opti-owned plan blocks.
- **Imported Apple Calendar events remain external and read-only** in Opti.
- Projected Opti events are treated as **disposable projection state**, not as merge-preserved shared records.
- For each target day in scope, projection uses **delete/recreate**, not incremental merge preservation.
- If an Opti-owned projected day becomes empty, sync performs **empty-day cleanup** by removing previously exported Opti projection events for that day.
- Projection cleanup is limited to **Opti-owned exported events within the sync window**.

---

## What PASS 3 does not claim

PASS 3 does **not** claim that:
- Apple Calendar is a bidirectional sync peer for Opti-owned plan blocks;
- imported Apple events become editable/local truth inside Opti;
- every API surface now exposes the exact same source labels/strings.

Different API or internal surfaces may still use different labels such as `apple_calendar`, `apple_calendar_projection`, `from_external`, or `to_external`. The product truth is the behavior boundary above, not identical wording across every surface.

---

## Practical semantics

### 1. Imported Apple events
Imported Apple Calendar events remain external events represented in Opti as **read-only** calendar slots.

### 2. Opti-owned projected events
Opti-owned plan blocks can be projected to Apple Calendar, but Apple Calendar remains a projection target rather than the source system.

### 3. Rewrite model
For projected Opti-owned days, sync removes prior Opti-owned exported events for the target day and recreates the current day state from Opti.

### 4. Empty-day cleanup
If a day previously had exported Opti projection events but now has no remaining Opti-owned slots for that day, those prior exported projection events are removed.

### 5. Cleanup scope
Projection cleanup is limited to Opti-owned exported events in the configured sync window. It is not a blanket deletion of unrelated Apple Calendar data.

---

## PASS 4 follow-up

Calendar View MVP is now recorded as completed in:

- `docs/STAGE11_PASS4_STATUS.md`

PASS 3 remains the authoritative note for Apple Calendar projection semantics. PASS 4 is the completion note for the Calendar View MVP slice.

---

## Related docs

- `docs/STAGE11_PASS1_STATUS.md`
- `docs/STAGE11_PASS2_STATUS.md`
- `docs/apple_sync_setup.md`
- `docs/apple_sync_troubleshooting.md`
- `docs/STAGE10_IMPLEMENTATION_STATUS.md`
- `docs/STAGE10.1_STATUS.md`

---

## Decision-useful summary

If you need a sign-off line for Stage 11, use:

> Stage 11 is complete through PASS 4: the bounded operator foundation is in place, the `/operator` Web Operator Inbox MVP now exists over `/api/v1/operator/*`, operator inbox list/count is truly operator-scoped rather than generic inbox leakage, Apple-surface cleanup is done, Apple Calendar semantics are now explicit, and the Calendar View MVP is complete with single-day inspection-first surface, overlap semantics, and source/read-only truthfulness. Implemented operator actions remain limited to task completion, inbox discard, and accepted/dismissed status changes on task/adaptation suggestions only — not a generic action framework or admin panel. Apple Calendar remains outbound projection only for Opti-owned plan blocks; imported Apple events remain external/read-only; and Opti projection is rebuilt by day via delete/recreate with empty-day cleanup limited to Opti-owned exported events inside the sync window. Calendar View MVP provides overlap-aware rendering, truthful source/read-only metadata, and inspection-first editing with Opti slots editable via explicit action.
