# UX Polish Fix Package: Duration Edit & Theme Consistency

## 1. Heuristics & AI Quality Update

### Problem 1: Priority Heuristics
Simple domestic/maintenance tasks like "Eat a bun and drink tea" are currently getting "medium" priority. This clutters the high-importance view.

**Design Change:**
Update `opti/core/llm_service.py` (and potentially language-specific prompt instructions) to explicitly treat "maintenance", "rest", "domestic", and "simple consumption" tasks as `low` priority unless "urgent" keywords are present.

**Criteria for `low` priority:**
- Common domestic chores (cleaning, washing, organizing)
- Personal care (shower, grooming, rest)
- Eating/Drinking (breakfast, tea, snack)
- Entertainment/Relaxation (watch movie, read for fun)

### Problem 2: Default Duration Fallback
Recognizable simple tasks get `null` duration, making it harder to schedule them in gaps.

**Design Change:**
Implement a "Task Duration Estimator" heuristic in `opti/core/llm_service.py` that provides fallbacks for common activity types if the LLM doesn't provide one:
- **Food/Drink (tea, snack):** 15-20m
- **Full Meal (lunch, dinner):** 30-45m
- **Domestic Quick-Fix (trash, quick clean):** 10-15m
- **Personal Care (shower):** 20m
- **Check/Call (short sync):** 10m

**Implementation Note:** 
Update the `SYSTEM_PROMPT` in `opti/core/lang/prompts_*.py` with explicit guidance: "For simple domestic or personal tasks like eating, drinking tea, or taking a shower, estimate 15-30 minutes if not specified."

---

## 2. UI Contract Extensions

### `estimated_duration_minutes` Field
Both `MaterializeModal` and `TaskEditor` need to allow editing the duration.

**Frontend Types (`opti-frontend/src/types/task.ts` & `inbox.ts`):**
- Ensure `estimated_duration_minutes` is present (verified: it is).

**Component: `MaterializeModal.vue`**
- Add a new input field in the "Editable Form Fields" section.
- **Label:** `t.materialize.durationLabel` (e.g., "Duration (minutes)")
- **Input Type:** Number
- **Step:** 5 (minutes)
- **Binding:** `form.estimated_duration_minutes`
- **Initial Value:** Pre-filled from `parsedDraft.value.estimated_duration_minutes` (from enriched JSON).

**Component: `TaskEditor.vue`**
- Add a new input field in the grid (maybe alongside Priority/Status or as a new row).
- **Label:** "Duration (min)"
- **Binding:** `form.estimated_duration_minutes`

---

## 3. Theme Strategy

### Problem: Dark Mode Inconsistency
`MaterializeModal` and `SettingsForm` use explicit `dark:bg-gray-800` and `dark:text-white` classes. If the app's root doesn't have the `.dark` class, these styles are ignored—UNLESS the user's system preference is dark AND Tailwind is configured with `media` strategy.

**Investigation:**
The current `SettingsForm.vue` has a theme switcher (System/Light/Dark). The issue is twofold:
1. `tailwind.config.js` does not specify a `darkMode` strategy, so it defaults to `media` (system preference). This means `dark:` classes are applied regardless of the UI toggle if the system is in dark mode, but NOT if the UI is toggled manually without the `.dark` class on a parent.
2. There is no central logic applying the `.dark` class to the `<html>` element based on the `theme` setting.

**Design Recommendation:**
1. **Tailwind Config:** Set `darkMode: 'class'` in `tailwind.config.js`.
2. **Sync Logic:** Implement a `useTheme` composable or update `App.vue` to watch `settingsStore.settingsMap['theme']` and apply the `.dark` class to `document.documentElement`.
3. **Alignment:**
   - If the site is intended to be "Light Only" for now: Remove `dark:` classes from `MaterializeModal` and `SettingsForm`.
   - If the site supports Dark Mode (preferred): The current components are "Dark Mode Ready" but appear dark in a light site because the system preference is likely dark while the site lacks the proper toggle logic. Implementing the class-based toggle will fix the inconsistency.

