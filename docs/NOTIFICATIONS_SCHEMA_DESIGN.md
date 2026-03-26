# Notifications Schema Design

**Date:** 2026-03-26  
**Stage:** Stage 8 — Notification Integration & Morning Brief Delivery  
**Author:** db-engineer role

---

## Goal

Design a minimal physical SQLite schema for the notifications domain that supports:

- persistence of morning brief notification content;
- delivery status tracking;
- timestamp auditability;
- linkage to orchestration runs;
- atomic persistence inside orchestration execution;
- future extension without overbuilding the MVP.

This design intentionally stays small. It does **not** implement retry history, multi-channel fanout, notification preferences by type, or delivery attempt logs.

---

## Current Context

From Stage 7 and Phase 9 docs:

- daily orchestration already runs automatically;
- morning brief delivery is the next highest-value product gap;
- notifications should be deliverable through the OpenClaw message plugin;
- the existing `settings` table already contains `notifications_enabled`, but that setting is not yet consumed;
- there is currently **no** `notifications` table.

Relevant existing persistence:

- `orchestration_runs(run_id, ...)` provides the audit container for each pipeline execution;
- `daily_reviews` already stores daily review artifacts and now includes `orchestration_run_id`;
- migration style is simple SQLite DDL with `CREATE TABLE IF NOT EXISTS` and explicit indexes.

---

## Design Decision Summary

### Chosen table

A single table:

- `notifications`

### Why one table is enough for MVP

For Stage 8, the system only needs to persist one logical record per generated notification and later mark whether delivery succeeded or failed. There is no requirement yet for:

- multiple delivery attempts;
- separate outbox/inbox tables;
- delivery receipts per channel;
- notification-template versioning;
- dismissal/read tracking;
- per-user subscription preferences.

So the smallest schema that still preserves auditability is one row per notification with:

- payload content,
- status,
- timestamps,
- optional failure message,
- orchestration linkage.

---

## Proposed DDL

```sql
CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    recipient TEXT NOT NULL,
    channel TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    orchestration_run_id TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    delivered_at TEXT,
    error_message TEXT,
    FOREIGN KEY (orchestration_run_id) REFERENCES orchestration_runs(run_id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_notifications_recipient_created
    ON notifications(recipient, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_notifications_status
    ON notifications(status);

CREATE INDEX IF NOT EXISTS idx_notifications_orchestration_run
    ON notifications(orchestration_run_id);
```

Migration file: `opti/db/migrations/0015_notifications_table.sql`

---

## Field-by-Field Rationale

### `id TEXT PRIMARY KEY`

**Why:**
- consistent with the repo's current style (`daily_reviews.id`, `tasks.id`, `run_id`-style textual identifiers);
- keeps ID generation in application code, which matches current project patterns;
- works well for deterministic IDs if later needed.

**MVP role:** uniquely identifies the notification record.

---

### `type TEXT NOT NULL`

**Why:**
- distinguishes notification intent/domain without requiring separate tables;
- Stage 8 needs `morning_brief` specifically;
- future types like `evening_review` and `midday_replan` can reuse the same table.

**Why not separate table per type:**
- too much structural overhead for a single-channel MVP;
- payload shape differences are small enough to keep inside JSON.

**Expected MVP values:**
- `morning_brief`

**Future-compatible values:**
- `evening_review`
- `midday_replan`
- `digest`

---

### `recipient TEXT NOT NULL`

**Why:**
- the notification must record who it was meant for, even in a single-user personal system;
- useful for filtering recent notifications and for future multi-user evolution;
- avoids coupling notification retrieval solely to runtime assumptions.

**Why keep it even though current project is personal-first:**
- it costs little;
- it preserves explicit auditability;
- it avoids hidden singleton assumptions in persistence.

**Expected MVP example:**
- `sergey`

---

### `channel TEXT NOT NULL`

**Why:**
- the product direction already assumes OpenClaw delivery as the MVP channel;
- storing channel on the record makes the notification self-describing and auditable;
- future multi-channel expansion can reuse the same row model.

**Expected MVP value:**
- `openclaw`

**Future values:**
- `email`
- `push`

**Why keep `channel` now if MVP is single-channel:**
- because channel is part of the delivery fact, not just configuration;
- it allows later migration to multiple channels without backfilling every historical row.

---

### `payload_json TEXT NOT NULL`

**Why:**
- morning brief content is naturally structured and likely to evolve;
- JSON avoids premature normalization of fields like summary, suggestions, links, energy context, or habit context;
- content assembly belongs in application/domain code, while SQLite stores the final payload atomically.

**What it should contain:**
- enough structured data to render or format the outgoing message;
- preferably the exact content source for the delivered notification.

