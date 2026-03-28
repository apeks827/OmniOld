# Operator Lightweight UI Note

Date: 2026-03-28  
Status: Shipped UI note (aligned to implementation)

## Intent

Keep `/operator` as a **lightweight action surface**:
- capture
- inbox discard
- task completion
- small read-only status
- handoff to the full suggestions workflow

Do **not** keep inline suggestion review on `/operator`.

## Required UI changes

### 1) Remove suggestion review from `/operator`
In `opti-frontend/src/features/operator/OperatorInboxPage.vue`:
- remove the suggestion summary count card
- remove the suggestions sidebar section
- remove accept/dismiss suggestion actions
- remove suggestion-specific feedback copy and imports/types

`/operator` should not duplicate `SuggestionsPage`.

### 2) Add a small notification delivery widget
Placement:
- below the top summary/date area
- above the main inbox/tasks/calendar content

Behavior:
- only show when `today.notification_status.has_notification === true`
- compact, read-only status block
- use calm status styling:
  - delivered = green
  - pending = amber
  - failed = red

Content in shipped UI:
- status badge with delivered / pending / failed label
- delivered timestamp when `delivered_at` exists
- error text when `error_message` exists
- no extra notification fetch; data comes from `operatorApi.getToday()`

### 3) Add a daily review handoff card
Placement:
- directly below the notification widget
- before main content grid

Behavior:
- show only when `today.daily_review.exists === true`
- primary CTA links to `/suggestions?date=${today.date}`
- show pending count when `pending_suggestions_count > 0`
- if count is 0, still allow navigation, but use more neutral supporting copy

This card should feel like **"review continues there"**, not like a second suggestions surface.

## Component-level recommendation

Keep implementation inside `src/features/operator/OperatorInboxPage.vue` for this slice.
Do **not** introduce a new operator Pinia store just for these additions.

Recommended local computed helpers:
- `hasDailyReview`
- `pendingSuggestionsCount`
- `hasNotificationStatus`
- `notificationTone`
- `notificationTitle`
- `notificationDetail`
- `reviewLink`

If the component starts to feel crowded, extract only two presentational children:
- `OperatorNotificationStatusCard.vue`
- `OperatorDailyReviewHandoffCard.vue`

That extraction is optional; avoid over-structuring.

## Suggestions page handoff requirement (SHIPPED)

`SuggestionsPage.vue` now reads and reacts to `route.query.date`.

Shipped behavior:
- initializes selected date from `route.query.date` when valid
- falls back to `getLocalDateString()` when absent/invalid
- watches query date changes and refetches when the route is reused

This ensures `/operator -> /suggestions?date=YYYY-MM-DD` navigation is deterministic and day-specific.

## Labels / copy guidance

### EN
- `notificationDelivered`: `Morning brief delivered`
- `notificationPending`: `Morning brief pending`
- `notificationFailed`: `Morning brief delivery failed`
- `notificationPendingDetail`: `Waiting for delivery`
- `dailyReviewReady`: `Daily review is ready`
- `pendingSuggestionsCount`: `{n} pending suggestions`
- `reviewSuggestionsCta`: `Review suggestions`

### RU
- `notificationDelivered`: `Утренний брифинг доставлен`
- `notificationPending`: `Утренний брифинг ожидает отправки`
- `notificationFailed`: `Ошибка доставки утреннего брифинга`
- `notificationPendingDetail`: `Ожидание доставки`
- `dailyReviewReady`: `Ежедневный обзор готов`
- `pendingSuggestionsCount`: `{n} рекомендаций ждут разбора`
- `reviewSuggestionsCta`: `Разобрать рекомендации`

Recommendation: prefer **Review/Разобрать** wording over **View/Посмотреть** for the CTA because the next page is an action surface, not a read-only detail page.

## State guidance

### Loading
- keep existing page-level loading for first load
- do not add separate skeleton complexity for this slice

### Empty
- no review → hide handoff card completely
- no notification → hide notification widget completely
- do not show placeholder cards for absent optional status blocks

### Error
- if `/operator/today` fails, keep existing page-level error
- if notification error text is long, clamp/truncate to avoid blowing up card height
- avoid raw technical error dumps in the widget

### Refresh
- global refresh should update inbox + today summary together
- do not add an extra refresh button inside the new cards

## UX risks to avoid

1. **Do not keep any inline suggestion accept/dismiss on `/operator`.**
2. **Do not duplicate suggestion titles or lists on `/operator`.** Count + handoff is enough.
3. **Do not make the notification widget feel like orchestration monitoring.** It is a user-facing delivery status hint, not an admin console.
4. **Do not overuse badges and micro-metrics.** One count badge is enough.
5. **Do not break route reuse on `/suggestions?date=...`.** This is a real blocker.
6. **Do not expand the top summary row with too many new tiles.** Keep new info in separate compact cards.

## Implementation readiness

Status: **SHIPPED** (2026-03-28).

Shipped UI matches the design intent with one copy adjustment:
- CTA uses action-oriented wording (`Review suggestions` / `Разобрать рекомендации`) as recommended
- Top summary row naturally became 3 tiles after removing the suggestions count tile
