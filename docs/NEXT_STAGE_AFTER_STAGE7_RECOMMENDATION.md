# Next Stage After Stage 7: Recommendation

**Date:** 2026-03-26  
**Context:** Phase 9 Daily Orchestration, post-Stage 7 (Adaptive Suggestions Consolidation)  
**Author:** architect role  
**Status:** Recommendation for main product line continuation

---

## Executive Summary

**Recommendation:** The next main product stage should be **Stage 8: Notification Integration & Morning Brief Delivery**.

**Rationale:**  
Stage 7 completed orchestration-to-frontend visibility for adaptive suggestions. The daily pipeline now runs automatically at 06:00, generates suggestions, and persists them—but the user must manually navigate to the UI to see results. The highest-value next step is to **close the delivery gap** by surfacing orchestration outputs proactively through a notification channel.

This is a bounded, practical stage that delivers immediate user value without expanding into full multi-channel notification infrastructure or complex scheduling logic.

---

## Current Reality: What Exists After Stage 7

### 1. Orchestration Foundation (Stages 1-5)

**Implemented:**
- `orchestration_runs`, `orchestration_steps`, `orchestration_step_attempts`, `orchestration_scope_locks` tables
- `OrchestrationService` with dependency resolution, atomic locking, resume capability
- Daily pipeline definition with 5 steps:
  1. `inbox_batch` — processes inbox items
  2. `task_scoring` — scores pending tasks by importance/urgency
  3. `daily_explanation` — generates execution analysis
  4. `adaptive_suggestions` — generates adaptation and task candidates
  5. `daily_review_materialization` — persists daily review record
- User-level systemd timer running daily at **06:00 local time**
- Shell wrapper script with logging to `logs/daily-orchestration-YYYYMMDD.log`

**Status:** Fully operational. Daily pipeline runs automatically and completes successfully.

### 2. Frontend Visibility (Stage 6)

**Implemented:**
- `GET /api/v1/orchestration/status` — latest run summary
- `GET /api/v1/orchestration/runs` — paginated run list
- `GET /api/v1/orchestration/runs/{run_id}` — detailed run with steps
- `OrchestrationSection.vue` component in Settings page
- `useOrchestrationStore` Pinia store
- Step-level status display with error details

**Status:** Operational. User can inspect orchestration history and step outcomes via Settings page.

### 3. Adaptive Suggestions Consolidation (Stage 7)

**Implemented:**
- `orchestration_run_id` and `last_suggestions_generated_at` fields in `daily_reviews`
- Orchestration-to-frontend bridge via API responses
- State-aware suggestions UI: `missing`, `stale`, `empty`, `processed`, `pending`
- Dashboard widget with freshness indicators
- Truthful orchestration attribution (manual vs orchestration-generated)
- Atomic persistence and same-date generation coordination

**Status:** Complete. Suggestions feel orchestration-integrated, but user must navigate to `/suggestions` page to see them.

### 4. What Does NOT Exist Yet

❌ **No notification delivery mechanism**  
- Orchestration runs at 06:00, but user is not notified
- No morning brief, no evening review, no midday replan notifications
- No push, email, or chat delivery channels

❌ **No notification domain**  
- No `notifications` table or delivery queue
- No `opti/domains/notifications/` module
- No notification templates or content assembly logic

❌ **No outbox/digest step**  
- Orchestration pipeline ends at `daily_review_materialization`
- No step to prepare notification payloads
- No step to trigger external delivery

❌ **No user notification preferences**  
- Settings table has `notifications_enabled` key, but it's not consumed
- No per-channel preferences (push/email/chat)
- No time-of-day preferences for delivery

❌ **No delivery integration**  
- No OpenClaw message plugin integration
- No email sender
- No push notification service

---

## The Gap: Orchestration Runs, But User Doesn't Know

### Current User Experience

**06:00:** Daily orchestration runs automatically  
**06:02:** Orchestration completes successfully  
- Inbox processed
- Tasks scored
- Daily explanation generated
- Adaptive suggestions created
- Daily review materialized

**User wakes up at 08:00:**  
- No notification received
- Must manually open Opti UI
- Must navigate to `/suggestions` page
- Sees suggestions generated 2 hours ago

