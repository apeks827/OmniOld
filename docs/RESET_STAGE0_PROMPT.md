# RESET_STAGE0_PROMPT

You are starting **Stage 0: Controlled Reset** for Opti.

## Mission
Do not patch the current app further.
Do not improvise architecture mid-flight.
Do not mix old and new UI patterns.

Your job is to prepare the codebase for a clean rebuild using `docs/RESET_BLUEPRINT.md` as the source of truth.

## Context
- Opti has accumulated backend/frontend design debt.
- The previous implementation mixed working slices, experiments, and visual dead ends.
- A full chaotic rewrite would repeat the same mistakes.
- This reset must be **controlled, file-driven, and sequential**.

## Operating Principles
- Keep the project monolithic.
- Keep it SQLite-first.
- Keep FastAPI + Vue unless the blueprint explicitly changes that.
- Prefer full-file rewrites over layered micro-patches.
- Remove ambiguity before writing code.
- Build vertical slices, not disconnected abstractions.
- No docs-theater before structure is real.

## Stage 0 Objectives
1. Freeze the current state.
2. Remove obvious generated noise from versioned work.
3. Separate legacy implementation from the new target structure.
4. Create the clean skeleton for the rebuild.
5. Leave the repo ready for Stage 1: backend foundation.

## Required Order
### Step 1 — Read the blueprint
Read and follow:
- `docs/RESET_BLUEPRINT.md`

Do not start coding before re-reading it.

### Step 2 — Audit what exists
Identify:
- files worth preserving as references only
- files to delete later
- files/directories that must be replaced entirely
- generated artifacts that should not stay in the repo

Output should be concrete, path-based, and minimal.

### Step 3 — Freeze current state
Before destructive changes:
- inspect `git status`
- create a safety commit or equivalent checkpoint
- make sure the current state can be recovered

### Step 4 — Clean generated noise
Remove or untrack generated artifacts where appropriate, especially:
- `node_modules/`
- `dist/`
- caches
- temporary reports not needed for the rebuild

Do not delete useful design/reference docs unless they are clearly obsolete and replaced.

### Step 5 — Prepare target skeleton
Create the clean directory/file skeleton from `RESET_BLUEPRINT.md`.
Do not fully implement business logic yet.
Do not rebuild the full frontend yet.
This step is structure-first.

### Step 6 — Mark legacy boundaries
If old code remains temporarily, make the boundary explicit:
- legacy UI paths should not continue to define the future architecture
- new structure should be clear by tree alone

### Step 7 — Validate readiness for Stage 1
At the end of Stage 0, confirm:
- repo structure matches blueprint direction
- legacy/generated noise is under control
- no accidental hybrid architecture remains the default path
- next step is clearly `Backend Foundation`

## What NOT to Do
- Do not keep polishing the current broken UI.
- Do not add new feature work during reset.
- Do not rebuild agents/suggestions first.
- Do not start with Calendar or Settings.
- Do not add more visual experiments.
- Do not invent microservices.
- Do not over-abstract early.

## Deliverables for Stage 0
- cleaned repository state
- target skeleton in place
- explicit legacy/new boundary
- a short Stage 0 completion note
- a commit capturing the reset preparation

## Definition of Done
Stage 0 is done when another engineer can open the repo and immediately see:
- what the new architecture is
- where the rebuild will happen
- what old parts are legacy
- what the next implementation step is

## Immediate Next Step After Stage 0
Start **Stage 1: Backend Foundation**.
That means:
- app factory
- core config/db/errors
- migration system
- health endpoint

Nothing else comes before that.