**Recommended MVP payload shape:**

```json
{
  "type": "morning_brief",
  "date": "2026-03-26",
  "summary": "Your daily plan is ready.",
  "suggestions": [
    {"text": "Schedule a deep work block", "kind": "schedule_buffer"},
    {"text": "Reduce scope on one overloaded task", "kind": "reduce_scope"}
  ],
  "link": "/suggestions"
}
```

**Why not split into `title`, `body_text`, `link_url`, etc. now:**
- that would overfit the first template;
- Stage 8 explicitly aims for a minimal, practical schema;
- JSON is sufficient while template shape is still evolving.

---

### `status TEXT NOT NULL DEFAULT 'pending'`

**Why:**
- delivery state is required by the assignment;
- a single status field is enough for MVP lifecycle tracking;
- default `pending` supports atomic insert during `morning_brief_build` before the delivery step runs.

**Expected MVP values:**
- `pending`
- `delivered`
- `failed`

**Why this supports atomic orchestration persistence:**
- the build step can insert the notification row as part of the orchestration transaction;
- the later delivery step only updates that row;
- if orchestration stops between build and delivery, the DB still truthfully shows `pending`.

This aligns with the orchestration design principle of persisting DB work before external side effects.

---

### `orchestration_run_id TEXT`

**Why:**
- creates explicit audit linkage to the orchestration run that generated the notification;
- allows support/debug flows like “which notification came from this run?” or “did this run build a morning brief?”;
- fits the Stage 8 requirement to link notifications to orchestration runs.

**Why nullable:**
- future manual/test/admin-triggered notifications may not come from orchestration;
- nullable keeps the table reusable without forcing fake run IDs.

**Foreign key choice:**
- `REFERENCES orchestration_runs(run_id) ON DELETE SET NULL`

**Why `ON DELETE SET NULL` instead of `CASCADE`:**
- notification audit records should ideally survive even if orchestration runs are later pruned;
- deleting a run should not necessarily erase the fact that a notification existed;
- this is the safer audit-preserving default.

**Why not reference `orchestration_steps`:**
- the notification belongs to the run-level business event;
- tying it to `notification_delivery` or `morning_brief_build` step rows would create unnecessary coupling;
- step-level details are already available through `orchestration_steps` if needed.

---

### `created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP`

**Why:**
- records when the notification record was created;
- useful for history, ordering, and stale-pending diagnostics;
- consistent with existing migrations that store timestamps as text.

**Why DB default instead of always requiring app-supplied time:**
- safer for inserts;
- matches existing migration style;
- good enough for MVP auditability.

---

### `delivered_at TEXT`

**Why:**
- required to track delivery timing;
- distinct from `created_at`, since building and delivery happen in separate orchestration steps;
- allows latency and success verification later.

**Why nullable:**
- pending or failed notifications have not been delivered.

---

### `error_message TEXT`

**Why:**
- MVP needs visible failure context without adding a separate attempts/history table;
- enough to support Settings/admin inspection and debugging;
- aligns with the requirement to track delivery status and timestamps.

**Why only a single text field:**
- no retry history is required;
- only the latest failure context matters in MVP;
- avoids introducing `notification_attempts` prematurely.

**Future extension path:**
- later add `error_code`, `provider_message_id`, or a separate attempts table if delivery logic becomes more complex.

---

## Referential Integrity

### Relationship to `orchestration_runs`

The schema introduces one foreign key:

- `notifications.orchestration_run_id -> orchestration_runs.run_id`

This gives run-level audit traceability without forcing notifications to depend on any deeper internal step structure.

### Why there is no FK to `daily_reviews`

Although morning brief content may be assembled from `daily_reviews`, the notification is not a strict child of a daily review row:

- a future notification may use planner output, tasks, explanations, or other sources;
- tying the table to `daily_reviews.id` would over-specialize the schema;
- the orchestration run already acts as the better audit anchor.

If later a strong one-to-one business need appears, a nullable `daily_review_id` can be added safely.

---

## Index Strategy

### `idx_notifications_recipient_created`

```sql
CREATE INDEX IF NOT EXISTS idx_notifications_recipient_created
    ON notifications(recipient, created_at DESC);
```

**Why:**
- supports listing recent notifications for a recipient;
- useful for future API/history views;
- reasonable even in MVP because history retrieval is the most likely read path.

### `idx_notifications_status`

```sql
CREATE INDEX IF NOT EXISTS idx_notifications_status
    ON notifications(status);
```

**Why:**
- supports finding `pending` notifications for delivery or recovery;
- useful if a later resume/reconcile command checks failed/pending rows.

