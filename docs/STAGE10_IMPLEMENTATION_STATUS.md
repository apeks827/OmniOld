# Stage 10 Apple Sync Implementation Status

**Last Updated:** 2026-03-27  
**Status:** historical implementation summary with Stage 11 PASS 2 corrections

---

## Current Truth

The repo previously documented Stage 10 as an Apple Calendar + Apple Reminders bridge.
That is no longer the truthful active product/runtime framing.

### Active now
- Apple Calendar sync remains active
- Apple Calendar is still wired into orchestration via `ios_calendar_sync`
- Calendar config/status/stats/history surfaces remain active

### Removed from active surface
- Apple Reminders as a current runtime/product sync surface
- reminders-specific API endpoints
- reminders-specific orchestration exposure on the active path
- reminders-specific config/status/stats/operator guidance as if current

Dormant reminders-related code/tests may still exist historically, but they are not the current product story.

---

## Active Apple Calendar Surface

What remains current:
1. Calendar config via `POST /api/v1/sync/apple/calendar/config`
2. Manual calendar sync via `POST /api/v1/sync/apple/calendar/sync`
3. Calendar-only sync config/status/stats/history surfaces
4. Orchestration registration for `ios_calendar_sync`
5. Imported Apple calendar slots remain read-only in Opti
6. Opti-created calendar slots can still export/update through the current calendar path

---

## Stage 11 PASS 2 Correction

This cleanup pass is specifically about truthfulness:
- do not describe reminders as active
- do not tell operators to configure reminders
- do not present reminders in active API/status examples
- do not imply reminders remains part of current orchestration behavior

---

## What This Document Is Good For

Use this document only as a high-level historical note that an Apple sync bridge existed and that calendar remains the active subset.

For current operator/runtime behavior, prefer:
- `docs/apple_sync_setup.md`
- `docs/apple_sync_troubleshooting.md`
- `docs/STAGE11_PASS1_STATUS.md`
- implementation under `opti/api/v1/sync.py` and orchestration files

---

## Follow-Up Boundary

This document does **not** define the authoritative calendar projection semantics.
Those are now recorded in `docs/STAGE11_PASS3_STATUS.md`.
