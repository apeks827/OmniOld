# Opti Development Workflow

This is the practical local development workflow for `opti`.

Scope of this doc:
- truthful commands that match the current repo
- one thin command surface for routine checks
- clear separation between default automated checks and opt-in manual tests
- focused → adjacent → aggregate validation instead of late surprise failures

## Repo layout

- Repo root: `opti/`
- Backend package/app: `opti/`
- Frontend app: `opti-frontend/`

Work from the repo root unless a command explicitly `cd`s into `opti-frontend`.

## Environments

### Backend

- Python environment is managed with `uv`.
- Install/update deps with:

```bash
uv sync --extra dev
```

- Run backend commands from the repo root.

### Frontend

- Install frontend deps with:

```bash
cd opti-frontend && npm install
```

- Run frontend commands from `opti-frontend/` or through the root `Makefile` targets.

## Truthful local commands

The repo now exposes a minimal root command surface through `Makefile`:

```bash
make backend-lint
make backend-lint-all
make backend-test
make backend-test-manual
make backend-check

make frontend-lint
make frontend-typecheck
make frontend-build
make frontend-check

make check
```

What they do:
- `make backend-lint` → run Ruff only on changed Python files within the automated backend scope (`opti/`, `tests/unit/`, `tests/integration/`)
- `make backend-lint-all` → `uv run ruff check opti tests` to expose the current repo-wide Ruff baseline/debt
- `make backend-test` → default automated pytest path (`tests/manual` intentionally excluded)
- `make backend-test-manual` → run pytest-collectable tests under `tests/manual/` only
- `make backend-check` → practical backend gate: changed-scope lint + default automated backend tests; not proof that all historical backend debt is gone
- `make frontend-lint` → ESLint verification only, non-mutating
- `make frontend-typecheck` → `vue-tsc -b`
- `make frontend-build` → production build check
- `make frontend-check` → frontend lint + type-check + build
- `make check` → backend + frontend aggregate local quality gate; still a practical local gate, not proof that all historical backend debt is cleared

## Running the app locally

### Backend

Current backend entrypoint:

```bash
uv run uvicorn opti.app:app --reload
```

Equivalent `make` target:

```bash
make dev-backend
```

### Frontend

```bash
cd opti-frontend && npm run dev
```

Equivalent `make` target:

```bash
make dev-frontend
```

## Validation flow: focused → adjacent → aggregate

Do not wait until the very end to run the first meaningful check.

Preferred sequence for a task:

1. **Focused validation**
   - Run the smallest check that directly covers the changed area.
   - Examples:
     - `uv run python -m py_compile path/to/changed.py`
     - `uv run pytest tests/unit/test_specific_area.py`
     - `cd opti-frontend && npm run lint -- src/path/to/file.ts`
     - `cd opti-frontend && npm run type-check`

2. **Adjacent validation**
   - Run neighboring tests/checks likely to catch contract breakage around the changed surface.
   - Examples:
     - related backend unit/integration test modules
     - frontend lint across the app
     - frontend build when UI behavior changed materially

3. **Aggregate validation**
   - Finish with the truthful repo-level check for the touched layer.
   - Examples:
     - `make backend-check`
     - `make frontend-check`
     - `make check` for cross-layer changes

If aggregate validation fails, fix the regression and rerun the aggregate check.

## Backend quality gate

For backend changes, the minimum practical gate is:

1. `uv run python -m py_compile ...` on changed Python files
2. focused pytest for the touched area
3. adjacent pytest where relevant
4. `make backend-lint` for changed-file Ruff validation
5. final aggregate backend check via:

```bash
make backend-check
```

Notes:
- `make backend-check` is intentionally **not** a claim that repo-wide Ruff is green.
- `make backend-lint` is changed-scope lint only; use `make backend-lint-all` when you need the repo-wide Ruff debt picture.
- The repo still has historical backend debt; `make backend-check` and `make check` are practical local gates, not proof that the full backend baseline is clean.
- The routine backend gate is therefore truthful and runnable now: changed-scope lint in the automated backend scope + default automated tests.

## Frontend quality gate

For frontend changes, the minimum practical gate is:

1. focused check for touched files when useful
2. `make frontend-lint`
3. `make frontend-typecheck`
4. `make frontend-build` for meaningful UI/frontend changes

If frontend files changed in a meaningful way, the normal final check is:

```bash
make frontend-check
```

### Frontend lint behavior

`npm run lint` is now a verification command.
It must not rewrite files.

If you intentionally want auto-fixes, use:

```bash
cd opti-frontend && npm run lint:fix
```

## Manual tests vs default automated tests

`tests/manual/` is opt-in.
Default automated pytest runs intentionally exclude manual tests via the repo pytest config.

That means:

```bash
uv run pytest
```

runs the default automated suite, while:

```bash
uv run pytest --manual tests/manual
```

runs pytest-collectable manual tests explicitly.

`make backend-test-manual` is only a thin wrapper around that pytest command. It covers pytest-collectable files under `tests/manual/`; it should not be read as a blanket claim that every possible manual artifact or script-style check is covered.

Use manual tests for exploratory, long-running, or operator-driven flows that should not be part of the default local aggregate gate.

## What this workflow intentionally does not do yet

This first hygiene pass is deliberately bounded.
It does **not**:
- add CI
- attempt repo-wide Ruff cleanup
- introduce a large task runner surface
- invent process rules that do not match the current repo reality

The goal is a small, honest local workflow that helps day-to-day development immediately.
