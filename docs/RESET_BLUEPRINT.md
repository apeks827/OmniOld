# RESET_BLUEPRINT

## 1. Reset Principles

- One backend, one frontend, one SQLite database.
- No hybrid HTMX/Vue surface. Vue only.
- No mock pages in main flow.
- File structure must reflect product structure, not experiments.
- Build thin vertical slices: schema/model → repository → service → API → frontend API client → store → page.
- Each layer must be testable before the next one grows.
- Prefer fewer files with clear ownership over many speculative abstractions.
- Optimize for code generation clarity: one obvious place to add new behavior.

---

## 2. Non-Negotiable Architecture Rules

This reset must be opinionated. The goal is not flexibility. The goal is clarity.

### One way to do each thing

- **Router = HTTP only**
  - Parse request
  - Validate input
  - Call service
  - Map result to response
  - Convert domain/application errors into HTTP responses
  - No business rules in routers
  - No SQL in routers

- **Service = business rules only**
  - Enforce use-case rules
  - Coordinate repository calls
  - Raise structured application/domain errors
  - No raw SQL in services
  - No HTTP request/response objects in services

- **Repository = SQL only**
  - Execute SQL
  - Map rows to domain models
  - No business rules in repositories
  - No HTTP concerns in repositories

- **Schemas = data shapes only**
  - Request DTOs
  - Response DTOs
  - Internal typed payloads when needed
  - No SQL
  - No business rules
  - No side effects

- **Store = client state only**
  - Fetch and mutate via frontend API client
  - Hold loading/error/data state
  - No direct fetch calls from pages
  - No routing logic mixed into store actions unless truly page-global

- **Page = composition only**
  - Compose stores and feature components
  - Own page layout
  - No direct HTTP calls
  - No business rules beyond local UI behavior

### No premature abstractions

Do **not** introduce any of the following in the reset:

- generic repository
- base service
- shared CRUD engine
- universal form framework
- plugin architecture
- abstract resource controller
- meta-driven page generator
- auto-registration magic for domains

If two domains look similar, duplication is acceptable until the similarity proves durable.

### Allowed dependency direction

- router → service
- service → repository
- repository → SQLite
- frontend API client → backend HTTP
- store → frontend API client
- page → store + feature components
- feature component → props/events/store usage approved by page

Not allowed:

- router → repository directly
- page → HTTP directly
- store → raw `fetch` scattered outside API client
- repository → service
- service → router

---

## 3. Target Architecture

### Backend
- Runtime: FastAPI
- Database: SQLite + aiosqlite
- Layers:
  - `core/` for config, db, logging, errors
  - `domains/` for business modules
  - `api/` for HTTP routers and HTTP-facing schemas
  - `db/` for migrations and migration runner
- Keep monolithic.
- No server-rendered UI.
- JSON API only.

### Frontend
- Runtime: Vue 3 + TypeScript + Vite
- State: Pinia
- Routing: Vue Router
- Styling: Tailwind only
- Single app shell and one visual system
- Start with larger, clearer components. Split only when real complexity appears.

---

## 4. Target File Tree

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
│   │   ├── error_schemas.py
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
│   │   │   ├── schemas.py
│   │   │   ├── repository.py
│   │   │   └── service.py
│   │   ├── calendar/
│   │   │   ├── __init__.py
│   │   │   ├── models.py
│   │   │   ├── schemas.py
│   │   │   ├── repository.py
│   │   │   └── service.py
│   │   └── settings/
│   │       ├── __init__.py
│   │       ├── models.py
│   │       ├── schemas.py
│   │       ├── repository.py
│   │       └── service.py
│   └── db/
│       ├── __init__.py
│       ├── migrate.py
│       └── migrations/
│           ├── 0001_core.sql
│           ├── 0002_tasks.sql
│           ├── 0003_calendar.sql
│           └── 0004_settings.sql
├── tests/
│   ├── conftest.py
│   ├── integration/
│   │   ├── test_health_api.py
│   │   ├── test_tasks_api.py
│   │   ├── test_calendar_api.py
│   │   └── test_settings_api.py
│   └── unit/
│       ├── test_migrations.py
│       ├── test_task_service.py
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
    │   │   ├── api.ts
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
    │   │   ├── BasePanel.vue
    │   │   └── EmptyState.vue
    │   ├── features/
    │   │   ├── tasks/
    │   │   │   ├── TaskList.vue
    │   │   │   └── TaskEditor.vue
    │   │   ├── calendar/
    │   │   │   ├── CalendarView.vue
    │   │   │   └── CalendarEditor.vue
    │   │   └── settings/
    │   │       └── SettingsForm.vue
    │   └── pages/
    │       ├── DashboardPage.vue
    │       ├── TasksPage.vue
    │       ├── CalendarPage.vue
    │       └── SettingsPage.vue
    └── README.md
