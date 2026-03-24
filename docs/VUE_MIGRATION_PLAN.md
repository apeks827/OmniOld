# Vue 3 Migration Plan for Opti

## 1. Architecture Overview

**Frontend Stack:**
- Vue 3 (Composition API)
- Vite (build tool + dev server)
- TypeScript (strict mode)
- Tailwind CSS (existing styles preserved)
- Pinia (state management)
- Vue Router (routing)
- Axios (HTTP client)

**Backend Stack (unchanged):**
- FastAPI
- SQLite
- Existing domain layer (tasks, calendar, suggestions)

**Communication:**
- REST API over HTTP
- JSON request/response format
- Axios instance with interceptors for error handling
- Base URL: `http://localhost:8000/api/v1`

**Key Principles:**
- Backend stays unchanged (FastAPI + SQLite)
- Frontend becomes a pure SPA
- Clean separation: UI logic in Vue, business logic in FastAPI
- Type-safe contracts via TypeScript interfaces matching Pydantic schemas

---

## 2. Project Structure

```
opti-frontend/
├── public/                 # Static assets (favicon, etc)
├── src/
│   ├── api/               # API client layer
│   │   ├── client.ts      # Axios instance + interceptors
│   │   ├── tasks.ts       # Task endpoints
│   │   ├── calendar.ts    # Calendar endpoints
│   │   └── suggestions.ts # Suggestion endpoints
│   ├── assets/            # Images, fonts, global CSS
│   │   └── main.css       # Tailwind imports
│   ├── components/        # Reusable components
│   │   ├── tasks/
│   │   │   ├── TaskList.vue
│   │   │   ├── TaskItem.vue
│   │   │   ├── TaskForm.vue
│   │   │   └── TaskEditModal.vue
│   │   ├── calendar/
│   │   │   ├── CalendarGrid.vue
│   │   │   ├── CalendarSlot.vue
│   │   │   ├── CalendarControls.vue
│   │   │   └── SlotEditModal.vue
│   │   ├── dashboard/
│   │   │   ├── DashboardStats.vue
│   │   │   ├── QuickCapture.vue
│   │   │   └── RecentActivity.vue
│   │   └── shared/
│   │       ├── AppHeader.vue
│   │       ├── AppNav.vue
│   │       ├── LoadingSpinner.vue
│   │       ├── ErrorAlert.vue
│   │       └── ConfirmDialog.vue
│   ├── router/
│   │   └── index.ts       # Route definitions
│   ├── stores/            # Pinia stores
│   │   ├── tasks.ts       # Task state + actions
│   │   ├── calendar.ts    # Calendar state + actions
│   │   ├── auth.ts        # Auth state (placeholder)
│   │   └── ui.ts          # UI state (modals, theme, loading)
│   ├── types/             # TypeScript type definitions
│   │   ├── task.ts        # Task types
│   │   ├── calendar.ts    # Calendar types
│   │   ├── api.ts         # API response types
│   │   └── common.ts      # Shared types
│   ├── views/             # Page-level components
│   │   ├── DashboardView.vue
│   │   ├── TasksView.vue
│   │   ├── CalendarView.vue
│   │   └── SettingsView.vue
│   ├── App.vue            # Root component
│   └── main.ts            # App entry point
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
└── .env.development       # Dev environment vars
```

---

## 3. Component Architecture

### Component Hierarchy

```
App.vue
├── AppHeader (shared)
├── AppNav (shared)
└── <router-view>
    ├── DashboardView
    │   ├── DashboardStats
    │   ├── QuickCapture
    │   └── RecentActivity
    ├── TasksView
    │   ├── TaskList
    │   │   └── TaskItem (multiple)
    │   ├── TaskForm
    │   └── TaskEditModal (conditional)
    ├── CalendarView
    │   ├── CalendarControls
    │   ├── CalendarGrid
    │   │   └── CalendarSlot (multiple)
    │   └── SlotEditModal (conditional)
    └── SettingsView
        └── SettingsSection (multiple)
```

### Key Components

**Tasks Domain:**
- `TaskList.vue` - List container with filters/sorting
- `TaskItem.vue` - Single task row (title, status, priority, actions)
- `TaskForm.vue` - Create new task form
- `TaskEditModal.vue` - Edit existing task modal

**Calendar Domain:**
- `CalendarGrid.vue` - Week/day view grid
- `CalendarSlot.vue` - Single time slot (start/end, type, status)
- `CalendarControls.vue` - Date navigation, view switcher
- `SlotEditModal.vue` - Edit/create slot modal

**Dashboard:**
- `DashboardStats.vue` - Task counts, completion rate
- `QuickCapture.vue` - Fast task input
- `RecentActivity.vue` - Recent tasks/slots

**Shared:**
- `AppHeader.vue` - Top bar with logo, user menu
- `AppNav.vue` - Sidebar navigation
- `LoadingSpinner.vue` - Global loading indicator
- `ErrorAlert.vue` - Error message display
- `ConfirmDialog.vue` - Confirmation dialogs

