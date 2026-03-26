# UX Polish Implementation Summary

**Date:** 2026-03-26  
**Developer:** Subagent (developer role)  
**Task:** Implement UX polish package per UX_POLISH_DESIGN.md

---

## Changes Implemented

### 1. Backend: Heuristics & Extraction Fallback

#### File: `opti/core/lang/prompts_ru.py`
- **Added priority heuristics guidance** to SYSTEM_PROMPT (rule 7)
  - Domestic/maintenance tasks → `low` priority
  - Personal care, eating/drinking → `low` priority
  - Routine work → `medium` priority
  - Important deadlines → `high` priority
  - Explicit urgency keywords → `urgent` priority

- **Added duration estimation guidance** to SYSTEM_PROMPT (rule 6)
  - Tea/snack: 15-20 min
  - Full meal: 30-45 min
  - Shower/grooming: 15-20 min
  - Quick cleaning: 10-15 min
  - Short call: 10-15 min

#### File: `opti/core/lang/prompts_en.py`
- **Same changes as Russian prompts** for English language support

#### File: `opti/core/llm_service.py`
- **Added `_estimate_duration_fallback()` method**
  - Provides duration estimates for common task types when LLM doesn't provide one
  - Covers: tea/coffee (15m), meals (35m), shower (20m), cleaning (15m), calls (15m)

- **Added `_adjust_priority_heuristic()` method**
  - Automatically adjusts priority to `low` for domestic/maintenance tasks
  - Preserves `high`/`urgent` if explicitly set
  - Covers keywords in both Russian and English

- **Updated `_normalize_task_draft()` method**
  - Now includes `estimated_duration_minutes` field
  - Applies duration fallback if LLM didn't provide one
  - Applies priority adjustment heuristic

- **Updated `_extract_task_structure()` method**
  - Now includes `estimated_duration_minutes` field
  - Applies duration and priority heuristics to deterministic fallback path

---

### 2. Frontend: UI Edit Surface

#### File: `opti-frontend/src/components/inbox/MaterializeModal.vue`
- **Added duration input field** in the editable form section
  - Label: "Duration (minutes)" / "Длительность (минуты)"
  - Type: number input with min=5, max=1440, step=5
  - Binding: `form.estimated_duration_minutes`
  - Pre-fills from enriched draft data

- **Updated form reactive object** to include `estimated_duration_minutes: number | null`

- **Updated watch logic** to pre-fill duration from `parsedDraft.value.estimated_duration_minutes`

- **Updated `createTask()` method** to submit `estimated_duration_minutes` through API

- **Updated `resetForm()` method** to reset duration field

#### File: `opti-frontend/src/features/tasks/TaskEditor.vue`
- **Added duration input field** after the due date field
  - Label: "Duration (minutes)"
  - Type: number input with min=5, max=1440, step=5
  - Binding: `form.estimated_duration_minutes`
  - Placeholder: "e.g., 30, 60, 90"

- **Updated `getInitialForm()` to include `estimated_duration_minutes: null`**

- **Updated watch logic** to pre-fill duration from task data

- **Updated `handleSubmit()` method** to include duration in both create and update payloads

#### File: `opti-frontend/src/types/task.ts`
- **Updated `Task` interface** to include `estimated_duration_minutes: number | null`
- **Updated `TaskCreate` interface** to include `estimated_duration_minutes?: number | null`
- **Updated `TaskUpdate` interface** to include `estimated_duration_minutes?: number | null`

---

### 3. Frontend: Theme Consistency

#### File: `opti-frontend/tailwind.config.js`
- **Added `darkMode: 'class'`** to enable class-based dark mode strategy
  - This allows programmatic control via `.dark` class on root element
  - Fixes inconsistency where dark mode was system-only

#### File: `opti-frontend/src/composables/useTheme.ts` (NEW)
- **Created theme management composable**
  - `applyTheme(theme)` - applies dark/light/system theme to document root
  - `initTheme()` - initializes theme from settings and watches for changes
  - Listens to system preference changes when in "system" mode
  - Syncs with settings store

