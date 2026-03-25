# Phase 7a: Task Management UI Design

## 1. Overview
Phase 7a focuses on building a robust user interface for managing tasks and the inbox within the Opti project. This phase bridges the gap between raw backend capabilities and a productive user experience.

**Goals:**
- Provide a centralized, high-quality UI for task lifecycle management
- Enable quick capture and AI-assisted enrichment of raw input
- Support multiple viewing modes (Kanban, List)
- Integrate seamlessly with existing Calendar and agent infrastructure

**Out of Scope for Phase 7a:**
- Real-time WebSocket updates (deferred to Phase 7b)
- Advanced search/filtering beyond status and priority
- Task dependencies and subtasks
- Recurring tasks
- Mobile-specific UI optimizations

---

## 2. Core Views

### 2.1 Task Dashboard
**Primary interface for task management.**

**Kanban View:**
- 4 columns: `Pending`, `In Progress`, `Completed`, `Cancelled`
- Drag-and-drop to change status
- Visual priority indicators (color-coded badges)
- Due date warnings (red for overdue, yellow for today/tomorrow)
- Task count per column in header

**List View:**
- Dense table layout with sortable columns
- Columns: Title, Priority, Status, Due Date, Created, Actions
- Inline quick actions (complete, edit, delete)
- Bulk selection for batch operations

**Filters & Controls:**
- Status filter (multi-select)
- Priority filter (multi-select)
- Date range picker for due dates
- "Show completed" toggle (default: hidden)
- Search by title (client-side for Phase 7a)

### 2.2 Inbox Management
**Capture and enrichment workflow.**

**Quick Capture Bar:**
- Persistent input field (always visible or keyboard shortcut accessible)
- Submit creates inbox item with status `captured`
- Immediate feedback (success toast, item appears in Inbox Feed)

**Inbox Feed:**
- List of inbox items with status badges
- Status indicators:
  - `captured`: Gray, "Waiting for enrichment"
  - `enriching`: Blue spinner, "AI is analyzing..."
  - `enriched`: Green, "Ready to review"
  - `failed`: Red, "Enrichment failed"
  - `materialized`: Hidden by default (archived)
- Click to expand and see enriched draft
- Actions: "Accept & Create Task", "Edit Draft", "Discard"

**Materialization Workflow:**
1. User reviews enriched draft (title, description, priority, deadline hint)
2. User can edit fields before accepting
3. "Accept" button triggers task creation with `inbox_item_id` linkage
4. Inbox item transitions to `materialized` status
5. New task appears in Task Dashboard

### 2.3 Task Detail Modal
**Full-featured editor for task metadata.**

**Fields:**
- Title (required, 1-200 chars)
- Description (optional, rich text or markdown, up to 2000 chars)
- Status (dropdown: Pending, In Progress, Completed, Cancelled)
- Priority (dropdown: Low, Medium, High, Urgent)
- Due Date (date-time picker)
- Created/Updated timestamps (read-only)
- Inbox source link (if applicable, read-only)

**Actions:**
- Save (PATCH request)
- Complete (POST to `/tasks/{id}/complete`)
- Delete (DELETE with confirmation)
- Cancel (close modal without saving)

---

## 3. Component Architecture

### Frontend Components (Proposed Structure)

```
src/
├── features/
│   ├── tasks/
│   │   ├── TaskBoard.tsx          # Kanban view container
│   │   ├── TaskList.tsx           # List view container
│   │   ├── TaskCard.tsx           # Individual task card (Kanban)
│   │   ├── TaskRow.tsx            # Individual task row (List)
│   │   ├── TaskDetailModal.tsx    # Full task editor
│   │   ├── TaskFilters.tsx        # Filter controls
│   │   ├── useTasksQuery.ts       # React Query hook for tasks
│   │   └── taskApi.ts             # API client functions
│   └── inbox/
│       ├── QuickCaptureBar.tsx    # Global capture input
│       ├── InboxFeed.tsx          # List of inbox items
│       ├── InboxItemCard.tsx      # Individual inbox item
│       ├── MaterializeModal.tsx   # Review & accept enriched draft
│       ├── useInboxQuery.ts       # React Query hook for inbox
│       └── inboxApi.ts            # API client functions
└── shared/
    ├── PriorityBadge.tsx          # Reusable priority indicator
    ├── StatusBadge.tsx            # Reusable status indicator
    └── DateDisplay.tsx            # Reusable date formatter
```

