# Inbox Bulk Actions & AI Re-enrichment Design

**Status:** Draft  
**Author:** architect  
**Date:** 2026-03-26

---

## Problem Statement

Current inbox implementation has three gaps:

1. **Priority assignment is biased toward domestic tasks** — AI prompt doesn't cover work, health, learning, social domains adequately
2. **No visibility into AI vs fallback extraction** — users can't tell which items were AI-enriched vs deterministic fallback
3. **No bulk operations** — users must discard/materialize/re-enrich items one by one

---

## 1. Improved Priority Prompt Guidance

### Design Principle

Priority should reflect **urgency × impact × context**, not just task category.

### Priority Heuristics by Domain

#### Work Tasks (meetings, coding, reviews, deadlines)
- **P1 (Critical):** Blocking others, imminent deadline (<24h), production incident, executive request
- **P2 (High):** Team dependency, this-week deadline, code review blocking merge, scheduled meeting prep
- **P3 (Medium):** Routine work, backlog grooming, documentation, refactoring
- **P4 (Low):** Nice-to-have improvements, exploratory research, optional training

#### Personal Errands (shopping, appointments, admin)
- **P1:** Medical appointment today, passport/visa deadline, critical bill payment
- **P2:** Scheduled appointment this week, time-sensitive purchase (event, travel)
- **P3:** Routine shopping, non-urgent admin, subscription renewal
- **P4:** Wishlist items, optional upgrades, browsing

#### Household Tasks (cleaning, cooking, maintenance)
- **P1:** Safety issue (leak, electrical), spoiling food, broken essential (fridge, heating)
- **P2:** Weekly cleaning routine, meal prep for next 2 days, scheduled maintenance
- **P3:** Decluttering, deep cleaning, non-urgent repairs
- **P4:** Aspirational organization, cosmetic improvements

#### Health & Fitness (exercise, medical, sleep)
- **P1:** Acute symptoms, medication refill running out, injury requiring attention
- **P2:** Scheduled workout (habit), routine checkup, preventive care
- **P3:** Stretch goals (extra workout), wellness research, supplement exploration
- **P4:** Aspirational fitness content, optional biohacking

#### Learning & Development (courses, reading, skills)
- **P1:** Certification exam this week, work-required training deadline
- **P2:** Active course with weekly deadlines, skill needed for current project
- **P3:** Ongoing reading habit, exploratory learning, side project
- **P4:** Saved articles, aspirational courses, curiosity browsing

#### Social & Family (events, calls, obligations)
- **P1:** Today's event, urgent family matter, RSVP deadline
- **P2:** This week's social commitment, scheduled call, gift purchase for upcoming event
- **P3:** Casual hangout, non-urgent catch-up, birthday planning (>1 week out)
- **P4:** Someday reconnect, optional social browsing

### Prompt Template (Russian)

```
Определи приоритет задачи по шкале P1 (критично) → P4 (низкий приоритет).

Учитывай:
- Срочность: есть ли дедлайн? блокирует ли других? требует ли немедленного действия?
- Влияние: насколько важен результат? какова цена откладывания?
- Контекст: рабочая задача, личное дело, здоровье, обучение, социальное обязательство?

Эвристики по категориям:

**Работа** (встречи, код, ревью, дедлайны):
- P1: блокирует команду, дедлайн <24ч, инцидент, запрос руководства
- P2: зависимость команды, дедлайн на этой неделе, code review перед мержем, подготовка к встрече
- P3: рутинная работа, бэклог, документация, рефакторинг
- P4: улучшения nice-to-have, исследования, опциональное обучение

**Личные дела** (покупки, встречи, админ):
- P1: медицинская встреча сегодня, дедлайн паспорта/визы, критичный платёж
- P2: запланированная встреча на этой неделе, покупка к событию/поездке
- P3: рутинные покупки, неспешный админ, продление подписки
- P4: wishlist, опциональные апгрейды, browsing

**Дом** (уборка, готовка, ремонт):
- P1: проблема безопасности (протечка, электрика), портящаяся еда, сломано критичное (холодильник, отопление)
- P2: еженедельная уборка, готовка на ближайшие 2 дня, запланированное обслуживание
- P3: разбор вещей, глубокая уборка, неспешный ремонт
- P4: aspirational организация, косметические улучшения

**Здоровье и фитнес** (тренировки, медицина, сон):
- P1: острые симптомы, заканчиваются лекарства, травма требует внимания
- P2: запланированная тренировка (привычка), плановый осмотр, профилактика
- P3: дополнительная тренировка (stretch goal), wellness-исследования, добавки
- P4: aspirational фитнес-контент, опциональный biohacking

**Обучение и развитие** (курсы, чтение, навыки):
- P1: экзамен на сертификацию на этой неделе, обязательное рабочее обучение с дедлайном
- P2: активный курс с еженедельными дедлайнами, навык нужен для текущего проекта
- P3: ongoing чтение, exploratory обучение, side project
- P4: сохранённые статьи, aspirational курсы, curiosity browsing

**Социальное и семья** (события, звонки, обязательства):
- P1: событие сегодня, срочное семейное дело, дедлайн RSVP
- P2: социальное обязательство на этой неделе, запланированный звонок, подарок к событию
- P3: casual встреча, неспешный catch-up, планирование дня рождения (>1 недели)
- P4: someday reconnect, опциональный social browsing

Верни приоритет: P1, P2, P3 или P4.
```

