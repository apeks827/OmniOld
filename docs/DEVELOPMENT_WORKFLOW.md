# Opti - Development Workflow & Rules

This document defines the mandatory operating contract for the Opti project. All agents (main and subagents) must follow these rules to ensure environment stability and consistency.

## 1. Directory Structure & Context

The project follows a split monorepo structure.

- **Workspace Root**: `/home/claw/.openclaw/workspace/opti`
- **Backend Root**: `/home/claw/.openclaw/workspace/opti/opti`
- **Frontend Root**: `/home/claw/.openclaw/workspace/opti/opti-frontend`

### **Mandatory CWD Rules**
- When working on **Backend**: `cd opti`
- When working on **Frontend**: `cd opti/opti-frontend`
- **NEVER** create files, virtual environments, or `node_modules` in the global `/home/claw/.openclaw/workspace/`.

---

## 2. Environments

### **Python (Backend)**
- **Canonical Environment**: Use the `.venv` directory in `opti/`.
- **Execution**: Always use `uv run <command>` or `source .venv/bin/activate`.
- **Package Management**: Use `uv sync` to update dependencies. Avoid `pip install` directly.
- **Cleanup**: Delete any accidental `venv/` (non-dot) or `__pycache__` in root before completing tasks.

### **Node.js (Frontend)**
- **Canonical Environment**: `opti/opti-frontend/node_modules/`.
- **Execution**: Run `npm` commands strictly from `opti/opti-frontend/`.
- **Vite Proxy**: Ensure `vite.config.ts` proxiess requests to the backend (typically port 8000) using relative paths.

---

## 3. Development Workflow

### **Before Starting a Task**
1. Check current working directory (`pwd`).
2. Verify environment (`ls -a` for `.venv` or `node_modules`).
3. Read `MEMORY.md` for recent context.

### **Code Changes (No Micro-Patches)**
- **Avoid repeated small `edit` calls** on the same file.
- If a file requires more than 2-3 logical changes, **fully rewrite the file** using the `write` tool. This prevents formatting errors and logical drift.
- **Validation**: After any code change, run a syntax check:
  - Python: `uv run python -m py_compile <file>`
  - Frontend: `npm run type-check` (from `opti-frontend/`)

### **Testing & QA**
- **Backend Tests**: `uv run pytest` from `opti/`.
- **Frontend Build**: `npm run build` from `opti/opti-frontend/`.
- **Cleanup**: Delete temporary logs (`*.log`), scratch scripts (`test_*.py`), and coverage files (`.coverage`) before reporting completion.

---

## 4. Standard Commands

| Action | Command | Directory |
| :--- | :--- | :--- |
| Run Backend | `uv run uvicorn opti.main:app --reload` | `opti/` |
| Run Frontend | `npm run dev` | `opti/opti-frontend/` |
| Build Frontend | `npm run build` | `opti/opti-frontend/` |
| Run Pytest | `uv run pytest` | `opti/` |
| Type Check | `npm run type-check` | `opti/opti-frontend/` |

---

## 5. Subagent Handover

When spawning a subagent (e.g., `developer`, `qa-engineer`):
1. **Explicit CWD**: Include `cd opti` or `cd opti/opti-frontend` in the task description.
2. **Explicit Files**: List the exact files the subagent is allowed to modify.
3. **Environment Reuse**: Explicitly forbid creating new `venv` or `node_modules` folders.
4. **Completion Requirement**: Subagent must confirm repo cleanup and successful syntax/type checks.
