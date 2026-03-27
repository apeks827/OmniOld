# Stage 10.1 Status Report

**Date:** 2026-03-27  
**Status:** historical preflight note with Stage 11 PASS 2 corrections

---

## Current Truth Override

This document previously described both `ios_calendar_sync` and `ios_reminders_sync` as active runtime wiring.
That is no longer the current product/runtime truth.

### Active now
- `ios_calendar_sync` remains part of the active path
- Apple Calendar remains the active Apple integration surface

### No longer active surface
- `ios_reminders_sync` as current orchestration/product exposure
- Apple Reminders setup as an operator-facing current feature
- reminders examples in active status/setup framing

---

## Why This Correction Exists

Stage 11 PASS 2 removes/quarantines stale Apple Reminders runtime/docs surface so the repo reflects the current direction:
- Opti backend = source of truth
- Telegram = operator capture/lightweight surface
- WebApp = rich operator UI
- Apple Calendar stays for now as visual layer
- Apple Reminders direction is being removed

---

## Use Instead

For active behavior, prefer:
- `docs/apple_sync_setup.md`
- `docs/apple_sync_troubleshooting.md`
- `docs/STAGE11_PASS1_STATUS.md`
- `docs/STAGE11_PASS3_STATUS.md`
- current implementation in `opti/api/v1/sync.py`

Treat the older broader Stage 10.1 framing as historical validation context, not active product documentation.