---

## 4. Deliverable Summary for Developer

| Task | Location | Action |
| :--- | :--- | :--- |
| **Priority Prompt** | `opti/core/lang/prompts_*.py` | Update instructions to mark domestic tasks as `low` |
| **Duration Prompt** | `opti/core/lang/prompts_*.py` | Update instructions to provide 15-30m estimates for simple tasks |
| **Materialize UI** | `MaterializeModal.vue` | Add number input for `estimated_duration_minutes` |
| **Task Editor UI** | `TaskEditor.vue` | Add number input for `estimated_duration_minutes` |
| **Tailwind Config** | `tailwind.config.js` | Add `darkMode: 'class'` |
| **Theme Toggle** | `App.vue` + new composable | Implement `useTheme` composable to sync settings → `.dark` class on `<html>` |
| **Translation** | `lang/*.ts` | Add `durationLabel`, `durationPlaceholder` to `materialize` section |

---

## 5. Detailed Implementation Guidance

### 5.1 Priority Heuristics (Backend)

**File:** `opti/core/lang/prompts_en.py` and `prompts_ru.py`

**Change:** Update `SYSTEM_PROMPT` to include explicit guidance on priority assignment:

```python
# Add to the rules section:
7. Assign priority based on task type:
   - "low": domestic chores (cleaning, organizing), personal care (shower, grooming), 
     eating/drinking (tea, snack, meal), entertainment, rest
   - "medium": routine work tasks, errands, general planning
   - "high": important deadlines, critical work, urgent errands
   - "urgent": explicit urgency keywords (asap, срочно, немедленно, urgent)
```

### 5.2 Duration Estimation (Backend)

**File:** `opti/core/lang/prompts_en.py` and `prompts_ru.py`

**Change:** Update `SYSTEM_PROMPT` to include duration guidance:

```python
# Add to the rules section:
8. Estimate duration for common tasks if not explicitly stated:
   - Quick tasks (tea, snack, check email): 10-15 minutes
   - Meals (breakfast, lunch, dinner): 30-45 minutes
   - Personal care (shower, grooming): 15-20 minutes
   - Short calls/meetings: 15-30 minutes
   - If uncertain, leave as null rather than guessing
```

### 5.3 MaterializeModal Duration Field (Frontend)

**File:** `opti-frontend/src/components/inbox/MaterializeModal.vue`

**Location:** Add after the "Due Date Input" div (around line 115-125)

```vue
<!-- Duration Input -->
<div>
  <label for="estimated_duration" class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
    {{ t.materialize.durationLabel }}
  </label>
  <input
    id="estimated_duration"
    v-model.number="form.estimated_duration_minutes"
    type="number"
    min="5"
    max="1440"
    step="5"
    class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:outline-none focus:ring-blue-500 focus:border-blue-500 bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
    :placeholder="t.materialize.durationPlaceholder"
  />
</div>
```

**Script changes:** Add `estimated_duration_minutes` to the form reactive object and watch logic:

```typescript
const form = reactive<{
  title: string;
  description: string;
  priority: TaskPriority;
  due_date: string;
  estimated_duration_minutes: number | null;
}>({
  title: '',
  description: '',
  priority: 'medium',
  due_date: '',
  estimated_duration_minutes: null
});

// In the watch for parsedDraft:
if (parsedDraft.value) {
  form.title = parsedDraft.value.title || newItem.text;
  form.description = parsedDraft.value.description || '';
  form.priority = parsedDraft.value.priority || 'medium';
  form.estimated_duration_minutes = parsedDraft.value.estimated_duration_minutes || null;
  if (parsedDraft.value.due_date) {
    form.due_date = new Date(parsedDraft.value.due_date).toISOString().split('T')[0];
  }
}

// In createTask:
await inboxStore.materializeItem(props.item.id, {
  title: form.title.trim(),
  description: form.description.trim() || null,
  priority: form.priority,
  due_date: form.due_date ? new Date(form.due_date).toISOString() : null,
  estimated_duration_minutes: form.estimated_duration_minutes
});
```

