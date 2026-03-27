# Apple Calendar Sync Troubleshooting

**Audience:** Operator (Sergey)  
**Last Updated:** 2026-03-27

---

## Scope

This troubleshooting guide covers the **active Apple Calendar path only**.

Apple Reminders is not part of the active runtime/product surface anymore. If you encounter older reminders-related references in the repo, treat them as historical/stale unless a later pass explicitly revives them.

---

## Quick Checks

### Check sync status
```bash
curl http://localhost:8000/api/v1/sync/apple/status
```

### View recent sync history
```bash
curl http://localhost:8000/api/v1/sync/apple/history?limit=10
```

### Get sync statistics
```bash
curl http://localhost:8000/api/v1/sync/apple/stats
```

### Check orchestration integration
```bash
curl http://localhost:8000/api/v1/orchestration/runs?limit=1
```

Look for:
- `ios_calendar_sync`

Do not expect reminders-specific active orchestration steps on the current path.

---

## Database Inspection

```bash
sqlite3 opti.db "SELECT service_type, enabled, last_sync_at FROM sync_config;"
sqlite3 opti.db "SELECT COUNT(*) FROM calendar_slots WHERE external_id IS NOT NULL;"
sqlite3 opti.db "SELECT service_type, status, started_at, duration_seconds FROM sync_history ORDER BY started_at DESC LIMIT 5;"
```

---

## Known Active Boundary

What is current:
- Apple Calendar config and sync
- calendar-only sync status/stats/history
- calendar orchestration integration
- Opti as the source of truth for Opti-owned plan blocks
- imported Apple events remaining external/read-only
- Opti projection being rebuilt by target day via delete/recreate
- empty-day cleanup for previously exported Opti projection events
- cleanup limited to Opti-owned exported events within the sync window

What is not current:
- Apple Reminders setup/sync as an operator-facing feature
- reminders examples in active troubleshooting/runbook flows
- merge-preserved bidirectional ownership for Opti-owned projected events

---

## If Something Looks Wrong

If a doc or UI/status example still implies Apple Reminders is an active feature, treat that as stale documentation/product residue rather than intended behavior.

Stage 11 PASS 3 is now the authority for calendar projection behavior. If something appears to contradict the rules above, prefer `docs/STAGE11_PASS3_STATUS.md` rather than older broader sync language.
