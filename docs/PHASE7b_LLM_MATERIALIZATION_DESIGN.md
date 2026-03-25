# Phase 7b: LLM-Assisted Task Materialization Design

## 1. Overview

Phase 7b introduces an intelligent, LLM-assisted layer on top of the deterministic task capture and materialization flow established in Phase 7a. The goal is to minimize user actions by automatically converting enriched inbox drafts into materialized tasks when confidence is high, while retaining the existing manual review process as a fallback.

**Core Principles:**
- **Deterministic First:** The LLM is an enhancement, not a dependency. The system must function fully without it.
- **Confidence Gating:** Automated actions are only taken when the LLM's confidence exceeds a defined threshold.
- **User in Control:** Low-confidence drafts are presented to the user for review, never automatically rejected or silently dropped.
- **Minimal UX Intrusion:** High-confidence tasks should "just appear" in the user's task list, fulfilling the "minimum user actions" philosophy.

---

## 2. Contract for Enriched Draft & Confidence Gating

To support automated materialization, the structure of the enriched `task_draft_json` in the `InboxItem` model must be extended.

### 2.1. Enriched Task Draft Contract

The `task_draft_json` will now contain a structured `EnrichedTaskDraft` object:

```json
{
  "version": "1.1",
  "task": {
    "title": "Call John about the meeting",
    "description": "Discuss the Q3 budget proposal.",
    "priority": "high",
    "due_date": "2026-03-26T10:00:00",
    "tags": ["work", "meeting"]
  },
  "confidence": {
    "score": 0.95,
    "dimensions": {
      "title": 0.99,
      "description": 0.92,
      "priority": 0.88,
      "due_date": 0.97
    },
    "can_auto_materialize": true,
    "reason": "High confidence in all fields, especially title and due date."
  },
  "metadata": {
    "llm_model": "claude-3.5-sonnet-20240620",
    "enrichment_latency_ms": 750
  }
}
```

**Key Changes:**
- **`version`**: A schema version to handle future migrations.
- **`task`**: The proposed `Task` object, now with a strongly typed `due_date` (ISO 8601 format) instead of a `deadline_hint`.
- **`confidence`**: A new object containing the overall confidence score and a decision flag.
  - **`score`**: A float between `0.0` and `1.0` representing the LLM's overall confidence in the entire draft.
  - **`dimensions`**: A breakdown of confidence for each key field. Useful for debugging and future UI hints.
  - **`can_auto_materialize`**: A boolean flag explicitly set by the enrichment service.

### 2.2. Confidence Gating Logic

The rules for handling an `enriched` inbox item are now governed by the `confidence.score`.

**Thresholds:**
- `AUTO_MATERIALIZE_THRESHOLD` = **0.90**
- `REVIEW_REQUIRED_THRESHOLD` = **0.60**

**Workflow:**
1.  **High Confidence (`score >= 0.90`):**
    - The inbox item is automatically materialized into a task without user interaction.
    - Status transitions: `enriching` → `enriched` → `auto_materialized`.
    - The UI should show a subtle, non-blocking notification (e.g., a toast) saying "New task created: [Task Title]".

2.  **Medium Confidence (`0.60 <= score < 0.90`):**
    - The item requires user review.
    - This follows the **existing Phase 7a flow**: the item appears in the Inbox Feed with a "Ready to review" state.
    - The user opens the `MaterializeModal` to approve or edit the draft.
    - Status transitions: `enriching` → `enriched`. Upon user approval: `enriched` → `materialized`.

3.  **Low Confidence (`score < 0.60`):**
    - The item requires user review, but with a stronger signal of uncertainty.
    - The UI should display this item in the Inbox Feed with a yellow "Needs attention" badge.
    - The `MaterializeModal` could highlight fields with low dimensional confidence scores.
    - Status transitions: `enriching` → `enriched`.

### 2.3. Fail-Safe Behavior

- **LLM Failure:** If the enrichment service fails to process the item (e.g., API error, timeout, malformed response), the item's status transitions to `failed`. The UI should show a "Retry" button.
- **Deterministic Fallback:** The user can *always* manually edit and materialize any draft via the `MaterializeModal`, regardless of its confidence score. The automated layer is a "fast path," not the only path.

---

## 3. Data & Typing Requirements

### 3.1. `InboxItemStatus` Enum

A new status is required to represent auto-materialization.

```python
# opti/domains/inbox/models.py
from enum import Enum

class InboxItemStatus(str, Enum):
    CAPTURED = "captured"
    ENRICHING = "enriching"
    ENRICHED = "enriched"
    MATERIALIZED = "materialized"
    AUTO_MATERIALIZED = "auto_materialized" # <-- NEW
    FAILED = "failed"
    ARCHIVED = "archived"
```

### 3.2. `EnrichedTaskDraft` Schema

A Pydantic model should be created to validate the `task_draft_json`.

```python
# opti/domains/inbox/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime

class TaskDraft(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    priority: str = "medium"
    due_date: Optional[datetime] = None
    tags: Optional[list[str]] = None

class Confidence(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0)
    dimensions: Dict[str, float]
    can_auto_materialize: bool
    reason: Optional[str] = None

class EnrichedTaskDraft(BaseModel):
    version: str
    task: TaskDraft
    confidence: Confidence
    metadata: Dict
```

---

## 4. API & Service Flow Changes

The changes are localized to the `Inbox` domain to minimize impact.

### 4.1. `InboxService` Changes

The core logic resides in `InboxService.enrich_item()`.

**Current Flow:**
`enrich_item()` -> calls LLM -> saves `task_draft_json` -> sets status to `enriched`.