**State Management:**
- React Query for server state (tasks, inbox items)
- Local state for UI (modal open/close, filters)
- No global state library needed for Phase 7a

---

## 4. API Contracts

### 4.1 Existing Endpoints (Already Implemented)

#### Tasks API (`/api/v1/tasks`)

**GET /api/v1/tasks**
- Query params: `status` (optional), `limit` (default 100), `offset` (default 0)
- Response: `TaskListResponse` with `tasks[]`, `total`, `limit`, `offset`
- Status codes: 200, 422

**POST /api/v1/tasks**
- Body: `TaskCreate` (title, description, status, priority, due_date)
- Response: `TaskResponse`
- Status codes: 201, 422

**GET /api/v1/tasks/{task_id}**
- Response: `TaskResponse`
- Status codes: 200, 404

**PATCH /api/v1/tasks/{task_id}**
- Body: `TaskUpdate` (all fields optional)
- Response: `TaskResponse`
- Status codes: 200, 404, 422

**POST /api/v1/tasks/{task_id}/complete**
- Response: `TaskResponse`
- Status codes: 200, 404

**DELETE /api/v1/tasks/{task_id}**
- Response: 204 No Content
- Status codes: 204, 404

#### Inbox API (`/api/v1/inbox`)

**POST /api/v1/inbox/capture**
- Body: `InboxCaptureRequest` (text)
- Response: `InboxCaptureResponse` (capture_id, status)
- Status codes: 202, 400, 500

**POST /api/v1/inbox/{item_id}/enrich**
- Response: `InboxCaptureResponse`
- Status codes: 202, 500

### 4.2 Required New Endpoints

#### Inbox List Endpoint
**GET /api/v1/inbox**
- Query params: `status` (optional, multi-select), `limit`, `offset`
- Response:
```json
{
  "items": [
    {
      "id": "uuid",
      "text": "string",
      "source": "string",
      "status": "captured|enriching|enriched|materialized|failed",
      "task_draft_json": "string|null",
      "created_at": "datetime",
      "updated_at": "datetime"
    }
  ],
  "total": 42,
  "limit": 100,
  "offset": 0
}
```
- Status codes: 200, 422

#### Inbox Item Detail
**GET /api/v1/inbox/{item_id}**
- Response: Single inbox item object
- Status codes: 200, 404

#### Materialize Endpoint
**POST /api/v1/inbox/{item_id}/materialize**
- Body (optional overrides):
```json
{
  "title": "string (optional)",
  "description": "string (optional)",
  "priority": "low|medium|high|urgent (optional)",
  "due_date": "datetime (optional)"
}
```
- Response:
```json
{
  "task_id": "uuid",
  "inbox_item_id": "uuid",
  "status": "materialized"
}
```
- Status codes: 201, 404, 422
- Side effects:
  1. Creates new Task with `inbox_item_id` set
  2. Updates InboxItem status to `materialized`
  3. Returns created task ID

#### Batch Task Operations (Optional for Phase 7a, Nice-to-Have)
**POST /api/v1/tasks/batch/complete**
- Body: `{ "task_ids": ["uuid1", "uuid2", ...] }`
- Response: `{ "completed": 5, "failed": 0 }`
- Status codes: 200, 422

