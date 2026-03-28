# Operator Lightweight Integration Design

**Date:** 2026-03-28  
**Status:** SHIPPED (2026-03-28)  
**Context:** Stage 13 Phases 1-5 shipped; Phase 6 deferred; critic-revised narrow scope  
**Author:** architect role  
**Implementation note:** This document reflects the original design intent. See end-of-doc shipped-truth section for actual implementation differences.

---

## Executive Summary

This design implements a **minimal, bounded integration** between `/operator` and the daily suggestions/notifications system. The scope is deliberately narrow to avoid turning `/operator` into an overloaded admin panel.

**Important current-state finding:** the shipped `OperatorInboxPage.vue` already shows a `today.suggestions` section with inline accept/dismiss actions. That now conflicts with the critic-approved boundary. This pass therefore is not only additive; it must also **remove the suggestion list/actions from `/operator`** and replace them with a lightweight handoff to `/suggestions`.

**Final recommendation:** **SHIP** this narrow slice.

The integration for `/operator` should end up with exactly two lightweight suggestion/notification elements:
1. **Notification delivery status widget** — read-only visibility into today's notification delivery
2. **Daily review handoff card** — explicit navigation to `/suggestions` for the full review/acceptance workflow

**What this design explicitly does NOT do:**
- Duplicate `/suggestions` content on `/operator`
- Keep or expand inline suggestion accept/dismiss on `/operator`
- Add grouped acceptance UI to `/operator`
- Add attachment opportunities/acceptance modal to `/operator`
- Change `/operator` from a lightweight action surface to a heavy review surface

---

## 1. Exact Scope

### In scope

**0. Slim `/operator` back to its intended surface**

Before adding anything new, this pass should remove the existing suggestion-review block from `opti-frontend/src/features/operator/OperatorInboxPage.vue`:
- remove `today.suggestions` list rendering
- remove inline `acceptSuggestion()` / `dismissSuggestion()` actions
- remove suggestion accept/dismiss buttons from `/operator`
- keep `/operator` focused on capture, inbox discard, task completion, and lightweight status/navigation

This is required to satisfy the tightened boundary; otherwise the page continues to duplicate `/suggestions`.

**1.1 Notification delivery status widget on `/operator`**

A small, read-only card showing:
- Today's notification delivery status (pending/delivered/failed)
- Delivery timestamp (if delivered)
- Error summary (if failed)
- Link to full notification history (future enhancement, not in this slice)

**1.2 Daily review handoff card from `/operator` to `/suggestions`**

A single explicit link/button that:
- Shows when today's daily review exists
- Navigates to `/suggestions?date=YYYY-MM-DD`
- Displays pending suggestion count as a badge (if > 0)

### Explicitly out of scope

- Duplicating `/suggestions` content on `/operator`
- Retaining the current inline suggestion review section on `/operator`
- Adding grouped acceptance to `/operator`
- Adding attachment opportunities/acceptance modal to `/operator`
- Inline suggestion acceptance on `/operator`
- Notification creation/editing UI
- Notification history pagination
- Notification retry/resend actions

---

## 2. Backend Changes

### 2.1 Extend existing `GET /api/v1/operator/today` response

Use the existing `/operator/today` endpoint as the **single operator summary contract** instead of adding another operator-specific read endpoint. This keeps the frontend fetch model simple and avoids an unnecessary third page-load request.

**Current response shape:**
```json
{
  "date": "2026-03-28",
  "tasks": [...],
  "calendar": [...],
  "suggestions": [...],
  "inbox_count": 5
}
```

**Revised response shape:**
```json
{
  "date": "2026-03-28",
  "tasks": [...],
  "calendar": [...],
  "inbox_count": 5,
  "daily_review": {
    "exists": true,
    "review_id": "review_123",
    "pending_suggestions_count": 8
  },
  "notification_status": {
    "has_notification": true,
    "id": "notif_abc123",
    "type": "morning_brief",
    "status": "delivered",
    "created_at": "2026-03-28T06:00:00Z",
    "delivered_at": "2026-03-28T06:00:15Z",
    "error_message": null
  }
}
```