---

## 4. State Management (Pinia)

### Store: `useTaskStore`

**State:**
```typescript
{
  tasks: Task[]
  currentTask: Task | null
  loading: boolean
  error: string | null
  filters: { status?: string, tags?: string[] }
  sortBy: 'priority' | 'due_date' | 'created_at'
}
```

**Actions:**
- `fetchTasks(filters?)` - Load tasks from API
- `createTask(data)` - Create new task
- `updateTask(id, data)` - Update task
- `deleteTask(id)` - Delete task
- `completeTask(id)` - Mark as complete
- `setFilters(filters)` - Update filters
- `setSortBy(field)` - Update sort order

### Store: `useCalendarStore`

**State:**
```typescript
{
  slots: CalendarSlot[]
  currentDate: Date
  viewMode: 'week' | 'day'
  loading: boolean
  error: string | null
}
```

**Actions:**
- `fetchSlots(startDate, endDate)` - Load slots for date range
- `createSlot(data)` - Create new slot
- `updateSlot(id, data)` - Update slot
- `deleteSlot(id)` - Delete slot
- `navigateDate(direction)` - Move forward/back
- `setViewMode(mode)` - Switch view mode

### Store: `useAuthStore`

**State:**
```typescript
{
  userId: string
  isAuthenticated: boolean
}
```

**Actions:**
- `setUser(userId)` - Set current user (placeholder for now)

### Store: `useUIStore`

**State:**
```typescript
{
  theme: 'light' | 'dark'
  modals: { taskEdit?: string, slotEdit?: string, confirm?: object }
  globalLoading: boolean
  toast: { message: string, type: 'success' | 'error' | 'info' } | null
}
```

**Actions:**
- `openModal(name, data?)` - Open modal
- `closeModal(name)` - Close modal
- `showToast(message, type)` - Show toast notification
- `setTheme(theme)` - Toggle theme

---

## 5. API Integration

### API Client Structure

**`src/api/client.ts`:**
```typescript
import axios from 'axios'

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' }
})

// Request interceptor (add auth token when available)
apiClient.interceptors.request.use(config => {
  // Future: add auth token
  return config
})

// Response interceptor (handle errors globally)
apiClient.interceptors.response.use(
  response => response.data,
  error => {
    const message = error.response?.data?.detail || error.message
    return Promise.reject(new Error(message))
  }
)

export default apiClient
```

### Endpoint Mapping

**`src/api/tasks.ts`:**
- `getTasks(params)` → `GET /tasks`
- `getTask(id)` → `GET /tasks/{id}`
- `createTask(data)` → `POST /tasks`
- `updateTask(id, data)` → `PATCH /tasks/{id}`
- `deleteTask(id)` → `DELETE /tasks/{id}`
- `completeTask(id)` → `POST /tasks/{id}/complete`

**`src/api/calendar.ts`:**
- `getSlots(params)` → `GET /calendar/slots`
- `getSlot(id)` → `GET /calendar/slots/{id}`
- `createSlot(data)` → `POST /calendar/slots`
- `updateSlot(id, data)` → `PATCH /calendar/slots/{id}`
- `deleteSlot(id)` → `DELETE /calendar/slots/{id}`

**`src/api/suggestions.ts`:**
- `getSuggestions(params)` → `GET /suggestions`
- `acceptSuggestion(id)` → `POST /suggestions/{id}/accept`
- `rejectSuggestion(id)` → `POST /suggestions/{id}/reject`

### Error Handling Strategy

1. **API layer**: Throw typed errors with message
2. **Store actions**: Catch errors, set `error` state
3. **Components**: Display error from store via `ErrorAlert`
4. **Global**: Axios interceptor logs errors to console

### Loading States

- **Global**: `useUIStore().globalLoading` for full-page operations
- **Local**: Each store has `loading` flag for domain-specific operations
- **Component-level**: Local `ref` for button/form loading states

---

## 6. Routing

### Routes

```typescript
const routes = [
  { path: '/', name: 'dashboard', component: DashboardView },
  { path: '/tasks', name: 'tasks', component: TasksView },
  { path: '/calendar', name: 'calendar', component: CalendarView },
  { path: '/settings', name: 'settings', component: SettingsView },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]
```

### Navigation Guards

- None required initially (no auth)
- Future: `beforeEach` guard to check `useAuthStore().isAuthenticated`

### Route Meta

```typescript
meta: {
  title: 'Dashboard - Opti',
  requiresAuth: false  // Future use
}
```

---

## 7. Migration Strategy

### Phase 1: Setup + Dashboard (Week 1)

**Days 1-2: Project Setup**
- Initialize Vite + Vue 3 + TypeScript project
- Install dependencies (Pinia, Vue Router, Axios, Tailwind)
- Configure Vite proxy to FastAPI (port 8000)
- Set up Tailwind CSS
- Create base project structure

**Days 3-5: Dashboard Implementation**
- Create `DashboardView.vue`
- Implement `QuickCapture` component (task creation)
- Implement `DashboardStats` (fetch task counts)
- Implement `RecentActivity` (recent tasks)
- Set up `useTaskStore` with basic actions
- Test API integration

