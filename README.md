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
pytest
pytest --cov=opti
```

### Linting

```bash
ruff check opti/
ruff format opti/
mypy opti/
```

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