**Important contract change:** remove `suggestions` from `OperatorTodayResponse`. `/operator` should no longer fetch or render suggestion card content. It only needs a handoff summary.

**New nested structures:**
- `daily_review.exists` (boolean)
- `daily_review.review_id` (string | null)
- `daily_review.pending_suggestions_count` (integer)
- `notification_status.has_notification` (boolean)
- `notification_status.*` delivery metadata when present

**Implementation location:** `opti/api/v1/operator.py`

**Dependencies:**
- `SuggestionsRepository` (already exists)
- `NotificationRepository` (already exists)

**Implementation notes:**
- Keep task/calendar/inbox logic as-is
- Stop serializing pending suggestion rows into `/operator/today`
- Replace suggestion serialization with summary-only logic:
  - query `daily_reviews` by date
  - if review exists, compute pending count by listing and counting adaptation + task candidates
  - call `notification_repo.get_latest_notification_for_date(NotificationType.MORNING_BRIEF, resolved_date)`
- Return `daily_review` and `notification_status` summaries only
- No new write paths, no auth expansion, no schema change required

**Shipped backend shape inside `operator_today()`:**
```python
review = await suggestions_repo.get_daily_review_by_date(resolved_date.isoformat())
pending_suggestions_count = 0
if review:
    adaptation_candidates = await suggestions_repo.list_adaptation_candidates(
        review.id,
        status=SuggestionStatus.PENDING,
    )
    task_candidates = await suggestions_repo.list_task_candidates(
        review.id,
        status=SuggestionStatus.PENDING,
    )
    pending_suggestions_count = len(adaptation_candidates) + len(task_candidates)

latest_notification = await notification_repo.get_latest_notification_for_date(
    NotificationType.MORNING_BRIEF,
    resolved_date.isoformat(),
)
```

**Note:** The shipped implementation computes pending count inline rather than via a dedicated repository helper. This is simpler and avoids an extra query method.

### 2.2 Repository/helper shape in shipped code

The shipped code ended up with one new notification read helper and no new suggestion count helper.

**In `opti/domains/notifications/repository.py`:**

Shipped method:
```python
async def get_latest_notification_for_date(
    self,
    notification_type: NotificationType,
    target_date: str,
) -> Optional[Notification]:
    """Get the latest notification of a given type for a specific date."""
    query = """
        SELECT * FROM notifications
        WHERE type = ?
        AND date(created_at) = date(?)
        ORDER BY created_at DESC
        LIMIT 1
    """
```

**Truthfulness note:** the implementation uses SQLite `date(created_at) = date(?)`, not an explicit start/end-of-day range query. Docs should not imply the range-based version shipped when it did not.

**In `opti/domains/suggestions/repository.py`:**

No dedicated `count_pending_candidates_for_review()` helper was added in this slice.
The operator summary computes the count by reusing:
- `list_adaptation_candidates(review.id, status=SuggestionStatus.PENDING)`
- `list_task_candidates(review.id, status=SuggestionStatus.PENDING)`
- `len(adaptation_candidates) + len(task_candidates)`

This is enough for the shipped operator summary card and is the behavior covered by integration tests.

### 2.3 Security / boundary notes

- Keep existing Telegram auth requirement on `/operator` routes
- Expose only summary metadata already present in the current user-visible surfaces
- Do not expose notification payload JSON or full suggestion bodies through `/operator/today`
- Fail closed to empty summary objects when no review / notification exists

---

## 3. Frontend Changes

### 3.1 API contract changes in `opti-frontend/src/api/operator.ts`

There is **no current `src/stores/operator.ts` file** in the frontend repo despite the task path list. Current operator state lives locally inside `src/features/operator/OperatorInboxPage.vue`. For this narrow slice, keep that pattern and avoid introducing a dedicated store.

**Remove suggestion-list typing from the operator surface:**
- `OperatorSuggestionItem` becomes unused and should be removed from the operator API client
- `OperatorTodayResponse.suggestions` should be removed