**Days 6-7: Shared Components**
- `AppHeader`, `AppNav`, `LoadingSpinner`, `ErrorAlert`
- `useUIStore` for global UI state
- Routing setup
- Polish and testing

### Phase 2: Tasks Page (Week 2)

**Days 1-3: Task List**
- `TasksView.vue` layout
- `TaskList.vue` with filters/sorting
- `TaskItem.vue` with actions (complete, edit, delete)
- Implement all `useTaskStore` actions
- Connect to API endpoints

**Days 4-5: Task Forms**
- `TaskForm.vue` for creation
- `TaskEditModal.vue` for editing
- Form validation
- Error handling

**Days 6-7: Polish**
- Keyboard shortcuts
- Drag-and-drop reordering (optional)
- Testing and bug fixes

### Phase 3: Calendar Page (Week 3)

**Days 1-3: Calendar Grid**
- `CalendarView.vue` layout
- `CalendarGrid.vue` (week/day view)
- `CalendarSlot.vue` rendering
- `useCalendarStore` setup
- Fetch slots for date range

**Days 4-5: Calendar Controls**
- `CalendarControls.vue` (date navigation)
- View mode switcher
- Slot creation/editing via `SlotEditModal.vue`

**Days 6-7: Polish**
- Drag-and-drop slot adjustment (optional)
- Conflict detection UI
- Testing and bug fixes

### Phase 4: Settings + Polish (Days 1-4)

**Days 1-2: Settings Page**
- `SettingsView.vue`
- Theme switcher
- User preferences (placeholder)

**Days 3-4: Final Polish**
- Accessibility audit (keyboard nav, ARIA labels)
- Performance optimization (lazy loading, code splitting)
- Cross-browser testing
- Documentation

---

## 8. Backend Changes Needed

### CORS Configuration

**`opti/api/main.py`:**
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### Ensure JSON-Only Responses

- Remove all Jinja2 template rendering from API routes
- Move HTML routes to separate `/pages` prefix (or remove entirely)
- Ensure all `/api/v1/*` routes return JSON

### Missing Endpoints (if any)

- `GET /api/v1/tasks/stats` - Task statistics for dashboard
- `GET /api/v1/calendar/conflicts` - Detect slot conflicts
- `POST /api/v1/suggestions/bulk-accept` - Bulk operations (optional)

### Response Format Standardization

All responses should follow:
```json
{
  "data": { ... },
  "error": null
}
```

Or for errors:
```json
{
  "detail": "Error message"
}
```

---

## 9. Development Workflow

### Dev Server Setup

**Vite dev server:**
- Port: 5173
- Hot module replacement (HMR)
- Proxy API requests to FastAPI

**`vite.config.ts`:**
```typescript
export default defineConfig({
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

**FastAPI server:**
- Port: 8000
- Run with: `uvicorn opti.api.main:app --reload`

### Development Commands

```bash
# Frontend
npm run dev          # Start Vite dev server
npm run build        # Production build
npm run preview      # Preview production build
npm run type-check   # TypeScript checking
npm run lint         # ESLint
npm run format       # Prettier

# Backend (unchanged)
uv run uvicorn opti.api.main:app --reload
```

### Hot Reload

- Vue components: instant HMR
- TypeScript: type-checked on save
- Tailwind: JIT compilation
- API changes: FastAPI auto-reload

---

## 10. Technical Decisions

### Vue 3 Composition API

**Why:**
- Better TypeScript support
- More flexible code organization
- Easier to extract reusable logic (composables)
- Modern Vue standard

**Not Options API:**
- Less type-safe
- Harder to share logic between components

### TypeScript Strict Mode

**`tsconfig.json`:**
```json
{
  "compilerOptions": {
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true
  }
}
```

**Why:**
- Catch errors at compile time
- Better IDE support
- Self-documenting code via types

### Tailwind CSS

**Why:**
- Keep existing styles (already using Tailwind in HTMX version)
- Utility-first approach fits component architecture
- Fast iteration

**Configuration:**
- Preserve existing color palette
- Keep custom utility classes

### ESLint + Prettier

**ESLint:**
- `@vue/eslint-config-typescript`
- `eslint-plugin-vue`

**Prettier:**
- Single quotes
- No semicolons
- 2-space indent

### Vitest for Testing

**Why:**
- Native Vite integration
- Fast execution
- Vue component testing support

**Test structure:**
```
tests/
├── unit/
│   ├── components/
│   └── stores/
└── integration/
    └── api/
```

---

## Summary

This migration plan provides a clear path from HTMX to Vue 3 while keeping the backend unchanged. The phased approach allows for incremental delivery and testing. Key focus areas: type safety, clean architecture, and maintainability.

**Total timeline: ~4 weeks**
**Risk level: Low** (backend unchanged, frontend is additive)
**Rollback strategy:** Keep HTMX version until Vue version is fully tested