### Prompt Template (English)

```
Determine task priority on scale P1 (critical) → P4 (low priority).

Consider:
- Urgency: is there a deadline? does it block others? does it require immediate action?
- Impact: how important is the outcome? what's the cost of delay?
- Context: work task, personal errand, health, learning, social obligation?

Heuristics by category:

**Work** (meetings, coding, reviews, deadlines):
- P1: blocking team, deadline <24h, production incident, executive request
- P2: team dependency, this-week deadline, code review blocking merge, meeting prep
- P3: routine work, backlog grooming, documentation, refactoring
- P4: nice-to-have improvements, exploratory research, optional training

**Personal Errands** (shopping, appointments, admin):
- P1: medical appointment today, passport/visa deadline, critical bill payment
- P2: scheduled appointment this week, time-sensitive purchase (event, travel)
- P3: routine shopping, non-urgent admin, subscription renewal
- P4: wishlist items, optional upgrades, browsing

**Household** (cleaning, cooking, maintenance):
- P1: safety issue (leak, electrical), spoiling food, broken essential (fridge, heating)
- P2: weekly cleaning routine, meal prep for next 2 days, scheduled maintenance
- P3: decluttering, deep cleaning, non-urgent repairs
- P4: aspirational organization, cosmetic improvements

**Health & Fitness** (exercise, medical, sleep):
- P1: acute symptoms, medication refill running out, injury requiring attention
- P2: scheduled workout (habit), routine checkup, preventive care
- P3: stretch goals (extra workout), wellness research, supplement exploration
- P4: aspirational fitness content, optional biohacking

**Learning & Development** (courses, reading, skills):
- P1: certification exam this week, work-required training deadline
- P2: active course with weekly deadlines, skill needed for current project
- P3: ongoing reading habit, exploratory learning, side project
- P4: saved articles, aspirational courses, curiosity browsing

**Social & Family** (events, calls, obligations):
- P1: today's event, urgent family matter, RSVP deadline
- P2: this week's social commitment, scheduled call, gift purchase for upcoming event
- P3: casual hangout, non-urgent catch-up, birthday planning (>1 week out)
- P4: someday reconnect, optional social browsing

Return priority: P1, P2, P3, or P4.
```

---

## 2. Inbox Card UI Enhancement

### Current State
```
┌─────────────────────────────────────┐
│ Task Title                          │
│ Description preview...              │
│ Priority: P2 | Due: 2026-03-28     │
│ [Discard] [Materialize]            │
└─────────────────────────────────────┘
```

### Proposed Design
```
┌─────────────────────────────────────┐
│ ☐ Task Title              🤖 AI     │  ← checkbox + AI/fallback badge
│ Description preview...              │
│ Priority: P2 | Due: 2026-03-28     │
│ [↻ Re-enrich] [Discard] [Material.]│  ← re-enrich button added
└─────────────────────────────────────┘
```

### Badge Design

**AI-enriched:**
- Badge: `🤖 AI` or `✨ AI`
- Color: subtle blue/purple tint
- Tooltip: "Enriched by {model}" (e.g., "gpt-4o-mini")

**Fallback:**
- Badge: `⚙️ Fallback` or `📋 Manual`
- Color: neutral gray
- Tooltip: "Deterministic extraction (no AI)"

### Re-enrich Button

- Icon: `↻` (circular arrow)
- Label: "Re-enrich" (or just icon on mobile)
- Behavior:
  - Calls `/api/v1/inbox/{id}/enrich`
  - Shows loading spinner during request
  - Updates card in-place on success
  - Shows error toast on failure
- Placement: left of Discard/Materialize buttons

