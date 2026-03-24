# RESET_BLUEPRINT

## 1. Reset Principles

- One backend, one frontend, one SQLite database.
- No hybrid HTMX/Vue surface. Vue only.
- No mock pages in main flow.
- File structure must reflect product structure, not experiments.
- Build thin vertical slices: data model → service → API → frontend store → page.
- Each layer must be testable before the next one grows.
- Prefer fewer files with clear ownership over many speculative abstractions.

---

## 2. Target Architecture

### Backend
- Runtime: FastAPI
- Database: SQLite + aiosqlite
- Layers:
  - `core/` for config, db, logging, errors
  - `domains/` for business modules
  - `api/` for HTTP schemas and routers
- Keep monolithic.
- No server-rendered UI.
- JSON API only.

### Frontend
- Runtime: Vue 3 + TypeScript + Vite
- State: Pinia
- Routing: Vue Router
- Styling: Tailwind only
- Single app shell and one visual system

---

## 3. Target File Tree

```text
opti/
├── README.md
├── pyproject.toml
├── .env.example
├── config.toml.example
├── docs/
│   ├── RESET_BLUEPRINT.md
│   ├── API_CONTRACTS.md
│   └── MVP_SCOPE.md
├── opti/
│   ├── __init__.py
│   ├── app.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── errors.py
│   │   ├── logging.py
│   │   └── lifecycle.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py
│   │   ├── router.py
│   │   ├── health.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── tasks.py
│   │       ├── calendar.py
│   │       └── settings.py
│   ├── domains/
│   │   ├── __init__.py
│   │   ├── tasks/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── service.py
│   │   │   └── schemas.py
│   │   ├── calendar/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── repository.py
│   │   │   ├── service.py
│   │   │   └── schemas.py
│   │   └── settings/
│   │       ├── __init__.py
│   │       ├── models.py
│   │       ├── repository.py
│   │       ├── service.py
│   │       └── schemas.py
│   └── db/
│       ├── __init__.py
│       └── migrations/
│           ├── 0001_core.sql
│           ├── 0002_calendar.sql
│           └── 0003_settings.sql
├── tests/
│   ├── conftest.py
│   ├── integration/
│   │   ├── test_tasks_api.py
│   │   ├── test_calendar_api.py
│   │   └── test_settings_api.py
│   └── unit/
│       ├── test_tasks_service.py
│       ├── test_calendar_service.py
│       └── test_settings_service.py
└── opti-frontend/
    ├── package.json
    ├── vite.config.ts
    ├── index.html
    ├── src/
    │   ├── main.ts
    │   ├── App.vue
    │   ├── style.css
    │   ├── router/
    │   │   └── index.ts
    │   ├── api/
    │   │   ├── client.ts
    │   │   ├── tasks.ts
    │   │   ├── calendar.ts
    │   │   └── settings.ts
    │   ├── stores/
    │   │   ├── tasks.ts
    │   │   ├── calendar.ts
    │   │   ├── settings.ts
    │   │   └── ui.ts
    │   ├── types/
    │   │   ├── task.ts
    │   │   ├── calendar.ts
    │   │   └── settings.ts
    │   ├── shell/
    │   │   ├── AppShell.vue
    │   │   ├── SidebarNav.vue
    │   │   └── TopBar.vue
    │   ├── ui/
    │   │   ├── BaseButton.vue
    │   │   ├── BaseInput.vue
    │   │   ├── BaseSelect.vue
    │   │   ├── BasePanel.vue
    │   │   └── EmptyState.vue
    │   ├── features/
    │   │   ├── tasks/
    │   │   │   ├── TaskList.vue
    │   │   │   ├── TaskRow.vue
    │   │   │   ├── TaskEditor.vue
    │   │   │   ├── TaskToolbar.vue
    │   │   │   └── TaskQuickCapture.vue
    │   │   ├── calendar/
    │   │   │   ├── CalendarBoard.vue
    │   │   │   ├── CalendarSlotCard.vue
    │   │   │   └── CalendarToolbar.vue
    │   │   └── settings/
    │   │       ├── SettingsForm.vue
    │   │       └── SettingsSection.vue
    │   └── pages/
    │       ├── DashboardPage.vue
    │       ├── TasksPage.vue
    │       ├── CalendarPage.vue
    │       └── SettingsPage.vue
    └── README.md
```

---

## 4. What Each Layer Owns

### Backend core
- `app.py`: app factory + middleware + router mounting
- `core/db.py`: database lifecycle + migrations + connection helpers
- `core/config.py`: settings loading
- `core/errors.py`: app error types

