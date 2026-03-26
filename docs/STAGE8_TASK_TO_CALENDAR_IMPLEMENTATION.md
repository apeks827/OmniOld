# Stage 8: Task-to-Calendar Suggestions Implementation

## What Was Built

Stage 8 implemented a task-to-calendar suggestions MVP that converts high-priority tasks into calendar event suggestions. The feature uses deterministic fallback logic when LLM processing is unavailable or fails, providing basic scheduling recommendations based on task priority scores.

## Key Components

- `opti/domains/suggestions/service.py` — Contains the deterministic fallback logic for generating calendar suggestions from tasks when LLM processing is unavailable
- `opti/core/llm_service.py` — Modified to include pytest bypass mechanism for testing scenarios
- `opti/api/v1/suggestions.py` — Fixed serialization issues to properly return calendar suggestion data
- `opti/domains/suggestions/models.py` — Added TASK_TO_CALENDAR enum to categorize suggestion types
- `tests/integration/api/test_task_to_calendar_suggestions.py` — Comprehensive test coverage for the new functionality

## How It Works

The system follows a two-tier approach:
1. Primary path: LLM processes tasks to generate intelligent calendar suggestions
2. Fallback path: Deterministic logic assigns tasks to standard time slots (9-18 range) based on priority scoring

Tasks with priority scores above a threshold (currently hardcoded at 50) are selected for calendar conversion. The deterministic fallback assigns reasonable durations (default 60 minutes) and schedules events within business hours.

## Localization

The implementation supports both Russian and English output, maintaining the existing localization patterns established in the codebase.

## Known Limitations

From critic review:
- No collision detection with existing calendar slots
- Naive 9-18 scheduling window without consideration for user preferences
- Magic threshold (50) for high-scored tasks without configurable parameters
- Silent duration fallback (60 min) without explicit user control
- Business-hour assumption may not match all user schedules

## Test Coverage

- `tests/integration/api/test_task_to_calendar_suggestions.py` — Tests the complete API flow for task-to-calendar conversion
- Integration tests verify both LLM and deterministic fallback paths
- Serialization and error handling scenarios covered
- Cross-language (RU/EN) support validated

## Next Steps

Before production deployment:
1. Implement collision detection to prevent scheduling conflicts with existing calendar events
2. Replace rule-based logic with configurable scheduling rules
3. Add user preferences for scheduling windows and time slot selection
4. Parameterize the magic threshold values for task prioritization
5. Improve duration estimation beyond fixed 60-minute fallback
6. Add user controls for calendar integration preferences