### Layout Constraints

- Checkbox: 20×20px, left-aligned, 8px margin
- Badge: right-aligned in header row, 60-80px width
- Buttons: maintain current spacing, add re-enrich as first action button
- Mobile: stack buttons vertically if needed, keep badge visible

---

## 3. Bulk Actions UI

### Selection State

**Per-card:**
- Checkbox in top-left of card header
- Selected state: card border highlight (e.g., blue 2px border)
- Checkbox state synced with global selection set

**Global selection:**
- Maintained in frontend state: `Set<string>` of inbox item IDs
- "Select All" checkbox in inbox header (above cards)
- "Clear Selection" action when items selected

### Bulk Action Bar

**Trigger:** appears when `selectedIds.size > 0`

**Position:** sticky bar at bottom of viewport (or top of inbox list)

**Layout:**
```
┌─────────────────────────────────────────────────────────┐
│ 3 items selected  [Delete] [Materialize] [Re-enrich]  [×]│
└─────────────────────────────────────────────────────────┘
```

**Actions:**
- **Delete:** calls bulk delete endpoint, removes from inbox
- **Materialize:** calls bulk materialize endpoint, converts to tasks
- **Re-enrich:** calls bulk re-enrich endpoint, updates in-place
- **× (Clear):** clears selection

**Confirmation:**
- Delete: show confirmation modal ("Delete 3 items?")
- Materialize: show confirmation modal ("Create 3 tasks?")
- Re-enrich: no confirmation (non-destructive)

### State Management

**Frontend state:**
```typescript
interface InboxState {
  items: InboxItem[];
  selectedIds: Set<string>;
  bulkActionInProgress: boolean;
  bulkActionError: string | null;
}

// Actions
function toggleSelection(id: string): void;
function selectAll(): void;
function clearSelection(): void;
function bulkDelete(ids: string[]): Promise<BulkResult>;
function bulkMaterialize(ids: string[]): Promise<BulkResult>;
function bulkReEnrich(ids: string[]): Promise<BulkResult>;
```

**Optimistic updates:**
- Delete: remove from UI immediately, rollback on error
- Materialize: remove from inbox immediately, rollback on error
- Re-enrich: show loading state, update on success

**Error handling:**
- Partial success: show toast with success/failure counts
- Full failure: show error modal with details
- Network error: show retry option

---

## 4. Backend API Contract

### Bulk Delete

**Endpoint:** `POST /api/v1/inbox/bulk/delete`

**Request:**
```json
{
  "ids": ["uuid1", "uuid2", "uuid3"]
}
```

**Response (success):**
```json
{
  "deleted": ["uuid1", "uuid2"],
  "failed": [
    {
      "id": "uuid3",
      "error": "Item not found"
    }
  ],
  "summary": {
    "total": 3,
    "succeeded": 2,
    "failed": 1
  }
}
```

**Response (full failure):**
```json
{
  "error": "Bulk delete failed",
  "details": "Database connection lost"
}
```

**Status codes:**
- `200 OK`: partial or full success (check `summary`)
- `400 Bad Request`: invalid request (e.g., empty `ids`)
- `500 Internal Server Error`: full failure

---

### Bulk Materialize

**Endpoint:** `POST /api/v1/inbox/bulk/materialize`

**Request:**
```json
{
  "ids": ["uuid1", "uuid2", "uuid3"]
}
```

**Response (success):**
```json
{
  "materialized": [
    {
      "inbox_id": "uuid1",
      "task_id": "task-uuid1"
    },
    {
      "inbox_id": "uuid2",
      "task_id": "task-uuid2"
    }
  ],
  "failed": [
    {
      "id": "uuid3",
      "error": "Invalid task_draft_json"
    }
  ],
  "summary": {
    "total": 3,
    "succeeded": 2,
    "failed": 1
  }
}
```

**Response (full failure):**
```json
{
  "error": "Bulk materialize failed",
  "details": "Task creation service unavailable"
}
```

**Status codes:**
- `200 OK`: partial or full success
- `400 Bad Request`: invalid request
- `500 Internal Server Error`: full failure

---

### Bulk Re-enrich

**Endpoint:** `POST /api/v1/inbox/bulk/enrich`

**Request:**
```json
{
  "ids": ["uuid1", "uuid2", "uuid3"]
}
```

