# Week 2 Tasks Page Report

## Status
Shipped a minimally working Vue `/tasks` page.

## What was fixed

### Build / tooling
- Fixed Tailwind/PostCSS build failure caused by Tailwind v4 plugin change.
- Installed `@tailwindcss/postcss`.
- Updated `postcss.config.js` to use the correct plugin.
- Verified `npm run build` passes.

### Tasks page
- `/tasks` now renders from real backend API data.
- Added working task list display.
- Added create task modal/form.
- Added complete task action.
- Added delete task action.
- Kept edit modal path wired through existing form component.

### Filtering / sorting
- Moved filtering and sorting client-side in the Pinia task store.
- Implemented simple filters:
  - all
  - active
  - completed
- Implemented simple sorts:
  - created_at
  - title
  - priority
  - status

## Files changed
- `postcss.config.js`
- `src/stores/tasks.ts`
- `src/components/TaskFilters.vue`
- `src/views/Tasks.vue`

## Verification
- `npm run build` ✅
- Vite dev server running ✅
- Frontend available on LAN at `http://192.168.1.58:5174/`

## Notes
- Scope was intentionally kept minimal to ship a working `/tasks` page quickly.
- Calendar and Settings remain placeholders for later weeks.
- Additional polish (pagination, better notifications, richer edit UX) can be added after basic flow is verified.