**DELETE /api/v1/tasks/batch**
- Body: `{ "task_ids": ["uuid1", "uuid2", ...] }`
- Response: `{ "deleted": 5, "failed": 0 }`
- Status codes: 200, 422

---

## 5. Integration Points

### 5.1 Inbox → Task Transition
**Flow:**
1. User captures text via Quick Capture Bar
2. POST `/api/v1/inbox/capture` creates InboxItem with status `captured`
3. Background agent (task-agent) polls for `captured` items
4. Agent calls POST `/api/v1/inbox/{item_id}/enrich` (or internal service method)
5. InboxService transitions status: `captured` → `enriching` → `enriched`
6. UI polls or receives update showing enriched draft
7. User reviews draft in MaterializeModal
8. User clicks "Accept" → POST `/api/v1/inbox/{item_id}/materialize`
9. Backend creates Task with `inbox_item_id` linkage
10. InboxItem status → `materialized`
11. UI refreshes Task Dashboard showing new task

**Data Linkage:**
- Task.inbox_item_id references InboxItem.id
- Enables audit trail: "This task came from inbox item X"
- UI can show "View original capture" link in Task Detail Modal

### 5.2 Calendar Integration
**Existing Capability:**
- Calendar week view already exists
- Tasks with `due_date` should appear as events

**Required Changes:**
- Calendar component should query `/api/v1/tasks?status=pending&status=in_progress`
- Filter tasks with non-null `due_date`
- Render as calendar events with task title and priority color
- Click event → open Task Detail Modal
- Drag-and-drop on calendar → PATCH `/api/v1/tasks/{id}` with new `due_date`

**Coordination:**
- Task Dashboard and Calendar should share the same React Query cache
- Mutations in one view should invalidate queries in the other

### 5.3 Task-Agent Integration
**Current State:**
- task-agent exists and handles inbox enrichment
- Runs as background process

**Phase 7a Requirements:**
- UI must reflect agent status changes (polling for now)
- Polling strategy:
  - Poll `/api/v1/inbox?status=enriching` every 5 seconds when Inbox Feed is open
  - Stop polling when no items in `enriching` status
  - Show spinner/progress indicator during enrichment

**Phase 7b (Future):**
- Replace polling with WebSocket push notifications
- Agent publishes status updates to WebSocket channel
- UI subscribes and updates in real-time

### 5.4 Domain Boundaries
**Tasks Domain:**
- Owns task lifecycle (create, update, complete, delete)
- Enforces business rules (e.g., auto-set `completed_at` on status change)
- No direct dependency on Inbox domain

**Inbox Domain:**
- Owns capture and enrichment lifecycle
- Can create tasks via TaskService during materialization
- Maintains linkage via `inbox_item_id` in Task

**API Layer:**
- Coordinates between domains
- Handles HTTP concerns (validation, serialization, error responses)
- Thin layer, delegates to domain services

---

## 6. Data Schemas

### 6.1 Task Model (Existing)
```python
@dataclass
class Task:
    id: str
    title: str
    description: Optional[str]
    status: TaskStatus  # pending, in_progress, completed, cancelled
    priority: TaskPriority  # low, medium, high, urgent
    due_date: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    inbox_item_id: Optional[str]  # Linkage to inbox
```

### 6.2 InboxItem Model (Existing)
```python
@dataclass
class InboxItem:
    id: str
    text: str
    source: str
    status: InboxItemStatus  # captured, enriching, enriched, materialized, failed
    task_draft_json: Optional[str]  # JSON string with enriched data
    created_at: datetime
    updated_at: datetime
```

### 6.3 Task Draft JSON Structure (Enriched Data)
```json
{
  "title": "Buy groceries",
  "description": "Weekly shopping including fruits and vegetables",
  "priority": "medium",
  "deadline_hint": "tomorrow",
  "tags": ["shopping", "weekly"]
}
```