**Result:** Orchestration value is hidden. User doesn't benefit from proactive guidance.

### Desired User Experience (Stage 8 Target)

**06:00:** Daily orchestration runs automatically  
**06:02:** Orchestration completes successfully  
**06:03:** Morning brief notification delivered to user  
- "Your daily plan is ready"
- Summary of today's focus
- Top 3 adaptive suggestions
- Link to full suggestions page

**User wakes up at 08:00:**  
- Sees notification on phone/desktop
- Reads brief summary
- Opens Opti if interested in details
- Feels proactively supported

**Result:** Orchestration value is surfaced. User benefits from timely guidance.

---

## Recommended Stage 8: Notification Integration & Morning Brief Delivery

### Stage Name

**Stage 8: Notification Integration & Morning Brief Delivery**

### Purpose

Close the delivery gap between orchestration completion and user awareness by implementing a minimal notification channel that surfaces morning brief content after daily pipeline execution.

### Scope: What's In

**1. Notification Domain Foundation**
- `notifications` table with delivery tracking
- `opti/domains/notifications/` module
- `NotificationRepository` and `NotificationService`
- Notification model: `id`, `type`, `recipient`, `channel`, `payload_json`, `status`, `created_at`, `delivered_at`

**2. Morning Brief Content Assembly**
- New orchestration step: `morning_brief_build`
- Depends on: `daily_review_materialization`, `adaptive_suggestions`
- Assembles brief from orchestration context:
  - Daily review summary
  - Top 3 adaptive suggestions
  - High-priority tasks from task scoring
  - Link to suggestions page
- Persists notification record with `status=pending`

**3. Notification Delivery (Single Channel MVP)**
- New orchestration step: `notification_delivery`
- Depends on: `morning_brief_build`
- Delivers via **OpenClaw message plugin** (Telegram/chat)
- Updates notification record with `status=delivered` or `status=failed`
- Logs delivery outcome

**4. Pipeline Integration**
- Update `DAILY_PIPELINE_STEPS` in `pipeline_definitions.py`:
  - Add `morning_brief_build` after `daily_review_materialization`
  - Add `notification_delivery` after `morning_brief_build`
- Register new steps in `registry.py`

**5. Settings Integration**
- Consume existing `notifications_enabled` setting
- Skip notification delivery if disabled
- Add `notification_channel` setting (default: `openclaw`)

**6. API Visibility (Optional, Low Priority)**
- `GET /api/v1/notifications?limit=20` — recent notifications
- `GET /api/v1/notifications/{id}` — notification detail
- Frontend display in Settings page (optional)

### Scope: What's Out

❌ **Multi-channel delivery** (email, push, SMS) — deferred to Stage 9+  
❌ **Evening review notifications** — deferred to Stage 9+  
❌ **Midday replan notifications** — deferred to Stage 9+  
❌ **User-configurable delivery times** — deferred to Stage 9+  
❌ **Rich notification templates** — MVP uses simple text format  
❌ **Notification history UI** — deferred to Stage 9+  
❌ **Retry logic for failed deliveries** — MVP logs failure, no retry  
❌ **Notification preferences per-type** — MVP uses single `notifications_enabled` flag

### Why This Scope Is Right

