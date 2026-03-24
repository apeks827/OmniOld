# Phase 2-3 Gap Analysis: Calendar Foundation & Web UI

**Date:** 2026-03-24  
**Status:** Implementation Complete, Integration Incomplete  
**Severity:** High - UI is non-functional despite backend readiness

---

## Executive Summary

Phase 2 (Calendar Foundation) and Phase 3 (Web UI) have been implemented with:
- ✅ Complete backend services (TaskService, CalendarSlotService)
- ✅ Full CRUD API endpoints for tasks and calendar slots
- ✅ Repository layer with proper data access
- ✅ Web UI templates with HTMX integration points
- ❌ **CRITICAL GAP:** UI partials return hardcoded mock data instead of real backend data
- ❌ **CRITICAL GAP:** Forms have no POST handlers or validation
- ❌ **CRITICAL GAP:** Buttons trigger HTMX calls but receive empty/mock responses
- ❌ **CRITICAL GAP:** No authentication - all endpoints use `placeholder_user_id`

**Root Cause:** Pages router (`opti/api/routers/pages.py`) returns empty templates without fetching data from services.

---

## Current State

### ✅ What Works

**Backend Services (Fully Implemented):**
- `TaskService` - create, get, list, update, delete, complete tasks
- `CalendarSlotService` - create, get, list, update, delete slots
- Status transition validation (tasks)
- Conflict detection (calendar slots)
- Parent task validation
- Time range validation

**API Endpoints (Fully Implemented):**
- `POST /api/v1/tasks/` - create task
- `GET /api/v1/tasks/` - list tasks (with status filter, pagination)
- `GET /api/v1/tasks/{task_id}` - get task
- `PATCH /api/v1/tasks/{task_id}` - update task
- `DELETE /api/v1/tasks/{task_id}` - delete task
- `POST /api/v1/tasks/{task_id}/complete` - complete task
- `POST /api/v1/calendar/slots` - create slot
- `GET /api/v1/calendar/slots` - list slots (with filters, pagination)
- `GET /api/v1/calendar/slots/{slot_id}` - get slot
- `PATCH /api/v1/calendar/slots/{slot_id}` - update slot
- `DELETE /api/v1/calendar/slots/{slot_id}` - delete slot

**Repository Layer (Fully Implemented):**
- `TaskRepository` - SQL operations, row mapping, JSON field handling
- `CalendarSlotRepository` - SQL operations, conflict detection queries

**UI Templates (Structure Complete):**
- Base layout with navigation
- Dashboard, Tasks, Calendar, Settings pages
- Partials for dynamic updates
- HTMX attributes configured

### ❌ What's Broken

**1. Partial Endpoints Return Mock Data**

All partial endpoints in `pages.py` return templates without context:

```python
@router.get("/partials/tasks", response_class=HTMLResponse)
async def tasks_partial(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="partials/tasks_list.html"
    )
    # ❌ No data fetched from TaskService
    # ❌ Template receives no context
```

**Impact:** 
- Dashboard shows hardcoded "12 Tasks Today, 8 Completed"
- Task list shows 5 sample tasks in a loop
- Calendar shows mock slots with fake times
- Stats never update

**2. Forms Have No Backend Integration**

Quick task form in `dashboard.html`:
```html
<input type="text" name="title" 
       hx-post="/api/v1/tasks/"
       hx-trigger="keyup[keyCode==13]">
```

**Problems:**
- ❌ POST to `/api/v1/tasks/` expects JSON, receives form data
- ❌ No CSRF protection
- ❌ No client-side validation
- ❌ No error handling/display
- ❌ Success response not rendered as HTML partial

**3. Buttons Have No Implementation**

Templates contain buttons that do nothing:
- Edit task button - no handler
- Delete task button - no handler
- Complete checkbox - no handler
- Filter buttons - no state management
- Sort dropdown - no backend call
- "Load More" - no pagination logic