**Add new summary types instead:**
```typescript
export interface OperatorDailyReviewSummary {
  exists: boolean
  review_id: string | null
  pending_suggestions_count: number
}

export interface OperatorNotificationStatusSummary {
  has_notification: boolean
  id: string | null
  type: string | null
  status: 'pending' | 'delivered' | 'failed' | null
  created_at: string | null
  delivered_at: string | null
  error_message: string | null
}

export interface OperatorTodayResponse {
  date: string
  tasks: OperatorTaskItem[]
  calendar: OperatorCalendarItem[]
  inbox_count: number
  daily_review: OperatorDailyReviewSummary
  notification_status: OperatorNotificationStatusSummary
}
```

**API method changes:**
- keep `operatorApi.getToday()`
- do **not** add a separate `getNotificationStatus()` call
- keep `getInbox()` / `capture()` / `act()` unchanged

---

### 3.2 Update `OperatorInboxPage.vue`

**Remove existing suggestion-review block**

Delete the current `/operator` suggestion section and related action logic:
- remove the `today.suggestions` summary card count
- remove the sidebar `suggestions` section
- remove `acceptSuggestion()` and `dismissSuggestion()`
- remove `OperatorSuggestionKind` import and any operator-side suggestion action calls

This is a required boundary correction, not optional cleanup.

---

### 3.3 Add notification status widget to `OperatorInboxPage.vue`

**File:** `opti-frontend/src/features/operator/OperatorInboxPage.vue`

**Placement:** After the summary cards section, before the feedback message.

**Component structure:**
```vue
<section 
  v-if="today.notification_status.has_notification" 
  class="rounded-2xl border bg-white px-4 py-4 shadow-sm sm:px-5"
  :class="notificationStatusBorderClass"
>
  <div class="flex items-start gap-3">
    <div class="flex-shrink-0">
      <svg 
        class="h-5 w-5" 
        :class="notificationStatusIconClass"
        fill="currentColor" 
        viewBox="0 0 20 20"
      >
        <path v-if="today.notification_status.status === 'delivered'" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" />
        <path v-else-if="today.notification_status.status === 'failed'" fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
        <path v-else d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" />
      </svg>
    </div>
    <div class="flex-1 min-w-0">
      <p class="text-sm font-medium" :class="notificationStatusTextClass">
        {{ notificationStatusLabel }}
      </p>
      <p class="mt-1 text-xs text-gray-500">
        {{ notificationStatusDetail }}
      </p>
    </div>
  </div>
</section>
```

**Computed properties:**
```typescript
const notificationStatusBorderClass = computed(() => {
  if (!today.value.notification_status.has_notification || !today.value.notification_status.status) return 'border-gray-200'
  const status = today.value.notification_status.status
  if (status === 'delivered') return 'border-green-200 bg-green-50'
  if (status === 'failed') return 'border-red-200 bg-red-50'
  return 'border-yellow-200 bg-yellow-50'
})

const notificationStatusIconClass = computed(() => {
  if (!today.value.notification_status.has_notification || !today.value.notification_status.status) return 'text-gray-400'
  const status = today.value.notification_status.status
  if (status === 'delivered') return 'text-green-600'
  if (status === 'failed') return 'text-red-600'
  return 'text-yellow-600'
})

const notificationStatusTextClass = computed(() => {
  if (!today.value.notification_status.has_notification || !today.value.notification_status.status) return 'text-gray-700'
  const status = today.value.notification_status.status
  if (status === 'delivered') return 'text-green-900'
  if (status === 'failed') return 'text-red-900'
  return 'text-yellow-900'
})

const notificationStatusLabel = computed(() => {
  if (!today.value.notification_status.has_notification || !today.value.notification_status.status) {
    return t.value.operator.notificationNone
  }
  const status = today.value.notification_status.status
  if (status === 'delivered') return t.value.operator.notificationDelivered
  if (status === 'failed') return t.value.operator.notificationFailed
  return t.value.operator.notificationPending
})

const notificationStatusDetail = computed(() => {
  const notif = today.value.notification_status
  if (!notif.has_notification || !notif.status) return ''
  
  if (notif.status === 'delivered' && notif.delivered_at) {
    return relativeTime(notif.delivered_at)
  }
  
  if (notif.status === 'failed' && notif.error_message) {
    return notif.error_message
  }
  
  if (notif.status === 'pending') {
    return t.value.operator.notificationPendingDetail
  }
  
  return ''
})
```

