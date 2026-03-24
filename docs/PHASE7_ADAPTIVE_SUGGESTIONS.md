# PHASE 7: Adaptive Suggestions

_Status: Proposed_

**Purpose**: To evolve Opti's suggestion engine from simple notifications to an intelligent, evidence-based guidance layer. This plan aims to help the user understand execution drift, propose adaptations, and generate proactive task candidates based on recurring patterns of friction.

This plan aligns with the `LLM_ADAPTIVE_GUIDANCE_EXECUTION_PLAN.md` and focuses on making the system's "intelligence" observable, actionable, and grounded in real data.

---

## 1. Core Problem

Currently, Opti provides basic AI suggestions, but these can feel disconnected from the user's daily execution reality. The system doesn't explain *why* a day wasn't closed or *why* a certain plan is proposed. This lack of transparency can lead to a drop in user trust.

The system needs to move beyond simple summaries and into **adaptive explanation and bounded proposals**.

## 2. Product Vision

### Core Intent
Build an **Adaptive Guidance Layer** that explains what happened, why it happened, and proposes what to change next, based on real evidence.

### User Experience Goal
1. User receives an evening review that explains why their day wasn't fully completed (e.g., "Overestimated capacity for focus-heavy work").
2. The system proposes concrete adaptations for the next day (e.g., "Schedule a 2-hour buffer block tomorrow afternoon").
3. Recurring failures are identified and converted into task candidates (e.g., "Repeatedly missing morning meditation; suggest splitting into a 5-minute 'minimum viable' task").
4. The system provides evidence-based growth signals when the user has capacity for more (e.g., "Consistently completing early; suggest advancing goal 'Project X'").

### Architectural Principles
The adaptive guidance layer will follow these non-negotiable rules:
1.  **Explanation & Proposals Only**: The system can explain and propose, but it never silently mutates domain truth (tasks, habits, goals).
2.  **Evidence-Based**: All explanations and proposals must be grounded in persisted evidence (e.g., plan completion status, carryover counts, energy levels).
3.  **Typed Contracts**: Suggestions and explanations are modeled as structured data, not free-floating prose.
4.  **Deterministic Acceptance**: Any proposal that results in a state change must pass through a deterministic validation and user-acceptance layer.

---

## 3. Staged Implementation

### Stage 0: Design & Contracts

**Goal**: Define the structured data contracts for explanations and suggestions.

**Deliverables**:
-   Finalized schemas for `ExecutionExplanation`, `AdaptationCandidate`, and `TaskCandidate`.
-   A taxonomy of common "bottlenecks" (e.g., `capacity_mismatch`, `focus_fragmentation`).
-   Defined set of "candidate kinds" for adaptations (e.g., `reduce_scope`, `schedule_buffer`).

### Stage 1: Backend - Plan Explanation Service

**Goal**: Implement a service that analyzes plan completion and explains execution drift.

**Deliverables**:
-   A service that compares the initial day plan with the final execution state.
-   It identifies primary bottlenecks using a combination of deterministic rules and bounded LLM analysis.
-   The resulting `ExecutionExplanation` is stored as metadata on the daily review record.
-   Unit tests for the analysis and explanation generation.

### Stage 2: Backend - Adaptation Candidate Generator

**Goal**: Create a system that proposes bounded changes to the user's habits, tasks, or goals based on execution drift.

**Deliverables**:
-   A generator service that consumes `ExecutionExplanation` and other persisted evidence.
-   It produces a list of `AdaptationCandidate` proposals for the user.
-   Each proposal includes a `reason_summary` and `evidence_refs` linking it to real data.
-   Integration tests to ensure proposals are relevant and grounded.

### Stage 3: Backend - Task Candidate Generator from Friction

**Goal**: Proactively suggest new tasks based on repeated patterns of friction.

**Deliverables**:
-   A service that identifies recurring carryovers, deferred tasks, and friction points in reviews.
-   It generates `TaskCandidate` proposals (e.g., "Setup task: organize workspace" if focus is repeatedly blocked).
-   Each proposal is deduplicated and validated before being presented to the user.
-   The generator includes a "growth signal" detection mechanism to suggest upward pressure when evidence supports it.

### Stage 4: Frontend - Suggestions UI

**Goal**: Integrate adaptive suggestions and explanations into the Opti UI.

**Deliverables**:
-   Updated Daily and Weekly Review pages to display the `ExecutionExplanation`.
-   A new "Suggestions Queue" or integrated cards to present `AdaptationCandidate` and `TaskCandidate` proposals.
-   Single-action buttons (e.g., "Accept," "Dismiss") for each proposal.
-   A "Reasoning" or "Evidence" toggle for each suggestion to show the underlying data and explanation.

---

## 4. Contracts & Schemas

### Execution Explanation Schema
```json
{
  "summary_text": "...",
  "primary_bottleneck": "capacity_mismatch",
  "contributing_factors": ["unexpected_meetings", "low_energy_afternoon"],
  "evidence_refs": ["task_123_deferred", "energy_log_2026_03_25"]
}
```

### Adaptation Candidate Schema
```json
{
  "candidate_kind": "reduce_scope",
  "target_ref": "goal_456",
  "proposed_change": "Focus on only 2 high-priority tasks tomorrow",
  "reason_summary": "Recent drift suggests current scope is unrealistic for current energy levels",
  "acceptance_required": true
}
```

---

## 5. Success Criteria

-   The system provides a clear, evidence-based explanation for why a day wasn't closed.
-   User trust in suggestions increases because they are clearly linked to recent execution reality.
-   The system proactively identifies and proposes solutions for recurring friction points.
-   All AI-driven proposals are presented as bounded candidates, with no silent mutation of the user's data.
-   The implementation remains fully functional, with deterministic fallbacks, if the LLM-based analysis is unavailable.
