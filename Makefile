.PHONY: dev-backend dev-frontend backend-lint backend-lint-all backend-test backend-test-manual backend-check frontend-lint frontend-typecheck frontend-build frontend-check check

dev-backend:
	uv run uvicorn opti.app:app --reload

dev-frontend:
	cd opti-frontend && npm run dev

backend-lint:
	./scripts/backend_lint_changed.sh

backend-lint-all:
	uv run ruff check opti tests

backend-test:
	uv run pytest

backend-test-manual:
	uv run pytest --manual tests/manual

backend-check: backend-lint backend-test

frontend-lint:
	cd opti-frontend && npm run lint

frontend-typecheck:
	cd opti-frontend && npm run type-check

frontend-build:
	cd opti-frontend && npm run build

frontend-check: frontend-lint frontend-typecheck frontend-build

check: backend-check frontend-check