**Load model change:** use the existing `operatorApi.getToday()` result as the single summary source. No extra notification fetch is needed.

---

### 3.4 Add daily review handoff card to `OperatorInboxPage.vue`

**Placement:** After the notification status widget, before the main content grid.

**Component structure:**
```vue
<section 
  v-if="today.daily_review.exists" 
  class="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-4 shadow-sm sm:px-5"
>
  <div class="flex items-center justify-between gap-4">
    <div class="flex items-center gap-3">
      <div class="flex-shrink-0">
        <svg class="h-5 w-5 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
        </svg>
      </div>
      <div>
        <p class="text-sm font-medium text-blue-900">
          {{ t.value.operator.dailyReviewReady }}
        </p>
        <p v-if="today.daily_review.pending_suggestions_count > 0" class="mt-1 text-xs text-blue-700">
          {{ t.value.operator.pendingSuggestionsCount.replace('{n}', String(today.daily_review.pending_suggestions_count)) }}
        </p>
      </div>
    </div>
    <router-link
      :to="`/suggestions?date=${today.date}`"
      class="inline-flex items-center rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700"
    >
      {{ t.value.operator.viewSuggestions }}
      <svg class="ml-2 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
      </svg>
    </router-link>
  </div>
</section>
```

---

### 3.5 Route handoff change in `opti-frontend/src/pages/SuggestionsPage.vue`

Current `opti-frontend/src/pages/SuggestionsPage.vue` does **not** read `route.query.date`, so linking to `/suggestions?date=YYYY-MM-DD` will not actually open the requested day. This is a **mandatory blocker**, not polish: without this fix the daily review handoff card lies about where it navigates, and `/operator -> /suggestions` day-specific navigation is broken.

**File:** `opti-frontend/src/pages/SuggestionsPage.vue`

**Required changes:**
- import `useRoute` from `vue-router`
- initialize `selectedDate` from `route.query.date` when present and valid
- watch `route.query.date` so repeated navigations from `/operator` stay in sync even when the component instance is reused
- preserve fallback to `getLocalDateString()` when query param is missing or invalid

**Implementation shape:**
```typescript
import { onMounted, ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getLocalDateString } from '@/utils/date'

const route = useRoute()

function resolveQueryDate(value: unknown): string | null {
  if (typeof value !== 'string') return null
  return /^\d{4}-\d{2}-\d{2}$/.test(value) ? value : null
}

const selectedDate = ref<string>(resolveQueryDate(route.query.date) || getLocalDateString())

watch(
  () => route.query.date,
  async (value) => {
    const nextDate = resolveQueryDate(value) || getLocalDateString()
    if (nextDate === selectedDate.value) return
    selectedDate.value = nextDate
    await suggestionsStore.fetchDailyReview(selectedDate.value)
  }
)

onMounted(async () => {
  await suggestionsStore.fetchDailyReview(selectedDate.value)
})
```

This keeps `/operator -> /suggestions` navigation deterministic and date-specific, including repeated handoffs to different dates within the same SPA session.

---

### 3.6 Add i18n strings

**File:** `opti-frontend/src/lang/en.ts`

Shipped copy follows the action-oriented wording:

```typescript
operator: {
  // ... existing strings
  notificationDelivered: 'Morning brief delivered',
  notificationPending: 'Morning brief pending',
  notificationFailed: 'Morning brief delivery failed',
  notificationPendingDetail: 'Waiting for delivery',
  dailyReviewReady: 'Daily review is ready',
  pendingSuggestionsCount: '{n} pending suggestions',
  reviewSuggestionsCta: 'Review suggestions'
}
```

**File:** `opti-frontend/src/lang/ru.ts`

```typescript
operator: {
  // ... existing strings
  notificationDelivered: 'Утренний брифинг доставлен',
  notificationPending: 'Утренний брифинг ожидает отправки',
  notificationFailed: 'Ошибка доставки утреннего брифинга',
  notificationPendingDetail: 'Ожидание доставки',
  dailyReviewReady: 'Ежедневный обзор готов',
  pendingSuggestionsCount: '{n} рекомендаций ждут разбора',
  reviewSuggestionsCta: 'Разобрать рекомендации'
}
```