### 5.4 TaskEditor Duration Field (Frontend)

**File:** `opti-frontend/src/features/tasks/TaskEditor.vue`

**Location:** Add after the "Due Date" input (around line 65-75)

```vue
<div>
  <label for="estimated_duration" class="block text-sm font-medium text-gray-700">Duration (minutes)</label>
  <input
    id="estimated_duration"
    v-model.number="form.estimated_duration_minutes"
    type="number"
    min="5"
    max="1440"
    step="5"
    class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
    placeholder="e.g., 30, 60, 90"
  />
</div>
```

**Script changes:** Add to form initialization and watch:

```typescript
const getInitialForm = () => ({
  title: '',
  description: '',
  status: 'pending' as const,
  priority: 'medium' as const,
  due_date: '',
  estimated_duration_minutes: null as number | null
});

// In watch(currentTask):
if (task) {
  Object.assign(form, {
    title: task.title,
    description: task.description ?? '',
    status: task.status,
    priority: task.priority,
    due_date: task.due_date ? toDateTimeLocal(task.due_date) : '',
    estimated_duration_minutes: task.estimated_duration_minutes ?? null
  });
}

// In handleSubmit for both create and update:
const payload = {
  title: form.title.trim(),
  description: form.description.trim() || null,
  status: form.status,
  priority: form.priority,
  due_date: normalizeDueDate(form.due_date),
  estimated_duration_minutes: form.estimated_duration_minutes
};
```

### 5.5 Theme Toggle Implementation (Frontend)

**File:** `opti-frontend/tailwind.config.js`

```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}"
  ],
  darkMode: 'class', // ADD THIS LINE
  theme: {
    extend: {},
  },
  plugins: [],
}
```

**File:** `opti-frontend/src/composables/useTheme.ts` (NEW FILE)

```typescript
import { watch } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { SETTING_KEYS } from '@/types/settings'

export function useTheme() {
  const settingsStore = useSettingsStore()

  const applyTheme = (theme: string) => {
    const root = document.documentElement
    
    if (theme === 'dark') {
      root.classList.add('dark')
    } else if (theme === 'light') {
      root.classList.remove('dark')
    } else if (theme === 'system') {
      // Use system preference
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
      if (prefersDark) {
        root.classList.add('dark')
      } else {
        root.classList.remove('dark')
      }
    }
  }

  const initTheme = async () => {
    await settingsStore.fetchSettings()
    const theme = settingsStore.getSetting(SETTING_KEYS.THEME, 'system')
    applyTheme(theme)

    // Watch for theme changes
    watch(
      () => settingsStore.getSetting(SETTING_KEYS.THEME, 'system'),
      (newTheme) => {
        applyTheme(newTheme)
      }
    )

    // Listen for system preference changes when in system mode
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
      const currentTheme = settingsStore.getSetting(SETTING_KEYS.THEME, 'system')
      if (currentTheme === 'system') {
        applyTheme('system')
      }
    })
  }

  return {
    initTheme,
    applyTheme
  }
}
```

**File:** `opti-frontend/src/App.vue`

```vue
<template>
  <div>
    <AppShell>
      <router-view />
    </AppShell>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import AppShell from '@/shell/AppShell.vue'
import { useTheme } from '@/composables/useTheme'

const { initTheme } = useTheme()

onMounted(() => {
  initTheme()
})
</script>
```

### 5.6 Translation Updates (Frontend)

**File:** `opti-frontend/src/lang/en.ts`

```typescript
// In the materialize section:
materialize: {
  title: 'Create Task from Inbox',
  // ... existing keys ...
  durationLabel: 'Duration (minutes)',
  durationPlaceholder: 'e.g., 30, 60, 90',
  // ... rest
}
```

**File:** `opti-frontend/src/lang/ru.ts`

```typescript
// In the materialize section:
materialize: {
  title: 'Создать задачу из входящих',
  // ... existing keys ...
  durationLabel: 'Длительность (минуты)',
  durationPlaceholder: 'например, 30, 60, 90',
  // ... rest
}
```