**Response (success):**
```json
{
  "enriched": [
    {
      "id": "uuid1",
      "task_draft_json": { ... },
      "metadata": {
        "model": "gpt-4o-mini",
        "enriched_at": "2026-03-26T10:21:00Z"
      }
    },
    {
      "id": "uuid2",
      "task_draft_json": { ... },
      "metadata": {
        "model": "gpt-4o-mini",
        "enriched_at": "2026-03-26T10:21:01Z"
      }
    }
  ],
  "failed": [
    {
      "id": "uuid3",
      "error": "LLM rate limit exceeded"
    }
  ],
  "summary": {
    "total": 3,
    "succeeded": 2,
    "failed": 1
  }
}
```

**Response (full failure):**
```json
{
  "error": "Bulk enrich failed",
  "details": "LLM service unavailable"
}
```

**Status codes:**
- `200 OK`: partial or full success
- `400 Bad Request`: invalid request
- `429 Too Many Requests`: rate limit hit (retry with backoff)
- `500 Internal Server Error`: full failure

---

### Error Handling Strategy

**Partial failures:**
- Return `200 OK` with `failed` array
- Frontend shows toast: "2 of 3 items succeeded"
- User can retry failed items individually

**Full failures:**
- Return appropriate error status code
- Frontend shows error modal with retry option
- No optimistic updates are committed

**Rate limiting (re-enrich):**
- Backend respects LLM rate limits
- Returns `429` if bulk request would exceed quota
- Frontend suggests smaller batch or retry later

**Idempotency:**
- All bulk endpoints are idempotent
- Re-running same request is safe (e.g., re-enrich same item twice)

---

## 5. Frontend State Management

### State Shape

```typescript
interface InboxState {
  items: InboxItem[];
  selectedIds: Set<string>;
  bulkActionInProgress: boolean;
  bulkActionType: 'delete' | 'materialize' | 'enrich' | null;
  bulkActionError: string | null;
}

interface InboxItem {
  id: string;
  raw_text: string;
  task_draft_json: TaskDraft;
  metadata: {
    model: string; // "gpt-4o-mini" | "deterministic-fallback"
    enriched_at: string;
  };
  created_at: string;
}

interface TaskDraft {
  title: string;
  description: string;
  priority: 'P1' | 'P2' | 'P3' | 'P4';
  due_date?: string;
  tags?: string[];
}
```

### Actions

```typescript
// Selection
function toggleSelection(id: string): void {
  if (selectedIds.has(id)) {
    selectedIds.delete(id);
  } else {
    selectedIds.add(id);
  }
}

function selectAll(): void {
  selectedIds = new Set(items.map(item => item.id));
}

function clearSelection(): void {
  selectedIds.clear();
}

// Bulk operations
async function bulkDelete(ids: string[]): Promise<void> {
  bulkActionInProgress = true;
  bulkActionType = 'delete';
  
  try {
    const result = await api.post('/api/v1/inbox/bulk/delete', { ids });
    
    // Remove succeeded items
    items = items.filter(item => !result.deleted.includes(item.id));
    
    // Clear selection
    clearSelection();
    
    // Show result
    if (result.failed.length > 0) {
      showToast(`Deleted ${result.summary.succeeded} of ${result.summary.total} items`);
    } else {
      showToast(`Deleted ${result.summary.total} items`);
    }
  } catch (error) {
    bulkActionError = error.message;
    showErrorModal('Bulk delete failed', error.message);
  } finally {
    bulkActionInProgress = false;
    bulkActionType = null;
  }
}

async function bulkMaterialize(ids: string[]): Promise<void> {
  bulkActionInProgress = true;
  bulkActionType = 'materialize';
  
  try {
    const result = await api.post('/api/v1/inbox/bulk/materialize', { ids });
    
    // Remove succeeded items
    const succeededIds = result.materialized.map(m => m.inbox_id);
    items = items.filter(item => !succeededIds.includes(item.id));
    
    // Clear selection
    clearSelection();
    
    // Show result
    if (result.failed.length > 0) {
      showToast(`Created ${result.summary.succeeded} of ${result.summary.total} tasks`);
    } else {
      showToast(`Created ${result.summary.total} tasks`);
    }
  } catch (error) {
    bulkActionError = error.message;
    showErrorModal('Bulk materialize failed', error.message);
  } finally {
    bulkActionInProgress = false;
    bulkActionType = null;
  }
}

async function bulkReEnrich(ids: string[]): Promise<void> {
  bulkActionInProgress = true;
  bulkActionType = 'enrich';
  
  try {
    const result = await api.post('/api/v1/inbox/bulk/enrich', { ids });
    
    // Update succeeded items
    result.enriched.forEach(enriched => {
      const item = items.find(i => i.id === enriched.id);
      if (item) {
        item.task_draft_json = enriched.task_draft_json;
        item.metadata = enriched.metadata;
      }
    });
    
    // Clear selection
    clearSelection();
    
    // Show result
    if (result.failed.length > 0) {
      showToast(`Re-enriched ${result.summary.succeeded} of ${result.summary.total} items`);
    } else {
      showToast(`Re-enriched ${result.summary.total} items`);
    }
  } catch (error) {
    bulkActionError = error.message;
    showErrorModal('Bulk re-enrich failed', error.message);
  } finally {
    bulkActionInProgress = false;
    bulkActionType = null;
  }
}
```