---

## 4. Validation Plan

### 4.1 Backend validation

**Primary contract checks:**
- `/operator/today` no longer returns suggestion bodies
- `/operator/today` returns `daily_review` and `notification_status` summary objects
- missing review / missing notification return empty summary values, not 500s
- **Dead suggestion serialization block (lines 227-253 in `opti/api/v1/operator.py`) is removed, not just unreachable**

**Manual API testing:**
```bash
# Test extended /today endpoint
curl -X GET "http://localhost:8000/api/v1/operator/today?date=2026-03-28" \
  -H "Authorization: Bearer <token>"

# Expected: existing fields + daily_review + notification_status summary objects
# Expected: suggestions field is absent
# Expected: no unreachable suggestion-row serialization code in the endpoint
```

**Test coverage in shipped slice:**
- `NotificationRepository.get_latest_notification_for_date()` — returns latest row, filters by type/date, returns `None` when missing
- `operator_today()` revised response shape — does not include `suggestions` field
- `/operator/today` computes `daily_review.pending_suggestions_count` from pending adaptation + task candidate lists

**Integration test:**
- Create daily review with pending candidates
- Create notification with delivered status
- Call `/operator/today` and verify summary objects
- Verify `suggestions` field is absent from the response
- Verify `daily_review.pending_suggestions_count` matches actual pending count
- Verify `notification_status` reflects actual notification state

---

### 4.2 Frontend validation

**Manual UI testing:**
1. Navigate to `/operator`
2. Verify the old suggestion list / accept / dismiss controls are gone
3. Verify notification status widget appears when notification exists
4. Verify widget shows correct status (delivered/failed/pending)
5. Verify daily review handoff card appears when review exists
6. Verify pending suggestions count badge shows correct number
7. Click "View suggestions" and verify `/suggestions` opens on the exact date from the query string
8. While staying in the SPA, navigate back to `/operator`, then click a handoff link for a different date and verify `SuggestionsPage.vue` updates to the new query date
9. Verify widget does not appear when no notification exists
10. Verify handoff card does not appear when no daily review exists

**Component / page test:**
- Mock `operatorApi.getToday()` with summary objects
- Verify suggestion section is absent
- Verify notification widget renders with correct status classes
- Verify handoff link renders with correct href
- Verify `SuggestionsPage.vue` initializes `selectedDate` from `route.query.date`
- Verify route query changes trigger a new fetch for the new date

**Blocker note:** query-date handoff is required for ship. If `/suggestions?date=...` does not drive the page date, the integration is broken even if the operator card renders correctly.

---

### 4.3 End-to-end validation

**Scenario 1: Happy path**
1. Run daily orchestration (creates review + notification)
2. Notification delivers successfully
3. Open `/operator`
4. Verify there is no inline suggestion-review section
5. Verify notification widget shows "delivered" status
6. Verify daily review handoff card shows with pending count
7. Click link and verify navigation to `/suggestions` for the correct date
8. Verify the suggestions page actually fetches/displays that date's review, not just today's default

**Scenario 2: Failed notification**
1. Run daily orchestration with OpenClaw unavailable
2. Notification fails
3. Open `/operator`
4. Verify notification widget shows "failed" status with error message
5. Verify daily review handoff card still works
6. Verify handoff still lands on the correct date in `/suggestions`

**Scenario 3: No review yet**
1. Open `/operator` on a fresh day (no orchestration run)
2. Verify notification widget does not appear
3. Verify daily review handoff card does not appear
4. Verify rest of `/operator` works normally

**Scenario 4: Reused component / query-date handoff**
1. Open `/operator?date=2026-03-28`
2. Click handoff to `/suggestions?date=2026-03-28`
3. Navigate back to `/operator?date=2026-03-29`
4. Click handoff again
5. Verify the already-mounted suggestions page updates to `2026-03-29` instead of staying stuck on the previous date

This scenario is mandatory because Vue route component reuse can hide the bug unless explicitly tested.

---

## 5. Estimated Effort

**Backend:**
- Extend existing `/operator/today` contract: 1-2 hours
- Add two repository helper methods: 1 hour
- Tests: 1-2 hours
- **Total backend: 3-5 hours**

