# Stage 0: Controlled Reset - COMPLETE

**Date:** 2026-03-24  
**Status:** ✅ Complete

## What Was Done

### 1. Audit
- Identified legacy implementation structure
- Catalogued files for preservation vs replacement
- Identified generated artifacts for cleanup

### 2. Safety Checkpoint
- Created git commit `eaa8925` before destructive changes
- Current state is recoverable

### 3. Cleanup
- Removed generated artifacts:
  - `.mypy_cache/`, `.ruff_cache/`, `.pytest_cache/`
  - `opti.egg-info/`
  - All `__pycache__/` directories
  - Temporary report files (PHASE*, QA_FULL_UI_TEST_REPORT.md, etc.)
  - Empty `opti.db` file

### 4. Legacy Boundary
- Moved old implementation to `_legacy/`:
  - `_legacy/opti-old/` - original backend
  - `_legacy/opti-frontend-old/` - original frontend
  - `_legacy/tests-old/` - original tests
- Added `_legacy/README.md` explaining archive purpose

### 5. New Skeleton Created
Per `docs/RESET_BLUEPRINT.md`:

**Backend structure:**
```
opti/
├── app.py
├── core/
│   ├── config.py
│   ├── db.py
│   ├── errors.py
│   ├── lifecycle.py
│   └── logging.py
├── api/
│   ├── deps.py
│   ├── health.py
│   ├── router.py
│   └── v1/
│       ├── tasks.py
│       ├── calendar.py
│       └── settings.py
├── domains/
│   ├── tasks/
│   ├── calendar/
│   └── settings/
│       (each with models.py, repository.py, service.py, schemas.py)
└── db/
    └── migrations/
        ├── 0001_core.sql
        ├── 0002_calendar.sql
        └── 0003_settings.sql
```

**Frontend structure:**
```
opti-frontend/
├── package.json
├── vite.config.ts
├── tailwind.config.js
├── tsconfig.json
└── src/
    ├── main.ts
    ├── App.vue
    ├── router/
    ├── api/
    ├── stores/
    ├── types/
    ├── shell/
    ├── ui/
    ├── features/
    │   ├── tasks/
    │   ├── calendar/
    │   └── settings/
    └── pages/
```

**Test structure:**
```
tests/
├── conftest.py
├── integration/
│   ├── test_tasks_api.py
│   ├── test_calendar_api.py
│   └── test_settings_api.py
└── unit/
    ├── test_tasks_service.py
    ├── test_calendar_service.py
    └── test_settings_service.py
```

### 6. Configuration Files
- Updated `README.md` with reset status and implementation order
- Created `opti-frontend/package.json` with Vue 3 + Vite + Pinia + Tailwind
- Created `opti-frontend/vite.config.ts`
- Created `opti-frontend/tailwind.config.js`
- Created `opti-frontend/tsconfig.json` (and app/node variants)
- Created `opti-frontend/index.html`
- Created `opti-frontend/README.md`
- Created `opti-frontend/.gitignore`
- Preserved `pyproject.toml`, `config.toml.example`, `.env.example`

## Validation

✅ **Repo structure matches blueprint direction**
- Backend follows core → domains → api pattern
- Frontend follows api → stores → features → pages pattern
- Test structure mirrors domain structure

✅ **Legacy/generated noise under control**
- All caches removed
- Legacy code clearly separated in `_legacy/`
- No accidental hybrid paths remain

✅ **No accidental hybrid architecture**
- Old HTMX/server-rendered paths removed
- New structure is Vue-only frontend + JSON API backend
- File tree alone makes architecture clear

✅ **Next step is clearly Backend Foundation**
- Stage 1 tasks defined in blueprint
- Skeleton files in place, ready for implementation
- No ambiguity about what comes next

## Repository State

**Current tree (excluding legacy):**
- 42 backend skeleton files (opti/)
- 33 frontend skeleton files (opti-frontend/)
- 7 test skeleton files (tests/)
- 5 docs files (docs/)
- 4 config files (root)

**All files are empty placeholders** - no business logic implemented yet.

## Next Step

**Stage 1: Backend Foundation**

Implement in this order:
1. `opti/core/config.py` - settings loading
2. `opti/core/errors.py` - app error types
3. `opti/core/db.py` - database lifecycle + migrations
4. `opti/core/logging.py` - structured logging
5. `opti/core/lifecycle.py` - startup/shutdown hooks
6. `opti/app.py` - app factory + middleware + router mounting
7. `opti/api/health.py` - health endpoint
8. `db/migrations/0001_core.sql` - initial schema
9. Tests for core functionality

**Definition of Done for Stage 1:**
- App boots cleanly
- Migrations apply on clean DB
- Health endpoint returns 200
- Tests can run on temp DB
- No legacy imports or references

## Commit

This reset will be committed as:
```
feat: Stage 0 controlled reset - clean skeleton per blueprint

- Moved legacy code to _legacy/
- Removed generated artifacts
- Created blueprint-compliant skeleton
- Backend: core → domains → api structure
- Frontend: Vue 3 + Pinia + Tailwind structure
- Tests: integration + unit structure
- Ready for Stage 1: Backend Foundation
```