**Notes:**
- `deadline_hint` is a string hint (e.g., "tomorrow", "next week", "2024-12-31")
- UI should parse and convert to actual `due_date` during materialization
- `tags` are informational for Phase 7a (not stored in Task model yet)

---

## 7. User Journeys (Detailed)

### Journey 1: Quick Capture → Enrichment → Materialization
1. User types "Call John about the meeting tomorrow" in Quick Capture Bar
2. User presses Enter
3. POST `/api/v1/inbox/capture` → InboxItem created with status `captured`
4. UI shows success toast: "Captured! AI is analyzing..."
5. Background task-agent picks up item
6. Agent calls enrichment logic → status transitions to `enriching`
7. LLM extracts: title="Call John about meeting", priority="medium", deadline_hint="tomorrow"
8. Status transitions to `enriched`, `task_draft_json` populated
9. UI polls and detects enriched item
10. Inbox Feed shows item with green "Ready to review" badge
11. User clicks item → MaterializeModal opens with draft preview
12. User reviews, optionally edits title/priority
13. User clicks "Accept & Create Task"
14. POST `/api/v1/inbox/{id}/materialize` with optional overrides
15. Backend creates Task with `due_date` = tomorrow, `inbox_item_id` = item.id
16. InboxItem status → `materialized`
17. UI refreshes Task Dashboard → new task appears in "Pending" column
18. UI closes MaterializeModal, shows success toast: "Task created!"

### Journey 2: Direct Task Creation (Bypass Inbox)
1. User clicks "New Task" button in Task Dashboard
2. Task Detail Modal opens in create mode
3. User fills in title, description, priority, due date
4. User clicks "Save"
5. POST `/api/v1/tasks` with payload
6. Backend creates Task (no `inbox_item_id`)
7. UI refreshes Task Dashboard → new task appears
8. Modal closes, success toast shown

### Journey 3: Kanban Workflow
1. User views Task Dashboard in Kanban mode
2. User drags task card from "Pending" to "In Progress"
3. UI optimistically updates card position
4. PATCH `/api/v1/tasks/{id}` with `status=in_progress`
5. Backend updates task, returns updated Task
6. UI confirms update (or rolls back on error)
7. User completes work, drags card to "Completed"
8. PATCH `/api/v1/tasks/{id}` with `status=completed`
9. Backend auto-sets `completed_at` timestamp
10. UI shows completed task in "Completed" column
11. After 2 seconds, card fades out (optional UX polish)

### Journey 4: Calendar Integration
1. User switches to Calendar view
2. Calendar queries `/api/v1/tasks?status=pending&status=in_progress`
3. Tasks with `due_date` render as calendar events
4. User drags event from Monday to Wednesday
5. UI optimistically updates event position
6. PATCH `/api/v1/tasks/{id}` with new `due_date`
7. Backend updates task
8. UI confirms update
9. User clicks event → Task Detail Modal opens
10. User edits task, saves → PATCH request
11. Calendar and Task Dashboard both reflect changes (shared cache)

---

## 8. Technical Considerations

### 8.1 Performance
- **Pagination:** Default limit=100 for task lists, support offset-based pagination
- **Caching:** React Query with 5-minute stale time for task lists
- **Optimistic Updates:** Use React Query mutations with optimistic UI updates for status changes
- **Debouncing:** Debounce search input (500ms) to avoid excessive API calls

### 8.2 Error Handling
- **Network Errors:** Show toast notification, allow retry
- **Validation Errors:** Display inline field errors in forms
- **404 Errors:** Redirect to Task Dashboard with error toast
- **500 Errors:** Show generic error message, log to console for debugging

### 8.3 Accessibility
- **Keyboard Navigation:** Full keyboard support for Kanban drag-and-drop (arrow keys + Enter)
- **Screen Readers:** Proper ARIA labels for status badges, priority indicators
- **Focus Management:** Trap focus in modals, restore focus on close
- **Color Contrast:** Ensure priority colors meet WCAG AA standards

