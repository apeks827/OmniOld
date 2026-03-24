# PHASE 6: Inbox-First Task Capture

_Status: Proposed_

**Purpose**: To evolve Opti's task creation into a seamless, one-step process for the user, while preserving the architectural integrity of the system. This plan aims to bridge the gap between rough user input and a structured, actionable task within the Opti ecosystem. The user should feel like they are simply "capturing a thought," with the system handling the necessary enrichment and planning.

This plan aligns with the `RESET_BLUEPRINT.md` by building a thin vertical slice of functionality and adheres to the `OPTIMAL_USER_EXPERIENCE.md` philosophy by minimizing user actions and maximizing automation.

---

## 1. Core Problem

Currently, creating a task involves several manual steps which, while architecturally sound, introduce friction into the user's daily workflow. The user has to manually structure their input, select categories, and ensure it fits into the planner. This multi-step process is contrary to the goal of a fast, thought-capture system.

The architectural components (inbox, task materialization, deterministic planner) are in place. The missing piece is the **product glue** that compresses this into a single, intuitive user action.

## 2. Product Vision

### Core Intent
Create a single, obvious task-entry flow in the Opti UI that respects the existing inbox-first, deterministic-core architecture.

### User Experience Goal
1. User enters a rough task in a single input field (e.g., "call the dentist this week").
2. User submits the form.
3. The UI provides immediate feedback, showing the capture and enrichment status (e.g., "Captured," "Enriching," "Planned").
4. The new task appears in the appropriate context (e.g., Today's plan, Task list) without further manual intervention.
5. The system only asks for clarification in cases of high ambiguity.

### Architectural Principles
The user experience will feel like a single step, but the backend implementation will preserve the existing, robust, and auditable flow:
1.  **Capture**: Raw intent is captured into an `inbox` item.
2.  **Enrichment**: Bounded LLM assistance and deterministic rules extract structure (title, description, priority, deadline hints, tags).
3.  **Acceptance**: A deterministic service validates and materializes the enriched draft into a canonical `task`.
4.  **Planning**: The existing deterministic planner schedules the new task.
5.  **Visibility**: The UI reflects the true state of the task in the system.

---

## 3. Staged Implementation

### Stage 0: Design & Contracts

**Goal**: Define the API contracts and data schemas before implementation.

**Deliverables**:
-   Finalized API route and payload shapes for task capture.
-   A clear schema for the "task draft" created during the enrichment phase.
-   Defined set of extractable fields (e.g., `title`, `description`, `priority`, `deadline_hint`, `tags`).

**Exit Criteria**: The backend and frontend teams can proceed with implementation without ambiguity regarding the data contracts.

### Stage 1: Backend - Capture Route

**Goal**: Implement a backend endpoint to capture raw task text into the inbox.

**Deliverables**:
-   A `POST /api/v1/capture` endpoint that accepts a raw text string.
-   The endpoint creates a new record in the `inbox` table with a specific source (`source: 'web_ui_capture'`).
-   The service returns a unique identifier for the captured item.
-   Unit and integration tests for the new endpoint.

**Contracts**:
-   **Request**: `{ "text": "..." }`
-   **Response**: `{ "capture_id": "...", "status": "captured" }`

### Stage 2: Backend - Enrichment Service

**Goal**: Create a service that processes inbox items, enriches them with structured data, and prepares them for materialization.

**Deliverables**:
-   A service that can be triggered after an item is captured.
-   It uses a combination of deterministic rules and a bounded LLM call to parse the text and extract:
    -   `title`
    -   `description`
    -   `priority` (low, medium, high)
    -   `deadline_hint` (a specific date or a fuzzy range)
    -   `tags` (from a predefined list or new ones)
-   The enriched data is stored as a structured `task_draft` in the inbox item's payload.
-   The service must handle failures gracefully, falling back to a simple title-only task if enrichment fails.

### Stage 3: Backend - Materialization & Planning

**Goal**: Integrate the enriched task draft into the existing task materialization and planning logic.

**Deliverables**:
-   The existing `TaskService` is updated to recognize and process inbox items with a `task_draft`.
-   It validates the draft and creates a new canonical task in the `tasks` table.
-   An audit trail is preserved, linking the final task back to the original inbox item.
-   Upon successful materialization, the existing auto-replan logic is triggered to schedule the task.

### Stage 4: Frontend - UI Component

**Goal**: Build a simple, single-input UI for task capture.

**Deliverables**:
-   A new "quick add" component available on the Dashboard and Tasks page.
-   The component contains a single text input and a submit button.
-   On submit, it calls the `POST /api/v1/capture` endpoint.
-   It displays the status of the capture and enrichment process to the user.
-   The main task list and calendar views should update automatically once the new task is planned.

### Stage 5: Testing & Refinement

**Goal**: Ensure the end-to-end flow is robust, reliable, and provides a good user experience.

**Deliverables**:
-   End-to-end tests for the entire capture-to-planning flow.
-   Refinement of the UI feedback and error handling.
-   Testing the LLM enrichment with a variety of inputs to ensure predictable and useful results.
-   A mechanism for handling ambiguous cases where the system requires user clarification.

---

## 4. Contracts & Schemas

### Inbox Item Payload (`task_draft`)
```json
{
  "source": "web_ui_capture",
  "raw_text": "call the dentist this week",
  "status": "processed",
  "draft": {
    "title": "Call the dentist",
    "description": "",
    "priority": "medium",
    "deadline_hint": "end_of_this_week",
    "tags": ["health"],
    "needs_clarification": false
  }
}
```

### Task Table
No schema changes required. The new tasks will conform to the existing `tasks` table schema.

---

## 5. Success Criteria

-   A user can enter a free-form text task and see it appear, fully structured, in their task list within seconds.
-   The system correctly extracts titles, priorities, and deadline hints for common task formats.
-   The end-to-end process is auditable, from raw text to the final task.
-   The system remains fully functional, with graceful degradation, if the LLM enrichment service is unavailable.
-   The implementation reuses existing backend logic for materialization and planning, minimizing new architectural complexity.