**Bounded:** Two new orchestration steps, one new domain, one delivery channel.  
**High-value:** Closes the most visible gap (user doesn't know orchestration ran).  
**Practical:** Leverages existing OpenClaw message plugin, no new infrastructure.  
**Testable:** Can verify end-to-end: orchestration → notification → delivery.  
**Reversible:** Can disable via `notifications_enabled` setting without breaking orchestration.

---

## Implementation Plan

### Role Sequence

1. **architect** (this document) — Define stage scope, contracts, risks
2. **db-engineer** — Design `notifications` table schema and migration
3. **developer** — Implement notification domain, orchestration steps, delivery integration
4. **qa-engineer** — Verify end-to-end delivery, test failure paths
5. **critic** — Review delivery reliability, content quality, user value
6. **tech-writer** — Document notification setup and troubleshooting (optional)

### Estimated Effort

- **architect:** 2 hours (this document)
- **db-engineer:** 2 hours (schema design, migration)
- **developer:** 8-12 hours (domain + steps + delivery)
- **qa-engineer:** 3-4 hours (end-to-end testing)
- **critic:** 2 hours (review)
- **Total:** ~17-20 hours

### Key Contracts

**Notification Model:**
```python
@dataclass
class Notification:
    id: str
    type: str  # "morning_brief", "evening_review", "midday_replan"
    recipient: str  # user identifier (e.g., "sergey")
    channel: str  # "openclaw", "email", "push"
    payload_json: str  # JSON-encoded content
    status: str  # "pending", "delivered", "failed"
    created_at: datetime
    delivered_at: Optional[datetime]
    error_message: Optional[str]
```

**Morning Brief Payload:**
```json
{
  "type": "morning_brief",
  "date": "2026-03-26",
  "summary": "Your daily plan is ready. Focus: 3 high-priority tasks.",
  "suggestions": [
    {"text": "Schedule buffer for deep work", "type": "schedule_buffer"},
    {"text": "Break down large task into subtasks", "type": "reduce_scope"},
    {"text": "Move high-priority task to calendar", "type": "task_to_calendar"}
  ],
  "link": "http://localhost:5173/suggestions"
}
```

**Orchestration Step Output (morning_brief_build):**
```json
{
  "step": "morning_brief_build",
  "notification_id": "notif_abc123",
  "recipient": "sergey",
  "channel": "openclaw",
  "content_length": 245
}
```

**Orchestration Step Output (notification_delivery):**
```json
{
  "step": "notification_delivery",
  "notification_id": "notif_abc123",
  "status": "delivered",
  "delivered_at": "2026-03-26T06:03:12Z"
}
```

### Migration: `0015_notifications.sql`

```sql
CREATE TABLE notifications (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    recipient TEXT NOT NULL,
    channel TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    delivered_at TEXT,
    error_message TEXT
);

CREATE INDEX idx_notifications_recipient_created ON notifications(recipient, created_at DESC);
CREATE INDEX idx_notifications_status ON notifications(status);
```

### Delivery Integration: OpenClaw Message Plugin

**Assumption:** OpenClaw message plugin is available and configured for Telegram/chat delivery.

**Implementation:**
```python
# opti/domains/notifications/delivery.py

async def deliver_via_openclaw(notification: Notification) -> bool:
    """Deliver notification via OpenClaw message plugin."""
    try:
        payload = json.loads(notification.payload_json)
        message_text = _format_morning_brief(payload)
        
        # Call OpenClaw message API (placeholder)
        # In reality, this would use OpenClaw's message plugin
        # For MVP, we can use a simple HTTP call or subprocess
        
        # Example: subprocess call to openclaw CLI
        # subprocess.run(["openclaw", "message", "send", "--text", message_text])
        
        # For now, log to console as MVP
        logger.info(f"[NOTIFICATION] {message_text}")
        return True
    except Exception as e:
        logger.error(f"Failed to deliver notification {notification.id}: {e}")
        return False

def _format_morning_brief(payload: dict) -> str:
    """Format morning brief payload as text message."""
    summary = payload.get("summary", "Your daily plan is ready.")
    suggestions = payload.get("suggestions", [])
    link = payload.get("link", "")
    
    text = f"🌅 Good morning!\n\n{summary}\n\n"
    
    if suggestions:
        text += "💡 Top suggestions:\n"
        for i, suggestion in enumerate(suggestions[:3], 1):
            text += f"{i}. {suggestion['text']}\n"
        text += "\n"
    
    if link:
        text += f"👉 View details: {link}"
    
    return text
```

---

## Risks & Mitigations

### Risk 1: OpenClaw Message Plugin Not Available

**Mitigation:**  
- Start with console logging as MVP
- Add file-based notification log: `logs/notifications-YYYYMMDD.log`
- User can manually check log file for morning brief
- Upgrade to real delivery in Stage 9

### Risk 2: Notification Delivery Fails Silently

**Mitigation:**  
- Persist notification record with `status=failed` and `error_message`
- Log delivery failures to orchestration step output
- User can inspect orchestration run detail in Settings page
- Add retry logic in Stage 9 if needed

### Risk 3: Notification Content Is Too Verbose

**Mitigation:**  
- Start with minimal text format (summary + top 3 suggestions)
- Iterate based on user feedback
- Add content length limits (e.g., max 500 chars)

### Risk 4: User Doesn't Want Notifications at 06:00

**Mitigation:**  
- Respect `notifications_enabled` setting (already exists)
- User can disable via Settings page
- Add time-of-day preferences in Stage 9

### Risk 5: Notification Delivery Blocks Orchestration

**Mitigation:**  
- Notification delivery is the last step in pipeline
- If delivery fails, orchestration still completes successfully
- Delivery failure does not mark entire run as failed

---

## Success Criteria

**Stage 8 is complete when:**

1. ✅ `notifications` table exists and is migrated
2. ✅ `morning_brief_build` orchestration step assembles notification payload
3. ✅ `notification_delivery` orchestration step delivers via OpenClaw (or logs to file)
4. ✅ Daily pipeline includes both new steps
5. ✅ Notification record is persisted with delivery status
6. ✅ User receives morning brief after orchestration completes (or can check log file)
7. ✅ `notifications_enabled` setting is respected
8. ✅ End-to-end test verifies: orchestration → notification → delivery
9. ✅ Failed delivery is logged and visible in orchestration run detail

**User-facing outcome:**  
User wakes up and sees a morning brief notification (or log entry) summarizing today's plan and top suggestions, without needing to manually open the UI.

---

## What Comes After Stage 8

**Stage 9: Multi-Channel Notifications & Evening Review**
- Add email delivery channel
- Add push notification channel
- Implement evening review notification
- Add user-configurable delivery times
- Add notification history UI

**Stage 10: Midday Replan & Adaptive Scheduling**
- Implement midday execution drift detection
- Trigger replan if significant drift detected
- Send midday replan notification
- Integrate with calendar for real-time adjustments

**Stage 11: Notification Preferences & Templates**
- Per-notification-type preferences
- Rich notification templates (HTML email, push with actions)
- Notification digest (combine multiple notifications)
- Snooze/dismiss actions

---

## Alternatives Considered

### Alternative 1: Skip Notifications, Focus on Frontend Polling

**Pros:** No new domain, simpler implementation  
**Cons:** User must keep UI open, no proactive guidance, low value

**Verdict:** Rejected. Notifications are the highest-value next step.

### Alternative 2: Implement Full Multi-Channel Notifications in Stage 8

**Pros:** Complete notification system in one stage  
**Cons:** High complexity, long implementation time, risky scope creep

**Verdict:** Rejected. Too large for one stage. Start with single-channel MVP.

### Alternative 3: Implement Evening Review Before Morning Brief

**Pros:** Evening review might be more valuable for reflection  
**Cons:** Morning brief is more actionable (sets the day), evening review can wait

**Verdict:** Rejected. Morning brief is higher priority.

### Alternative 4: Implement Notification History UI Before Delivery

**Pros:** Better observability  
**Cons:** Delivery is more valuable than history, history can be added later

**Verdict:** Rejected. Delivery first, history later.

---

## Conclusion

**Stage 8: Notification Integration & Morning Brief Delivery** is the correct next main stage after Stage 7.

**Why:**
- Closes the highest-value gap (user doesn't know orchestration ran)
- Bounded scope (two steps, one domain, one channel)
- Practical implementation (leverages OpenClaw message plugin)
- Testable end-to-end
- Reversible via settings

**What it delivers:**
- User receives morning brief after daily orchestration
- Orchestration value is surfaced proactively
- Foundation for future notification types (evening review, midday replan)

**What it avoids:**
- Multi-channel complexity
- Rich template systems
- Notification history UI
- Retry logic
- User-configurable delivery times

**Next steps:**
1. Pulse reviews and approves this recommendation
2. Spawn db-engineer to design `notifications` schema
3. Spawn developer to implement notification domain and orchestration steps
4. Spawn qa-engineer to verify end-to-end delivery
5. Spawn critic to review delivery reliability and user value

---

**End of Recommendation**