### Backend domains
- `models.py`: internal data models
- `repository.py`: SQL only
- `service.py`: business rules only
- `schemas.py`: input/output helpers used by API

### Backend API
- `api/v1/*.py`: request validation + response mapping + dependency wiring
- no domain logic in routers

### Frontend
- `api/*.ts`: HTTP calls only
- `stores/*.ts`: fetch/mutate/cache/filter state
- `features/*`: reusable product widgets
- `pages/*`: page composition only
- `ui/*`: shared primitives only

---

## 5. MVP API Surface

### Health
- `GET /health`

### Tasks
- `GET /api/v1/tasks`
- `POST /api/v1/tasks`
- `GET /api/v1/tasks/{task_id}`
- `PATCH /api/v1/tasks/{task_id}`
- `POST /api/v1/tasks/{task_id}/complete`
- `DELETE /api/v1/tasks/{task_id}`

### Calendar
- `GET /api/v1/calendar/slots`
- `POST /api/v1/calendar/slots`
- `PATCH /api/v1/calendar/slots/{slot_id}`
- `DELETE /api/v1/calendar/slots/{slot_id}`

### Settings
- `GET /api/v1/settings`
- `PUT /api/v1/settings`

Rules:
- consistent JSON responses
- no HTML endpoints
- no placeholder partial routes

---

## 6. Frontend Route Structure

- `/` → DashboardPage
- `/tasks` → TasksPage
- `/calendar` → CalendarPage
- `/settings` → SettingsPage

Dashboard is a composition page, not a separate backend surface.

---

## 7. State Model / Data Flow

### Tasks flow
API client → Pinia task store → feature components → page

Task store owns:
- task list
- selected task id
- filter state
- sort state
- loading/error state

### Calendar flow
API client → Pinia calendar store → calendar features → page

### Settings flow
API client → Pinia settings store → form → page

---

## 8. Keep From Current Codebase

Keep if clean enough after review:
- dependency list in `pyproject.toml`
- SQLite-first posture
- migration idea and existing schema concepts
- task/calendar domain intent
- Vue/Vite/Pinia baseline setup
- CORS setup pattern

Potentially reuse snippets, not file structure.

---

## 9. Delete / Replace Completely

Replace completely:
- HTMX/UI router remnants
- mixed UI delivery approach
- current ad-hoc frontend visual structure
- speculative docs tied to broken implementation phases
- any endpoint that exists only to support old server-rendered UI
- experimental or duplicate files in current frontend structure

Delete generated noise from repo:
- caches
- `dist/`
- `node_modules/`
- temporary reports not needed for rebuild

---

## 10. Implementation Order

### Layer 0: Freeze + cleanup
- branch or tag current state
- remove generated artifacts from repo
- delete old server-rendered UI paths

### Layer 1: Backend foundation
- app factory
- core config/db/errors
- migration system
- health endpoint

### Layer 2: Tasks vertical slice
- task schema
- task service/repository
- tasks API
- tests
- frontend tasks API/store/page

### Layer 3: Dashboard vertical slice
- dashboard uses tasks store only
- quick capture
- stats
- recent tasks

### Layer 4: Calendar vertical slice
- calendar schema
- calendar API
- calendar store/page

### Layer 5: Settings vertical slice
- settings persistence
- settings API
- settings page

### Layer 6: polish
- design consistency
- empty states
- error states
- keyboard/basic UX cleanup

### Layer 7: optional AI layer return
- suggestions/agents only after core app is stable again

---

## 11. Acceptance Criteria Per Layer

### Backend foundation
- app boots cleanly
- migrations apply on clean DB
- tests can run on temp DB

### Tasks slice
- create/list/update/complete/delete all work
- API tests green
- Vue `/tasks` works end-to-end

### Dashboard slice
- quick capture works
- stats accurate
- recent tasks update reactively

### Calendar slice
- slot CRUD works
- calendar page reflects real data

### Settings slice
- values load/save correctly
- frontend form persists changes

### Final MVP
- one backend
- one Vue frontend
- no broken mock controls
- no duplicate UI paths
- repo structure readable by file tree alone

---

## 12. Recommended First Rewrite Move

Do not start by deleting everything at once.

Start with:
1. freeze current state
2. create new backend skeleton in-place
3. create new Vue file map in-place
4. rebuild Tasks slice first
5. only then remove obsolete files

This keeps the reset controlled instead of chaotic.