**4. No Authentication**

All API endpoints use:
```python
user_id = "placeholder_user_id"  # In a real app, this would come from auth
```

**Impact:**
- All users see same data
- No user isolation
- Security risk if deployed

**5. Missing Service Initialization in Pages Router**

`pages.py` doesn't import or use:
- `TaskService`
- `CalendarSlotService`
- `get_db` dependency
- `get_current_user_id` dependency

---

## Gap Analysis by Feature

### Tasks CRUD

| Feature | Backend | API | UI Template | Integration | Status |
|---------|---------|-----|-------------|-------------|--------|
| Create task | ✅ | ✅ | ✅ | ❌ | **Broken** |
| List tasks | ✅ | ✅ | ✅ | ❌ | **Broken** |
| Get task | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Update task | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Delete task | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Complete task | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Filter by status | ✅ | ✅ | ✅ | ❌ | **Broken** |
| Sort tasks | ⚠️ | ⚠️ | ✅ | ❌ | **Missing** |
| Pagination | ✅ | ✅ | ✅ | ❌ | **Broken** |

### Calendar Slots CRUD

| Feature | Backend | API | UI Template | Integration | Status |
|---------|---------|-----|-------------|-------------|--------|
| Create slot | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| List slots | ✅ | ✅ | ✅ | ❌ | **Broken** |
| Get slot | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Update slot | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Delete slot | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Conflict detection | ✅ | ✅ | ❌ | ❌ | **Missing** |
| Time range filter | ✅ | ✅ | ⚠️ | ❌ | **Missing** |
| Drag & drop | ❌ | ❌ | ⚠️ | ❌ | **Missing** |

### Dashboard

| Feature | Backend | API | UI Template | Integration | Status |
|---------|---------|-----|-------------|-------------|--------|
| Stats cards | ✅ | ⚠️ | ✅ | ❌ | **Broken** |
| Quick capture | ✅ | ✅ | ✅ | ❌ | **Broken** |
| Recent tasks | ✅ | ✅ | ✅ | ❌ | **Broken** |
| Upcoming slots | ✅ | ✅ | ✅ | ❌ | **Broken** |

---

## Priority List

### 🔴 Critical (Must Fix First)

**P0: Connect partials to backend services**
- Modify `pages.py` to inject database and services
- Fetch real data in each partial endpoint
- Pass data as template context
- **Estimated effort:** 4-6 hours

**P1: Fix form submission**
- Create form-to-JSON adapter or accept form data in API
- Add error handling and display
- Return HTML partials on success
- **Estimated effort:** 3-4 hours

**P2: Implement task actions**
- Complete checkbox → POST to `/api/v1/tasks/{id}/complete`
- Delete button → DELETE to `/api/v1/tasks/{id}`
- Edit button → Load edit form modal
- **Estimated effort:** 2-3 hours

### 🟡 High Priority

**P3: Add authentication**
- Implement session-based auth or JWT
- Replace `placeholder_user_id` with real user context
- Add login/logout UI
- **Estimated effort:** 6-8 hours

**P4: Implement filters and sorting**
- Wire filter buttons to API query params
- Add sort parameter to list endpoints
- Persist filter state in URL or session
- **Estimated effort:** 2-3 hours

**P5: Add pagination**
- Implement "Load More" button
- Track offset in UI state
- Append new items to list
- **Estimated effort:** 2 hours

### 🟢 Medium Priority

**P6: Calendar slot creation**
- Add "New Slot" button and form
- Implement time picker
- Show conflict warnings
- **Estimated effort:** 4-5 hours

**P7: Task edit modal**
- Create edit form partial
- Pre-populate with existing data
- Handle PATCH submission
- **Estimated effort:** 3-4 hours

**P8: Dashboard stats calculation**
- Add stats aggregation queries to repository
- Create dedicated stats endpoint
- Update dashboard partial
- **Estimated effort:** 2-3 hours

