# PHASE 8: Habits Tracking

_Status: Proposed_

**Purpose**: To introduce a robust, simple, and adaptive habit system into Opti. This phase focuses on core habits, deterministic streak logic, and supportive behavior (rewards and simplification) that helps the user build consistency without burnout.

This plan is grounded in the principles of `HABIT_AGENT.md` and is designed to integrate tightly with existing daily review and planning workflows.

---

## 1. Core Problem

Opti currently lacks a first-class habit loop. While tasks and calendar events are managed, recurring personal behaviors (exercise, meditation, planning, sleep) are not tracked in a way that creates continuity and feedback.

Without a dedicated habit system:
- The user cannot see momentum over time.
- Recovery periods are not handled gracefully.
- The planner cannot adapt expectations based on behavioral consistency.

## 2. Product Vision

### Core Intent
Implement a deterministic, rolling habit engine that tracks core behaviors, supports consistency through streak logic, and adapts expectations based on user load.

### Core Habits in Scope
-   `exercise`
-   `meditation`
-   `day_planning`
-   `sleep`

### User Experience Goal
1. User can mark habits as done with minimal friction.
2. The system tracks and displays streaks clearly.
3. During overload or recovery periods, the system automatically shifts into simplify mode.
4. After stable performance, the system allows light bonuses and gradual target restoration.
5. Habit performance is surfaced in daily and weekly reviews.

### Architectural Principles
1.  **Rules-First Streak Logic**: Streak outcomes are deterministic (`increment`, `preserve`, `break`), not probabilistic.
2.  **Supportive, Not Punitive**: Simplify mode protects the user during overload.
3.  **No Gamification Theater**: Reward logic remains operational and tied to planning behavior.
4.  **Review Integration**: Habit data becomes part of daily/weekly insight, not an isolated dashboard.

---

## 3. Staged Implementation

### Stage 0: Design & Contracts

**Goal**: Define habit entities, event schemas, and streak/reward/simplify policies.

**Deliverables**:
-   Habit model and status enums.
-   Event ingestion contract for daily habit updates.
-   Deterministic streak transition matrix for each core habit.
-   Reward and simplify policy definitions.

### Stage 1: Backend - Habit Domain Foundation

**Goal**: Introduce backend schema and repository/service layer for habit tracking.

**Deliverables**:
-   New tables:
    -   `habits`
    -   `habit_events`
    -   `habit_streaks`
    -   `habit_daily_state` (optional summarized projection)
-   Repository methods for writing events and reading streak state.
-   `HabitService` for evaluating daily habit outcomes.
-   Unit tests for streak rules and event processing.

### Stage 2: Backend - Reward & Simplify Logic

**Goal**: Implement adaptive behavior based on streak stability and overload signals.

**Deliverables**:
-   Reward behavior outputs:
    -   `maintain`
    -   `allow_light_bonus`
    -   `restore_normal_target`
    -   `increase_capacity_carefully`
-   Simplify behavior outputs:
    -   `none`
    -   `minimum_viable_mode`
    -   `maintenance_only_mode`
    -   `recovery_protection_mode`
-   Policy engine that computes reward/simplify state after each day.
-   Integration with existing daily context signals (e.g., energy/scenario state).

### Stage 3: Frontend - Habit Surfaces

**Goal**: Expose habits in a way that is simple and integrated with existing pages.

**Deliverables**:
-   Habit panel on Dashboard or Daily Review page with one-tap check actions.
-   Streak indicators for each core habit.
-   Visual badge or status indicator for current simplify/reward mode.
-   Habit history view for last 7-30 days.

### Stage 4: Review & Planner Integration

**Goal**: Ensure habit signals influence daily reflection and planning decisions.

**Deliverables**:
-   Daily review includes habit completion summary and simplify/reward context.
-   Weekly review includes streak trends and habit stability summary.
-   Planner input can consume simplify mode to reduce expected load when needed.
-   No direct planner mutation from LLM; only deterministic consumption of habit signals.

---

## 4. Contracts & Schemas

### Habit Event Schema
```json
{
  "habit_id": "exercise",
  "day_key": "2026-03-25",
  "status": "done",
  "value": 1,
  "unit": "session",
  "source": "manual",
  "idempotency_key": "habit_exercise_2026_03_25"
}
```

### Habit Streak Schema
```json
{
  "habit_id": "exercise",
  "current_streak_days": 4,
  "best_streak_days": 9,
  "last_success_day_key": "2026-03-25"
}
```

### Daily Habit Summary
```json
{
  "day_key": "2026-03-25",
  "completed_count": 3,
  "partial_count": 1,
  "missed_count": 0,
  "reward_behavior": "allow_light_bonus",
  "simplify_policy": "none"
}
```

---

## 5. Testing Requirements

### Unit Tests
-   Habit event validation.
-   Streak transition logic by habit type.
-   Reward policy transitions after stable periods.
-   Simplify policy transitions on bad days and recovery days.

### Integration Tests
-   Daily habit run writes events and updates streaks correctly.
-   Habit summaries appear in review endpoints.
-   Planner receives simplify mode signals when appropriate.

### Frontend Tests
-   Habit check-in component behavior.
-   Correct rendering of streak and mode indicators.
-   Error and loading states for habit actions.

---

## 6. Success Criteria

-   Core habits are trackable with minimal user friction.
-   Streak behavior is deterministic, predictable, and transparent.
-   Simplify mode activates correctly during overload/recovery and reduces pressure.
-   Reward behavior activates only after demonstrated stability.
-   Habit outcomes are integrated into daily/weekly review and influence planning context safely.
-   Existing task/calendar functionality remains unaffected.