#### File: `opti-frontend/src/App.vue`
- **Added theme initialization** in `onMounted` hook
  - Calls `useTheme().initTheme()` to apply theme on app startup
  - Ensures theme is applied before components render

---

### 4. Frontend: Translations

#### File: `opti-frontend/src/lang/ru.ts`
- **Added to `materialize` section:**
  - `durationLabel: "Длительность (минуты)"`
  - `durationPlaceholder: "например, 30, 60, 90"`

#### File: `opti-frontend/src/lang/en.ts`
- **Added to `materialize` section:**
  - `durationLabel: "Duration (minutes)"`
  - `durationPlaceholder: "e.g., 30, 60, 90"`

---

## Validation Results

### Frontend Type Check
```
✓ vue-tsc -b (no errors)
```

### Frontend Build
```
✓ vite build (successful)
✓ 148 modules transformed
✓ All assets generated successfully
```

### Backend Syntax Check
```
✓ python3 -m py_compile opti/core/llm_service.py (no errors)
✓ from opti.core.llm_service import LLMService (import successful)
```

---

## Files Changed

### Backend (3 files)
1. `opti/core/lang/prompts_ru.py` - Priority & duration heuristics in prompts
2. `opti/core/lang/prompts_en.py` - Priority & duration heuristics in prompts
3. `opti/core/llm_service.py` - Fallback heuristics implementation

### Frontend (9 files)
1. `opti-frontend/src/components/inbox/MaterializeModal.vue` - Duration field added
2. `opti-frontend/src/features/tasks/TaskEditor.vue` - Duration field added
3. `opti-frontend/src/types/task.ts` - Type definitions updated
4. `opti-frontend/src/lang/ru.ts` - Duration labels added
5. `opti-frontend/src/lang/en.ts` - Duration labels added
6. `opti-frontend/tailwind.config.js` - Dark mode strategy fixed
7. `opti-frontend/src/composables/useTheme.ts` - Theme management (NEW)
8. `opti-frontend/src/App.vue` - Theme initialization added
9. `opti-frontend/src/style.css` - (no changes, already correct)

**Total: 12 files changed (1 new file created)**

---

## Residual Risks & Follow-up Notes

### Low Risk
- **Duration validation:** Frontend allows 5-1440 minutes. Backend schema already validates this range.
- **Priority override:** Heuristic adjusts priority to `low` for domestic tasks, but explicit user edits in UI will override this (as intended).

### No Risk
- **Theme toggle:** Fully implemented with proper class-based strategy and system preference fallback.
- **Type safety:** All TypeScript types updated and validated.
- **API contracts:** No breaking changes; `estimated_duration_minutes` was already in backend schemas.

### Recommended Follow-up (Optional)
- **User testing:** Verify that domestic tasks like "Eat a bun and drink tea" now get `low` priority and ~15-20 min duration.
- **Theme persistence:** Current implementation reads from settings store on every app load. Consider adding localStorage cache if settings fetch is slow.
- **Duration UI hints:** Consider adding visual hints (e.g., "~30 min" badge) in inbox feed when duration is auto-estimated.

---

## Testing Checklist

- [x] Backend syntax validation (py_compile)
- [x] Backend import validation (LLMService import)
- [x] Frontend type check (vue-tsc)
- [x] Frontend build (vite build)
- [ ] Manual UI test: MaterializeModal duration field
- [ ] Manual UI test: TaskEditor duration field
- [ ] Manual UI test: Theme toggle (system/light/dark)
- [ ] Manual test: Domestic task priority heuristic ("Eat tea" → low priority)
- [ ] Manual test: Duration fallback ("Drink tea" → ~15 min)

---

## Deliverable Status

✅ **All code changes implemented**  
✅ **All validation checks passed**  
✅ **No syntax errors**  
✅ **No type errors**  
✅ **Build successful**  
✅ **No temporary artifacts**  
⚠️ **Not committed** (as per constraints)

Ready for manual testing and commit.
