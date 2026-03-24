# Opti Frontend

Vue 3 + TypeScript + Vite frontend for the Opti personal optimization system.

## Setup

```bash
npm install
```

## Development

```bash
npm run dev
```

The dev server will start on http://localhost:5173

## Backend Integration

The frontend is configured to proxy API requests to the backend at `http://192.168.1.58:8000`.

Make sure the backend is running before starting the frontend.

## Features

### Week 1 Implementation

- ✅ Vue 3 + TypeScript + Vite setup
- ✅ Tailwind CSS for styling
- ✅ Vue Router for navigation
- ✅ Pinia for state management
- ✅ Axios API client
- ✅ Dashboard page with:
  - Quick task capture
  - Stats cards (total, completed, pending)
  - Recent tasks list
  - Task actions (complete, delete)

## Project Structure

```
src/
├── api/
│   └── client.ts          # Axios instance with interceptors
├── components/
│   ├── DashboardStats.vue # Stats cards
│   ├── QuickCapture.vue   # Task input form
│   ├── TaskItem.vue       # Single task component
│   └── TaskList.vue       # Task list container
├── router/
│   └── index.ts           # Vue Router setup
├── stores/
│   ├── tasks.ts           # Task state management
│   └── ui.ts              # UI state management
├── types/
│   └── index.ts           # TypeScript types
├── views/
│   ├── Dashboard.vue      # Main dashboard
│   ├── Tasks.vue          # Tasks page (placeholder)
│   ├── Calendar.vue       # Calendar page (placeholder)
│   └── Settings.vue       # Settings page (placeholder)
├── App.vue
├── main.ts
└── style.css              # Tailwind imports
```

## API Endpoints Used

- `GET /api/v1/tasks` - Fetch all tasks
- `POST /api/v1/tasks` - Create new task
- `PUT /api/v1/tasks/:id` - Update task
- `POST /api/v1/tasks/:id/complete` - Mark task as completed
- `DELETE /api/v1/tasks/:id` - Delete task

## Next Steps

- Week 2: Tasks page with filtering and sorting
- Week 3: Calendar integration
- Week 4: Settings and preferences