```

### Frontend component rule

Start with the minimum useful component set.

Good:
- `TaskList.vue`
- `TaskEditor.vue`
- `CalendarView.vue`
- `CalendarEditor.vue`
- `SettingsForm.vue`

Avoid up front:
- `TaskRow.vue`
- `TaskToolbar.vue`
- `TaskQuickCapture.vue`
- `CalendarSlotCard.vue`
- `SettingsSection.vue`

Split components only when one file becomes genuinely hard to read, hard to test, or supports a clearly reusable sub-flow.

---

## 5. What Each Layer Owns

### Backend core
- `app.py`: app factory + middleware + router mounting
- `core/db.py`: connection lifecycle helpers
- `core/config.py`: settings loading
- `core/errors.py`: shared application/domain error classes
- `db/migrate.py`: migration runner
- `db/migrations/*.sql`: ordered schema changes

### Backend domains
- `models.py`: internal models returned by repository/service
- `schemas.py`: typed input/output shapes for domain operations
- `repository.py`: SQL statements and row mapping only
- `service.py`: business rules and use-case orchestration only

### Backend API
- `api/v1/*.py`: request validation + response mapping + dependency wiring
- `api/error_schemas.py`: public error response schema
- no domain logic in routers
- no SQL in routers

### Frontend
- `api/*.ts`: HTTP calls only
- `stores/*.ts`: fetch/mutate/cache/filter state only
- `features/*`: concrete UI for a domain flow
- `pages/*`: page composition only
- `ui/*`: shared primitives only

---

## 6. Error Handling Contract

There must be exactly one error shape across domain, API, and frontend state.

### Canonical error JSON

```json
{
  "code": "task_not_found",
  "message": "Task not found",
  "details": {
    "task_id": "123"
  }
}
```

### Rules

- `code`: stable machine-readable identifier
- `message`: human-readable summary
- `details`: optional structured context for logs/UI/debugging
- No raw Python tracebacks in API responses
- No HTML error pages
- No multiple competing error formats

### Flow

- Service raises application/domain error with `code`, `message`, `details`
- Router converts that error into HTTP status + the same JSON body
- Frontend API client parses the same JSON shape
- Pinia stores keep the same typed error object in state
- Pages/components render user-facing error states from store data

### Minimum status mapping

- validation error → `400`
- not found → `404`
- conflict/business rule violation → `409`
- unexpected server error → `500`

### Frontend typing

Create one shared frontend type:

```ts
type ApiError = {
  code: string
  message: string
  details?: Record<string, unknown>
}
```

Stores should use one predictable pattern:
- `loading: boolean`
- `error: ApiError | null`
- `items` or `entity` state

---

## 7. Migration System Is Mandatory Foundation

Migrations are not optional cleanup work. They are part of the first working foundation.

### Required structure

- `opti/db/migrate.py`
- `opti/db/migrations/0001_core.sql`
- `opti/db/migrations/0002_tasks.sql`
- `opti/db/migrations/0003_calendar.sql`
- `opti/db/migrations/0004_settings.sql`

### Migration runner pattern

The application must have one explicit migration runner.

Responsibilities:
- open SQLite connection
- ensure a `schema_migrations` table exists
- scan `opti/db/migrations/*.sql` in sorted order
- apply only unapplied migrations
- record applied version + timestamp
- fail fast on invalid SQL
- never silently skip missing migration files

### Operational rule

- app startup may call `run_migrations()` during lifecycle startup for local/dev simplicity
- tests must be able to run migrations against a temp database
- schema changes happen by new SQL migration files, not by editing old applied files

### `0001_core.sql` should create at least

- `schema_migrations`
- base tables needed for tasks/dashboard bootstrap if shared
- indexes required for first working slice

---

## 8. MVP API Surface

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
- JSON only
- consistent success responses per endpoint
- single error JSON format for all failures
- no HTML endpoints
- no placeholder partial routes

---

## 9. Frontend Route Structure

- `/` → DashboardPage
- `/tasks` → TasksPage
- `/calendar` → CalendarPage
- `/settings` → SettingsPage

Dashboard is a composition page, not a separate backend surface.

---

## 10. State Model / Data Flow

### Tasks flow
frontend API client → Pinia tasks store → `TaskList` / `TaskEditor` → `TasksPage`

Task store owns:
- task list
- selected task id
- filter state
- sort state
- loading state
- error state using shared `ApiError`

### Calendar flow
frontend API client → Pinia calendar store → `CalendarView` / `CalendarEditor` → `CalendarPage`

### Settings flow
frontend API client → Pinia settings store → `SettingsForm` → `SettingsPage`

### Dashboard flow
existing stores only → `DashboardPage`

Dashboard should reuse task/calendar data already owned by stores. Do not create a special dashboard backend unless a real need appears.

---

## 11. AI-Friendly Coding Conventions

These conventions exist to make the codebase predictable for both humans and AI.

### File size and shape

- Prefer files under ~200 lines when practical.
- Vue page/component files may grow to ~250 lines before splitting.
- Split files only when there is a clear boundary, not to satisfy abstract purity.
- One file should answer one obvious question.

### Naming

- Use explicit names: `TaskService`, `TaskRepository`, `TaskListResponse`, `update_task()`.
- Avoid vague names like `utils.py`, `helpers.ts`, `manager.py`, `common.ts` unless the content is truly cohesive and specific.
- SQL migration files must be sequential and descriptive only by number/domain, not by jokes or temporary labels.

### Imports

- Use direct imports.
- No wildcard imports.
- Avoid deep barrel-export magic.
- A reader should be able to find the source of a symbol quickly.

### Type safety

- Type all public Python function signatures.
- Type all store state and API responses in TypeScript.
- Avoid `Any` unless at a strict external boundary.
- Convert untyped external data into typed schemas immediately.

### No magic

- No hidden side effects on import.
- No implicit registration systems.
- No decorator-heavy meta architecture for core CRUD flows.
- No dynamic module discovery for domains.
- No behavior controlled by unexplained string constants spread across files.

### No implicit behavior

- If a function writes to the DB, its name should make that obvious.
- If a store action loads data, the action should be explicitly named for that load.
- If a router returns a non-standard status code, that mapping must be visible in the router.
- Default values and fallback behavior must live in one obvious place.

### Reuse rule

- First implementation: write the straightforward version.
- Second similar implementation: compare carefully.
- Third proven repetition: extract a small shared helper if it reduces confusion.

The reset should prefer duplication over premature frameworks.

---

## 12. Keep From Current Codebase

Keep if clean enough after review:
- dependency list in `pyproject.toml`
- SQLite-first posture
- migration idea and existing schema concepts
- task/calendar domain intent
- Vue/Vite/Pinia baseline setup
- CORS setup pattern

Potentially reuse snippets, not file structure.

---

## 13. Delete / Replace Completely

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

## 14. Implementation Order

### Layer 0: Freeze + cleanup plan
- branch or tag current state
- identify obsolete server-rendered UI paths
- identify generated artifacts to remove
- do not start with blind mass deletion

### Layer 1: Core foundation
- app factory
- core config/db/errors/logging
- migration runner in `opti/db/migrate.py`
- `schema_migrations` table via `0001_core.sql`
- health endpoint
- shared error classes and API error schema

### Layer 2: Tasks backend vertical slice
- `0002_tasks.sql`
- task models/schemas
- task repository
- task service
- tasks API router
- unit + integration tests

### Layer 3: Tasks frontend vertical slice
- typed tasks API client
- tasks store with shared `ApiError`
- `TasksPage.vue`
- `TaskList.vue`
- `TaskEditor.vue`
- end-to-end manual verification for `/tasks`

### Layer 4: Dashboard composition
- reuse tasks store only at first
- recent tasks
- quick add if it fits cleanly inside existing task UI/state
- basic stats derived from existing store data

### Layer 5: Calendar slice
- `0003_calendar.sql`
- calendar models/schemas/repository/service
- calendar API router
- calendar store
- `CalendarPage.vue`
- `CalendarView.vue`
- `CalendarEditor.vue`
- tests

### Layer 6: Settings slice
- `0004_settings.sql`
- settings models/schemas/repository/service
- settings API router
- settings store
- `SettingsPage.vue`
- `SettingsForm.vue`
- tests

### Layer 7: UX polish
- design consistency
- empty states
- loading states
- error states using shared error contract
- keyboard/basic UX cleanup

### Layer 8: optional AI layer return
- suggestions/agents only after core app is stable again
- no AI features before CRUD, migrations, and error handling are solid

---

## 15. Acceptance Criteria Per Layer

### Core foundation
- app boots cleanly
- migrations apply on clean DB
- rerunning migrations is safe
- tests can run on temp DB
- shared error format is returned by API

### Tasks slice
- create/list/update/complete/delete all work
- API tests green
- Vue `/tasks` works end-to-end
- store exposes predictable loading/error/data state

### Dashboard slice
- page reuses existing store data
- recent tasks update reactively
- no dashboard-specific backend hacks

### Calendar slice
- slot CRUD works
- calendar page reflects real data
- shared error handling pattern reused unchanged

### Settings slice
- values load/save correctly
- frontend form persists changes
- no separate settings-specific framework appears

### Final MVP
- one backend
- one Vue frontend
- one migration system
- one error format
- no broken mock controls
- no duplicate UI paths
- repo structure readable by file tree alone
- a new feature has one obvious place to be added

---

## 16. Recommended First Rewrite Move

Do not start by deleting everything at once.

Start with:
1. freeze current state
2. create the new backend skeleton in place
3. add the migration runner and first SQL migration immediately
4. add shared error contract immediately
5. rebuild Tasks slice first
6. create the simplified Vue file map in place
7. only then remove obsolete files

This keeps the reset controlled, testable, and AI-friendly instead of chaotic.

---

## 17. Final Rule of Thumb

If a future contributor or coding agent asks, “Where should this go?” the blueprint should make the answer obvious.

- new HTTP behavior → router
- new business rule → service
- new query → repository
- new payload shape → schema
- new client state → store
- new page layout/composition → page

If the answer is not obvious, the structure is still too clever.