### `idx_notifications_orchestration_run`

```sql
CREATE INDEX IF NOT EXISTS idx_notifications_orchestration_run
    ON notifications(orchestration_run_id);
```

**Why:**
- supports audit queries by orchestration run;
- useful for run detail pages or debugging.

---

## Atomic Persistence Model

To satisfy the requirement for atomic persistence alongside orchestration steps, the intended flow should be:

### Step 1: `morning_brief_build`

Inside the orchestration step transaction:

1. assemble the payload;
2. insert a row into `notifications` with:
   - `status='pending'`
   - `orchestration_run_id=<current run>`
   - `created_at` set automatically or explicitly;
3. commit.

At that point, the system has a durable record that a notification was prepared.

### Step 2: `notification_delivery`

After the external OpenClaw message send attempt:

- on success:
  - set `status='delivered'`
  - set `delivered_at=<timestamp>`
  - clear or leave `error_message=NULL`
- on failure:
  - set `status='failed'`
  - set `error_message=<failure summary>`
  - leave `delivered_at=NULL`

### Why this is correct

This mirrors the orchestration schema guidance already documented in the project:

- persist internal state before external side effects;
- allow resume/recovery to observe what already happened;
- keep the DB as the truthful audit log.

---

## Why This Schema Is Minimal Enough

This design deliberately avoids adding:

- `notification_attempts`
- `notification_templates`
- `provider_message_id`
- `read_at`
- `dismissed_at`
- `delivery_started_at`
- `scheduled_for`
- `user_id` foreign keys
- per-channel payload columns
- per-type subtables

All of those may become valuable later, but today they would add complexity without increasing Stage 8 delivery value.

---

## Future Extension Plan

This schema leaves clean room for later evolution.

### Safe additions later

1. **Multi-channel delivery**
   - keep current `channel`
   - optionally add a separate `notification_deliveries` table if one notification must fan out to many channels

2. **Retry history**
   - add `notification_attempts` table keyed by `notification_id`
   - preserve current row as latest aggregate state

3. **Provider receipt tracking**
   - add `provider_message_id TEXT`
   - add `provider_response_json TEXT`

4. **Notification history UI**
   - current schema already supports it through `recipient`, `created_at`, and `status`

5. **Read/dismiss interactions**
   - add `read_at TEXT`, `dismissed_at TEXT` only if the product actually needs them

6. **Daily review linkage**
   - add nullable `daily_review_id TEXT` if later required for direct joins

### Migration path if true multi-channel fanout is needed

If the future model becomes “one logical notification delivered to several channels,” then:

- keep `notifications` as the logical parent record;
- move `channel`, `status`, `delivered_at`, and `error_message` into a child table like `notification_deliveries`.

That refactor is straightforward because the current table is already normalized around one row = one delivery record.

---

## Practical Notes for Developer Handoff

1. **Use the existing `notifications_enabled` setting before delivery**, not before record creation, if the product wants auditability of skipped notifications.  
   If instead the product wants no row when disabled, that should be an explicit product decision.

2. **Prefer storing the final assembled structured payload**, not just raw text.  
   That preserves reformatting and debugging value.

3. **Generate notification IDs in application code**, consistent with existing repository patterns.

4. **Keep status transitions simple:**
   - `pending -> delivered`
   - `pending -> failed`

5. **Do not overload the schema with retry semantics yet.**  
   Stage 8 explicitly says no retry/history complexity.

---

## Recommended Product Clarification

One small product choice remains open and should be decided during implementation:

### Should disabled notifications be persisted as rows?

Two valid options:

- **Option A: do not create a row when `notifications_enabled=false`**
  - simpler behavior
  - less audit visibility

- **Option B: create a row with `status='failed'` or a future `status='skipped'`**
  - stronger auditability
  - slightly broader state model

For strict MVP minimalism, the cleanest implementation is:

- if notifications are disabled, skip notification creation and delivery entirely.

That keeps the current schema sufficient without introducing a new `skipped` state.

---

## Final Recommendation

Adopt a **single `notifications` table** with:

- `id`
- `type`
- `recipient`
- `channel`
- `payload_json`
- `status`
- `orchestration_run_id`
- `created_at`
- `delivered_at`
- `error_message`

This is the right SQLite design for Stage 8 because it is:

- minimal;
- auditable;
- consistent with current repo conventions;
- safe for orchestration-linked persistence;
- easy to extend later without repainting the whole domain.

---

## Deliverables

- Migration: `opti/db/migrations/0015_notifications_table.sql`
- Design doc: `docs/NOTIFICATIONS_SCHEMA_DESIGN.md`

---

**End of design**