**New Flow:**
1.  `enrich_item(item_id)` is called.
2.  Status is set to `enriching`.
3.  The service calls the LLM, which is now prompted to return the `EnrichedTaskDraft` JSON structure, including the confidence score.
4.  The service parses the LLM response and validates it against the `EnrichedTaskDraft` Pydantic model. On failure, status -> `failed`.
5.  The validated draft is saved to `task_draft_json`.
6.  **Decision Gate:**
    - **IF `draft.confidence.can_auto_materialize` is `True` AND `draft.confidence.score >= AUTO_MATERIALIZE_THRESHOLD`:**
        - Call `self.materialize_item(item_id, draft.task, is_auto=True)`.
    - **ELSE:**
        - Set status to `enriched`.

### 4.2. `materialize_item` Method Signature

A new parameter is needed to differentiate user-triggered vs. auto-materialization.

```python
# opti/domains/inbox/service.py

# ... existing implementation ...
from opti.domains.tasks.service import TaskService
from .schemas import TaskDraft

class InboxService:
    # ...

    async def materialize_item(self, item_id: str, overrides: Optional[TaskDraft] = None, is_auto: bool = False):
        # ... fetch inbox item ...

        # Create task using TaskService
        task_id = await self.task_service.create_task_from_draft(
            draft=task_draft, # combined draft + overrides
            inbox_item_id=item_id
        )

        # Update inbox item status
        new_status = InboxItemStatus.AUTO_MATERIALIZED if is_auto else InboxItemStatus.MATERIALIZED
        await self.inbox_repository.update_item_status(item_id, new_status)

        return {"task_id": task_id, "inbox_item_id": item_id, "status": new_status}

```

### 4.3. API Endpoint Changes

**No new endpoints are required.** The existing `/api/v1/inbox` endpoints are sufficient. The logic is purely internal to the background enrichment process. The frontend will simply observe the new `auto_materialized` status when fetching inbox items.

---

## 5. Observability & QA Acceptance Criteria

### 5.1. Observability

- **Log Key Events:**
  - Log when an item enters the auto-materialization gate.
  - Log the confidence score and `can_auto_materialize` decision for every enriched item.
  - Log when an item is successfully auto-materialized.
- **Metrics (Prometheus/Grafana):**
  - Counter: `inbox_items_enriched_total` (label: `result`=`high_confidence`|`review_required`|`low_confidence`|`failed`).
  - Counter: `inbox_items_materialized_total` (label: `source`=`auto`|`manual`).
  - Histogram: `enrichment_confidence_scores`.
  - Histogram: `enrichment_processing_duration_seconds`.

### 5.2. QA Acceptance Criteria

- **High-Confidence Scenario:**
  1. Capture a clear, unambiguous task (e.g., "Remind me to call the dentist tomorrow at 2pm").
  2. Verify the inbox item transitions `captured` -> `enriching` -> `auto_materialized` within ~5 seconds.
  3. Verify a new task appears in the Task list with the correct title, description, and due date.
  4. Verify the UI shows a non-intrusive "Task created" notification.

- **Medium-Confidence Scenario:**
  1. Capture a slightly ambiguous task (e.g., "look into the new project sometime next week").
  2. Verify the item transitions `captured` -> `enriching` -> `enriched`.
  3. Verify the item appears in the Inbox Feed for manual review.
  4. Verify the user can open, edit, and materialize it successfully.

- **LLM Failure Scenario:**
  1. Manually simulate an LLM API failure (e.g., by using an invalid API key).
  2. Capture any task.
  3. Verify the item transitions `captured` -> `enriching` -> `failed`.
  4. Verify the UI shows an error and allows the user to trigger a retry.

- **Deterministic Fallback:**
  1. Verify that a user can open the `MaterializeModal` for *any* item in the `enriched` state and manually create a task, regardless of its confidence score.

---

## 6. Implementation Sequence for Developer

1.  **Data Models:**
    - Add `AUTO_MATERIALIZED` to the `InboxItemStatus` enum.
    - Create the `EnrichedTaskDraft` Pydantic schema in `opti/domains/inbox/schemas.py`.

2.  **LLM Prompt Engineering:**
    - Update the prompt sent to the LLM service to request the new JSON structure, including the confidence object. Instruct the model on how to derive the score and `can_auto_materialize` flag.

3.  **Service Layer:**
    - Modify `InboxService.enrich_item()` to implement the new decision gate logic based on the confidence score from the LLM response.
    - Update the `materialize_item()` method signature to accept the `is_auto` flag and set the correct final status.

4.  **Logging & Metrics:**
    - Add the structured logging and metrics as defined in the Observability section.

5.  **Frontend (UI):**
    - Update the Inbox Feed component to correctly handle the new `auto_materialized` status (e.g., filter it out by default, similar to `materialized`).
    - Add logic to display a toast notification when a task is auto-created.
    - (Optional) Enhance the `MaterializeModal` to visually indicate low-confidence fields for items needing review.

---

## 7. Non-Goals for Phase 7b

- **No Complex LLM Chains or Agents:** The enrichment process remains a single, stateless LLM call.
- **No User-Configurable Thresholds:** The confidence thresholds will be hardcoded constants for now.
- **No Real-time UI updates via WebSockets:** Continue using the existing polling mechanism. Real-time updates are a separate workstream.
- **No "Correction Feedback Loop" for the LLM:** We will not be implementing a mechanism to feed user corrections back to fine-tune the model in this phase.
- **No broad refactoring:** All changes should be localized to the Inbox domain.