### Optimistic Updates

**Delete & Materialize:**
- Remove items from UI immediately
- Rollback on error (re-add to list)

**Re-enrich:**
- Show loading spinner on cards
- Update in-place on success
- Show error badge on failure (keep old data)

---

## 6. Migration Needs

### Database Schema

**No changes required.** Current schema already supports:
- `task_draft_json` with `metadata.model` field
- Single-item enrichment endpoint

### Backend Implementation

**New endpoints to add:**
- `POST /api/v1/inbox/bulk/delete`
- `POST /api/v1/inbox/bulk/materialize`
- `POST /api/v1/inbox/bulk/enrich`

**Shared logic:**
- Extract common error handling for partial failures
- Add rate limiting for bulk re-enrich (e.g., max 10 items per request)
- Add transaction support for delete/materialize (rollback on partial failure)

### Frontend Implementation

**New components:**
- `InboxCardCheckbox` — selection checkbox
- `InboxBulkActionBar` — sticky action bar
- `AIBadge` — AI/fallback indicator

**Updated components:**
- `InboxCard` — add checkbox, badge, re-enrich button
- `InboxList` — add selection state management

**New state:**
- `selectedIds: Set<string>`
- `bulkActionInProgress: boolean`
- `bulkActionType: string | null`

### Prompt Updates

**Location:** wherever priority extraction prompt lives (likely in backend LLM service)

**Change:** replace current priority prompt with new comprehensive version (Russian or English based on user locale)

**Testing:** verify priority assignment across all domains (work, personal, household, health, learning, social)

---

## 7. Implementation Phases

### Phase 1: Priority Prompt (Low Risk)
- Update prompt template in backend
- Test priority assignment across domains
- No UI changes required

### Phase 2: AI/Fallback Badge (Low Risk)
- Add badge component to inbox card
- Read `metadata.model` field
- No backend changes required

### Phase 3: Per-Item Re-enrich (Medium Risk)
- Add re-enrich button to inbox card
- Wire to existing `/api/v1/inbox/{id}/enrich` endpoint
- Add loading/error states

### Phase 4: Bulk Actions (High Risk)
- Implement backend bulk endpoints
- Add selection UI (checkboxes, bulk action bar)
- Add frontend state management
- Test partial failure scenarios

**Recommended order:** 1 → 2 → 3 → 4

---

## 8. Open Questions

1. **Rate limiting for bulk re-enrich:** What's acceptable batch size? (Suggest: max 10 items)
2. **Transaction safety:** Should bulk delete/materialize be atomic (all-or-nothing) or best-effort (partial success OK)?
3. **Selection persistence:** Should selection survive page refresh? (Suggest: no, clear on navigation)
4. **Keyboard shortcuts:** Should bulk actions support keyboard shortcuts (e.g., `Cmd+A` for select all)? (Suggest: yes, add later)
5. **Mobile UX:** How should bulk action bar behave on mobile? (Suggest: sticky bottom bar, stack buttons vertically)

---

## 9. Success Criteria

**Priority prompt:**
- AI correctly assigns priority for work, personal, household, health, learning, social tasks
- Priority distribution is reasonable (not all P1 or all P4)

**AI/Fallback badge:**
- Badge is visible on every inbox card
- Tooltip shows model name for AI-enriched items
- Badge does not clutter card layout

**Per-item re-enrich:**
- Button is discoverable and clickable
- Loading state is clear
- Success/failure feedback is immediate

**Bulk actions:**
- Selection state is clear and responsive
- Bulk action bar appears/disappears correctly
- Partial failures are handled gracefully
- User can recover from errors (retry, clear selection)

---

## 10. Non-Goals (Out of Scope)

- Undo/redo for bulk actions (can add later)
- Bulk editing (e.g., change priority for multiple items)
- Advanced filtering/sorting before bulk action
- Bulk export/import
- Scheduled bulk operations

---

**End of Design Document**