### 8.4 Mobile Considerations (Phase 7a: Desktop-First)
- Responsive layout for tablet (768px+)
- Mobile-specific UI deferred to Phase 7b
- Kanban view may be challenging on mobile (consider List view as default)

---

## 9. Implementation Phases

### Phase 7a.1: Core Task UI (Week 1)
- Task Dashboard with List view
- Task Detail Modal (create, edit, delete)
- Basic filtering (status, priority)
- API integration for CRUD operations

### Phase 7a.2: Kanban View (Week 2)
- Kanban board layout
- Drag-and-drop status changes
- Visual polish (priority colors, due date warnings)

### Phase 7a.3: Inbox Integration (Week 3)
- Quick Capture Bar
- Inbox Feed with status indicators
- Materialize Modal
- Polling for enrichment status

### Phase 7a.4: Calendar Integration (Week 4)
- Task events in Calendar view
- Drag-and-drop due date changes
- Shared state between Task Dashboard and Calendar

### Phase 7a.5: Polish & Testing (Week 5)
- Error handling improvements
- Accessibility audit
- Performance optimization
- User acceptance testing

---

## 10. Success Metrics

**Functional Completeness:**
- [ ] User can capture raw text and see it in Inbox Feed
- [ ] User can review enriched drafts and create tasks
- [ ] User can view tasks in both Kanban and List modes
- [ ] User can edit task details in modal
- [ ] User can complete/delete tasks
- [ ] User can filter tasks by status and priority
- [ ] Tasks with due dates appear in Calendar view
- [ ] Calendar drag-and-drop updates task due dates

**Quality Metrics:**
- API response time < 200ms for list endpoints
- UI renders task list in < 100ms (for 100 tasks)
- Zero console errors in production build
- Accessibility score > 90 (Lighthouse)

**User Experience:**
- Capture-to-task flow takes < 30 seconds (including enrichment)
- Kanban drag-and-drop feels smooth (60fps)
- Modal open/close animations are polished
- Error messages are clear and actionable

---

## 11. Future Enhancements (Post-Phase 7a)

**Phase 7b: Real-Time Updates**
- WebSocket integration for live status updates
- Collaborative editing (if multi-user support added)
- Push notifications for overdue tasks

**Phase 7c: Advanced Features**
- Task dependencies and subtasks
- Recurring tasks
- Custom tags and labels
- Advanced search (full-text, date ranges, tags)
- Bulk operations (batch complete, batch delete)

**Phase 7d: Mobile Optimization**
- Mobile-first UI redesign
- Touch-optimized Kanban board
- Offline support with sync

---

## 12. Appendix: Backend Alignment Review

### Existing Capabilities (Confirmed)
✅ Task CRUD operations (TaskRepository, TaskService)
✅ Inbox capture and enrichment (InboxRepository, InboxService)
✅ Task-Inbox linkage via `inbox_item_id`
✅ Status transitions with business rules (auto-set `completed_at`)
✅ Priority and status enums
✅ API endpoints for tasks (all CRUD operations)
✅ API endpoint for inbox capture

### Missing Capabilities (To Be Implemented)
❌ GET `/api/v1/inbox` (list inbox items)
❌ GET `/api/v1/inbox/{item_id}` (get single inbox item)
❌ POST `/api/v1/inbox/{item_id}/materialize` (convert to task)
❌ Batch operations endpoints (optional for Phase 7a)

### Backend Work Required
1. Add `list_items` method to InboxRepository
2. Add `materialize_item` method to InboxService (creates Task, updates InboxItem)
3. Add GET `/api/v1/inbox` endpoint
4. Add GET `/api/v1/inbox/{item_id}` endpoint
5. Add POST `/api/v1/inbox/{item_id}/materialize` endpoint
6. Add InboxListResponse schema
7. Add MaterializeRequest/Response schemas

**Estimated Effort:** 1-2 days for backend implementation + testing