### 🔵 Nice-to-Have

**P9: Drag & drop calendar**
- Add JavaScript for drag events
- Update slot times on drop
- Show visual feedback
- **Estimated effort:** 6-8 hours

**P10: Real-time updates**
- Add WebSocket support
- Push updates to connected clients
- Update UI without refresh
- **Estimated effort:** 8-10 hours

---

## Implementation Plan

### Phase 3.1: Core Integration (Week 1)

**Day 1-2: Connect Partials to Backend**
1. Update `pages.py` to use dependency injection
2. Fetch data in each partial endpoint:
   - `/partials/tasks` → call `task_service.list_tasks()`
   - `/partials/dashboard-stats` → aggregate task counts
   - `/partials/dashboard-slots` → call `calendar_service.list_slots()`
3. Pass data to templates as context
4. Update templates to render real data

**Day 3: Fix Form Submission**
1. Create `/api/v1/tasks/create-from-form` endpoint that accepts form data
2. Add error handling and return HTML error partial
3. On success, return task item HTML partial
4. Update quick capture form to use new endpoint

**Day 4-5: Implement Task Actions**
1. Add complete checkbox handler
2. Add delete button handler with confirmation
3. Add edit button that loads edit form
4. Test all CRUD operations end-to-end

### Phase 3.2: Filters & Auth (Week 2)

**Day 1-2: Filters and Sorting**
1. Wire filter buttons to update URL params
2. Read params in partial endpoints
3. Pass to service layer
4. Add sort options to list endpoints

**Day 3-5: Authentication**
1. Choose auth strategy (session vs JWT)
2. Implement login/logout endpoints
3. Add middleware to extract user_id
4. Update all endpoints to use real user_id
5. Add login page and protect routes

### Phase 3.3: Calendar & Polish (Week 3)

**Day 1-2: Calendar Slot Management**
1. Add "New Slot" button and form
2. Implement slot creation with conflict check
3. Add edit/delete for slots
4. Show conflict warnings in UI

**Day 3-4: Task Edit & Stats**
1. Create task edit modal
2. Implement PATCH handler
3. Add stats aggregation queries
4. Update dashboard stats partial

**Day 5: Testing & Bug Fixes**
1. End-to-end testing of all features
2. Fix edge cases
3. Add loading states
4. Improve error messages

---

## Estimated Total Effort

- **Critical (P0-P2):** 9-13 hours
- **High Priority (P3-P5):** 10-13 hours
- **Medium Priority (P6-P8):** 9-12 hours
- **Nice-to-Have (P9-P10):** 14-18 hours

**Total for functional MVP (P0-P5):** 19-26 hours (~3-4 days)  
**Total for complete Phase 3 (P0-P8):** 28-38 hours (~5-6 days)

---

## Technical Debt Notes

1. **No validation on frontend** - All validation is backend-only
2. **No loading states** - Users don't see feedback during requests
3. **No optimistic updates** - UI waits for server response
4. **No error recovery** - Failed requests just disappear
5. **Hardcoded colors** - No theme system beyond dark/light toggle
6. **No accessibility audit** - ARIA labels, keyboard nav not tested
7. **No mobile optimization** - Responsive but not touch-optimized
8. **No tests** - No unit, integration, or E2E tests for UI

---

## Recommendations

1. **Start with P0** - Without backend integration, nothing else matters
2. **Skip P9-P10 for now** - Drag & drop and real-time are nice but not essential
3. **Consider auth strategy early** - Affects all subsequent work
4. **Add tests incrementally** - Don't wait until the end
5. **Document API contracts** - Frontend devs need clear specs
6. **Use feature flags** - Deploy incomplete features behind flags

---

## Next Steps

1. Review this document with team
2. Confirm priority order
3. Assign P0 tasks to developer
4. Set up daily check-ins during Phase 3.1
5. Plan demo after Week 1 (core integration complete)
