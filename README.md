# Opti - Personal Life Optimization System

A personal assistant system for life planning and task management. Helps with task classification, time slot optimization, context-aware suggestions, and integration with personal workflows.

## Status: Stage 0 Reset Complete

This repository has undergone a controlled reset. The new structure follows `docs/RESET_BLUEPRINT.md`.

**Current state:**
- ✅ Clean skeleton structure in place
- ✅ Legacy code archived in `_legacy/`
- ⏳ Backend foundation (Stage 1) - ready to implement
- ⏳ Tasks vertical slice (Stage 2) - pending
- ⏳ Dashboard, Calendar, Settings (Stages 3-5) - pending

**Next step:** Implement Stage 1 (Backend Foundation) per blueprint.

## Architecture

### Backend
- Runtime: FastAPI
- Database: SQLite + aiosqlite
- Structure:
  - `opti/core/` - config, db, logging, errors
  - `opti/domains/` - business modules (tasks, calendar, settings)
  - `opti/api/` - HTTP schemas and routers
  - `db/migrations/` - SQL migrations

### Frontend
- Runtime: Vue 3 + TypeScript + Vite
- State: Pinia
- Routing: Vue Router
- Styling: Tailwind
- Structure:
  - `opti-frontend/src/api/` - HTTP clients
  - `opti-frontend/src/stores/` - Pinia state
  - `opti-frontend/src/features/` - reusable widgets
  - `opti-frontend/src/pages/` - page composition
  - `opti-frontend/src/ui/` - base components

## Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- uv (recommended) or pip

### Backend Installation

```bash
cd opti
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e ".[dev]"
```

### Frontend Installation

```bash
cd opti-frontend
npm install
```

### Configuration

```bash
cp config.toml.example config.toml
cp .env.example .env
# Edit both files with your settings
```

### Run (when implemented)

Backend:
```bash
uvicorn opti.app:app --reload --host 127.0.0.1 --port 8000
```

Frontend:
```bash
cd opti-frontend
npm run dev
```

## Development

See also: `docs/DEVELOPMENT_WORKFLOW.md` for mandatory workspace, environment, and command rules for all contributors and agents.


### Running Tests

```bash
uv run pytest
uv run pytest --cov=opti
uv run pytest --manual tests/manual
```

Notes:
- Default pytest runs intentionally exclude `tests/manual/` unless `--manual` is supplied.
- `uv run pytest --manual tests/manual` / `make backend-test-manual` cover pytest-collectable manual tests only.

### Linting

```bash
make backend-lint
make backend-lint-all
uv run ruff format opti/
mypy opti/
```

Notes:
- `make backend-lint` is changed-scope Ruff lint only.
- `make backend-lint-all` exposes the current repo-wide Ruff debt picture.
- `make backend-check` / `make check` are practical local gates, not proof that all historical backend debt is already resolved.

## Implementation Order

Per `docs/RESET_BLUEPRINT.md`:

1. **Stage 1: Backend Foundation** - app factory, core, migrations, health endpoint
2. **Stage 2: Tasks Slice** - full vertical slice (data → API → frontend)
3. **Stage 3: Dashboard** - composition page using tasks
4. **Stage 4: Calendar Slice** - calendar CRUD
5. **Stage 5: Settings Slice** - settings persistence
6. **Stage 6: Polish** - UX consistency, empty states, errors
7. **Stage 7: AI Layer** - suggestions/agents (optional, after core is stable)

## Legacy Code

Original implementation archived in `_legacy/` for reference during rebuild.

## License

MIT