**Frontend:**
- Update operator API types: 30-60 minutes
- Remove operator suggestion section/actions: 1-2 hours
- Notification status widget: 1-2 hours
- Daily review handoff card: 1 hour
- Suggestions query-date handoff fix: 30-60 minutes
- i18n strings + tests: 1-2 hours
- **Total frontend: 5-8 hours**

**Validation:**
- Manual testing: 1-2 hours
- Integration testing: 1 hour
- **Total validation: 2-3 hours**

**Grand total: 10-16 hours** (1.5-2 days for one developer)

---

## 6. Final Recommendation

**SHIP this narrow slice.**

**Why ship:**
1. **Bounded scope** — a small read-only widget plus a handoff card, while removing the current overreach
2. **Clear value** — operator gets visibility into notification delivery and one-tap navigation to the real review surface
3. **Low risk** — no new write paths, no complex state management, and fewer operator API concerns than today
4. **Honest contracts** — notification status is read-only; suggestions stay on `/suggestions`
5. **Preserves `/operator` as lightweight action surface** — capture, inbox discard, task complete, status, and navigation only

**Why NOT defer:**
- The critic's concerns about overloaded admin panel are addressed by both **adding less** and **removing the existing duplicate suggestion surface**
- The integration is genuinely lightweight and does not risk scope creep
- The effort is reasonable (10-16 hours) for the value delivered
- The design is implementation-ready with clear boundaries and aligns with the current codebase reality

**Post-ship considerations:**
- Monitor whether users actually use the notification status widget (may be low-value if notifications are reliable)
- Consider adding notification history link in a future iteration (not in this slice)
- Do NOT add inline suggestion acceptance to `/operator` — keep that on `/suggestions`

**Ship gate clarification:**
This slice shipped with the core critic blockers addressed:
1. `NotificationRepository.get_latest_notification_for_date()` was added
2. `/operator/today` now returns only summary data for daily review + notification state
3. query-date handoff in `SuggestionsPage.vue` is implemented and validated as mandatory behavior

**Truthfulness correction:** the broader `/operator/actions` backend still contains legacy suggestion mutation actions (`suggestion.task_candidate.set_status`, `suggestion.adaptation_candidate.set_status`). The shipped slice pruned the `/operator` page boundary and response contract; it did **not** fully prune the backend action surface in this pass.

---

## 7. Implementation Checklist

**Backend:**
- [ ] Add `NotificationRepository.get_latest_notification_for_date()`
- [ ] Add `SuggestionsRepository.count_pending_candidates_for_review()`
- [ ] Extend `GET /api/v1/operator/today` response with `daily_review` and `notification_status` summary objects
- [ ] Remove serialized suggestion bodies from `GET /api/v1/operator/today`
- [ ] **Delete dead suggestion serialization block from `opti/api/v1/operator.py:227-253`**
- [ ] Add unit tests for new repository methods
- [ ] Add integration tests for revised `/operator/today`
- [ ] Update API documentation

**Frontend:**
- [ ] Remove operator-side suggestion list and accept/dismiss actions
- [ ] Add operator summary types and revise `OperatorTodayResponse`
- [ ] **Remove `suggestions` field from `OperatorTodayResponse` type definition**
- [ ] **Remove `OperatorSuggestionItem` type (now unused)**
- [ ] Add notification status widget to `OperatorInboxPage.vue`
- [ ] Add daily review handoff card to `OperatorInboxPage.vue`
- [ ] Add query-date handoff support to `SuggestionsPage.vue`
- [ ] **Treat query-date handoff as blocker validation, not optional UX polish**
- [ ] Add i18n strings (en + ru)
- [ ] Add component tests
- [ ] Manual UI testing

**Validation:**
- [ ] Manual API testing
- [ ] End-to-end scenario testing
- [ ] Verify no regressions in capture / inbox discard / task completion flows
- [ ] Verify `/operator` no longer duplicates `/suggestions`
- [ ] Verify `/suggestions?date=YYYY-MM-DD` actually controls the opened review date
- [ ] Verify repeated handoffs between different dates work in the same SPA session

---

**End of design document.**
