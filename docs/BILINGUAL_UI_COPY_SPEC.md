# Bilingual UI Copy Specification for Opti

**Status:** Design Deliverable  
**Date:** 2025-03-25  
**Author:** ui-designer (subagent)  
**Context:** Phase 7a/7b task capture, inbox, and materialization flows

---

## Executive Summary

This document defines bilingual UI copy (Russian primary, English secondary) for critical Opti surfaces affected by the task capture and inbox materialization workflow. All translations prioritize **semantic meaning** over literal word-by-word translation, ensuring product-grade language that feels native in both Russian and English.

**Key Principles:**
- Russian copy feels like native product language — calm, clear, actionable
- English copy is equally product-grade, not machine-translated
- Short, actionable wording suitable for UI constraints
- Meaning-preserving phrasing over literal translation
- Avoid awkward/bad labels that would confuse users

---

## 1. Task Capture / Quick Input

### QuickTaskCapture Component

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `inbox.quickCapture.placeholder` | `Что нужно сделать?` | `What needs to be done?` | Calm, open-ended. Avoids imperative tone. |
| `inbox.quickCapture.addButton` | `Добавить` | `Add` | Short, action-oriented. |
| `inbox.quickCapture.addingButton` | `Добавление...` | `Adding...` | Progressive state, not "Loading..." |
| `inbox.quickCapture.statusCapturing` | `Сохраняем...` | `Capturing...` | "Сохраняем" = "saving" feels more natural than literal "захватываем" |
| `inbox.quickCapture.statusEnriching` | `Обрабатываем...` | `Enriching...` | "Обрабатываем" = "processing" is clearer than "обогащаем" (literal "enriching") |
| `inbox.quickCapture.statusMaterializing` | `Создаём задачу...` | `Materializing...` | RU uses plain "creating task", EN keeps technical term for consistency with architecture |
| `inbox.quickCapture.successCreated` | `Задача создана!` | `Task created!` | Simple, positive confirmation |
| `inbox.quickCapture.successSavedForReview` | `Сохранено для проверки` | `Saved for review` | Neutral, not alarming. Implies user control. |
| `inbox.quickCapture.errorPrefix` | `Ошибка:` | `Failed:` | RU uses neutral "Error:", EN uses action-oriented "Failed:" |

**Tone notes:**
- Russian avoids overly technical jargon ("захват", "обогащение") in favor of everyday verbs ("сохраняем", "обрабатываем")
- English can be slightly more technical since the product is developer/power-user oriented
- Both languages keep status messages short (≤3 words when possible)

---

## 2. Inbox Feed / Item List

### InboxFeed Component

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `inbox.title` | `Входящие` | `Inbox` | Standard term, no translation issues |
| `inbox.itemCount.singular` | `элемент` | `item` | Lowercase, used in count display |
| `inbox.itemCount.plural` | `элементов` | `items` | Russian requires proper plural form |
| `inbox.refresh` | `Обновить` | `Refresh` | Action button tooltip/label |
| `inbox.loading` | `Загрузка входящих...` | `Loading inbox items...` | Specific, not generic "Loading..." |
| `inbox.errorTitle` | `Не удалось загрузить входящие` | `Failed to load inbox` | Clear failure state |
| `inbox.errorDismiss` | `Закрыть` | `Dismiss` | "Закрыть" = "close" is more natural than "отклонить" (dismiss) |
| `inbox.emptyTitle` | `Всё разобрано!` | `All caught up!` | Positive, encouraging. Literal "всё разобрано" = "everything sorted" |
| `inbox.emptyDescription` | `Входящие пусты. Добавьте новую идею через строку быстрого ввода.` | `Your inbox is empty. Capture new ideas using the quick capture bar above.` | Friendly, guides next action |

### Inbox Item Statuses

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `inbox.status.captured` | `Сохранено` | `Captured` | Past tense, neutral |
| `inbox.status.enriching` | `Обрабатывается` | `Enriching` | Progressive, indicates ongoing process |
| `inbox.status.enriched` | `Готово к проверке` | `Ready to Review` | Action-oriented, not just "Enriched" |
| `inbox.status.materialized` | `Создана задача` | `Materialized` | RU uses plain language, EN keeps technical term |
| `inbox.status.autoMaterialized` | `Создана автоматически` | `Auto-Materialized` | RU emphasizes automation, EN uses compound term |
| `inbox.status.failed` | `Ошибка` | `Failed` | Short, clear |

### Inbox Item Actions

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `inbox.action.acceptCreate` | `Принять и создать задачу` | `Accept & Create Task` | Clear two-step action |
| `inbox.action.enrich` | `Обработать` | `Enrich` | RU uses "process", EN uses technical term |
| `inbox.action.retry` | `Повторить` | `Retry` | Standard retry action |
| `inbox.action.showDetails` | `Показать детали ▼` | `Show Details ▼` | Expandable section |
| `inbox.action.hideDetails` | `Скрыть детали ▲` | `Hide Details ▲` | Collapsible section |
| `inbox.action.discard` | `Удалить` | `Discard` | RU uses "delete", EN uses "discard" (softer, reversible feel) |
| `inbox.action.discardConfirm` | `Удалить этот элемент из входящих?` | `Are you sure you want to discard this inbox item?` | Confirmation prompt |

### Inbox Item Details

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `inbox.details.enrichedDraft` | `Черновик от ИИ:` | `AI-Generated Draft:` | Clear attribution |
| `inbox.details.suggestedTitle` | `Название` | `Suggested Title` | RU omits "suggested" for brevity |
| `inbox.details.suggestedDescription` | `Описание` | `Suggested Description` | Same as above |
| `inbox.details.suggestedPriority` | `Приоритет` | `Suggested Priority` | Same as above |
| `inbox.details.suggestedDueDate` | `Срок` | `Suggested Due Date` | RU uses short "срок" (deadline) |
| `inbox.details.statusPending` | `Ожидает` | `Pending` | Task status in draft preview |

**Tone notes:**
- Russian inbox labels are shorter and more direct
- English can afford slightly longer labels due to language structure
- "Suggested" prefix in English clarifies AI-generated nature; Russian omits for UI space

---

## 3. Materialization Modal

### MaterializeModal Component

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `materialize.title` | `Создать задачу из входящих` | `Create Task from Inbox` | Modal header |
| `materialize.closeButton` | `Закрыть` | `Close` | X button tooltip |
| `materialize.originalText` | `Исходный текст` | `Original Text` | Section label |
| `materialize.noTextAvailable` | `Текст отсутствует` | `No text available` | Fallback state |
| `materialize.aiDraftTitle` | `Черновик от ИИ` | `AI-Generated Draft` | Section header |
| `materialize.editDetailsTitle` | `Редактировать детали задачи` | `Edit Task Details` | Form section header |
| `materialize.taskTitleLabel` | `Название задачи` | `Task Title` | Form field label |
| `materialize.taskTitleRequired` | `*` | `*` | Required field indicator |
| `materialize.taskTitlePlaceholder` | `Введите название задачи` | `Enter task title` | Input placeholder |
| `materialize.taskTitleError` | `Название обязательно` | `Title is required` | Validation error |
| `materialize.descriptionLabel` | `Описание` | `Description` | Form field label |
| `materialize.descriptionPlaceholder` | `Дополнительное описание задачи` | `Optional task description` | Input placeholder |
| `materialize.priorityLabel` | `Приоритет` | `Priority` | Form field label |
| `materialize.dueDateLabel` | `Срок выполнения` | `Due Date` | Form field label |
| `materialize.cancelButton` | `Отменить` | `Cancel` | Secondary action |
| `materialize.createButton` | `Принять и создать задачу` | `Accept & Create Task` | Primary action |
| `materialize.creatingButton` | `Создание...` | `Creating...` | Loading state |

**Tone notes:**
- Modal uses slightly more formal language than quick capture
- Russian "срок выполнения" is more formal than inbox's "срок" — appropriate for form context
- Both languages emphasize "Accept" action to clarify user review step

---

## 4. Task Board / Kanban

### TaskBoard Component

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `tasks.boardTitle` | `Доска задач` | `Task Board` | Page/section title |
| `tasks.refresh` | `Обновить` | `Refresh` | Refresh button tooltip |
| `tasks.loading` | `Загрузка задач...` | `Loading tasks...` | Loading state |
| `tasks.errorTitle` | `Не удалось загрузить задачи` | `Failed to load tasks` | Error state header |
| `tasks.errorDismiss` | `Закрыть` | `Dismiss` | Error dismiss button |
| `tasks.emptyTitle` | `Задач пока нет` | `No tasks yet` | Empty state header |
| `tasks.emptyDescription` | `Создайте первую задачу, чтобы начать работу.` | `Create your first task to get started with your workflow.` | Empty state description |

### Task Board Columns

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `tasks.status.pending` | `Ожидает` | `Pending` | Column header |
| `tasks.status.inProgress` | `В работе` | `In Progress` | Column header |
| `tasks.status.completed` | `Завершено` | `Completed` | Column header |
| `tasks.status.cancelled` | `Отменено` | `Cancelled` | Column header |
| `tasks.column.emptyPending` | `Нет задач в ожидании` | `No pending tasks` | Empty column state |
| `tasks.column.emptyInProgress` | `Нет задач в работе` | `No tasks in progress` | Empty column state |
| `tasks.column.emptyCompleted` | `Нет завершённых задач` | `No completed tasks` | Empty column state |
| `tasks.column.emptyCancelled` | `Нет отменённых задач` | `No cancelled tasks` | Empty column state |

**Tone notes:**
- Russian status labels are concise (1-2 words)
- "В работе" is more natural than literal "В процессе" (in process)
- Empty states use consistent pattern: "Нет [status] задач"

---

## 5. Task Priority Labels

### Priority Levels

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `priority.low` | `Низкий` | `Low` | Lowercase in dropdowns, capitalized in display |
| `priority.medium` | `Средний` | `Medium` | Default priority |
| `priority.high` | `Высокий` | `High` | Elevated priority |
| `priority.urgent` | `Срочно` | `Urgent` | Highest priority, action-oriented |

**Tone notes:**
- Russian uses adjectives ("низкий", "средний", "высокий") except for "срочно" (urgent) which is adverb for emphasis
- English uses consistent adjectives throughout
- "Срочно" feels more urgent than "ургентный" (literal urgent)

---

## 6. Settings / Language Selection

### SettingsForm Component

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `settings.title` | `Настройки` | `Settings` | Page title |
| `settings.appearance.title` | `Внешний вид` | `Appearance` | Section header |
| `settings.appearance.theme` | `Тема` | `Theme` | Theme selector label |
| `settings.theme.system` | `Системная (авто)` | `System (Auto)` | Theme option |
| `settings.theme.light` | `Светлая` | `Light` | Theme option |
| `settings.theme.dark` | `Тёмная` | `Dark` | Theme option |
| `settings.notifications.title` | `Уведомления` | `Notifications` | Section header |
| `settings.notifications.enable` | `Включить уведомления` | `Enable notifications` | Toggle label |
| `settings.language.title` | `Язык` | `Language` | Section header |
| `settings.language.label` | `Язык интерфейса` | `Language` | Language selector label |
| `settings.language.russian` | `Русский` | `Russian` | Language option (native name) |
| `settings.language.english` | `English` | `English` | Language option (native name) |
| `settings.dateTime.title` | `Дата и время` | `Date & Time` | Section header |
| `settings.dateTime.dateFormat` | `Формат даты` | `Date Format` | Date format selector label |
| `settings.dateTime.timeFormat` | `Формат времени` | `Time Format` | Time format selector label |
| `settings.timeFormat.24h` | `24-часовой` | `24-hour` | Time format option |
| `settings.timeFormat.12h` | `12-часовой (AM/PM)` | `12-hour (AM/PM)` | Time format option |

**Tone notes:**
- Settings use more formal/technical language than task capture
- Language names shown in native form (Русский, English) for clarity
- Russian uses adjectives for theme names ("светлая", "тёмная") to match "тема" (feminine noun)

---

## 7. Common UI Elements

### Buttons & Actions

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `common.save` | `Сохранить` | `Save` | Primary save action |
| `common.cancel` | `Отменить` | `Cancel` | Cancel/dismiss action |
| `common.delete` | `Удалить` | `Delete` | Destructive action |
| `common.edit` | `Редактировать` | `Edit` | Edit action |
| `common.close` | `Закрыть` | `Close` | Close modal/dialog |
| `common.confirm` | `Подтвердить` | `Confirm` | Confirmation action |
| `common.back` | `Назад` | `Back` | Navigation back |
| `common.next` | `Далее` | `Next` | Navigation forward |
| `common.done` | `Готово` | `Done` | Completion action |

### Loading States

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `common.loading` | `Загрузка...` | `Loading...` | Generic loading |
| `common.saving` | `Сохранение...` | `Saving...` | Save in progress |
| `common.processing` | `Обработка...` | `Processing...` | Generic processing |
| `common.pleaseWait` | `Подождите...` | `Please wait...` | Longer operation |

### Empty States

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `common.noData` | `Нет данных` | `No data` | Generic empty state |
| `common.noResults` | `Ничего не найдено` | `No results` | Search/filter empty state |
| `common.comingSoon` | `Скоро` | `Coming soon` | Feature placeholder |

### Error States

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `common.error` | `Ошибка` | `Error` | Generic error |
| `common.errorOccurred` | `Произошла ошибка` | `An error occurred` | Generic error message |
| `common.tryAgain` | `Попробовать снова` | `Try again` | Retry action |
| `common.contactSupport` | `Обратитесь в поддержку` | `Contact support` | Escalation message |

### Validation Messages

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `validation.required` | `Обязательное поле` | `This field is required` | Required field error |
| `validation.invalidFormat` | `Неверный формат` | `Invalid format` | Format validation error |
| `validation.tooShort` | `Слишком короткое значение` | `Value is too short` | Min length error |
| `validation.tooLong` | `Слишком длинное значение` | `Value is too long` | Max length error |

---

## 8. Time & Date Formatting

### Relative Time

| Key | Russian (RU) | English (EN) | Notes |
|-----|--------------|--------------|-------|
| `time.justNow` | `только что` | `just now` | <1 minute ago |
| `time.minutesAgo` | `{n} мин назад` | `{n}m ago` | Minutes ago (abbreviated) |
| `time.hoursAgo` | `{n} ч назад` | `{n}h ago` | Hours ago (abbreviated) |
| `time.daysAgo` | `{n} д назад` | `{n}d ago` | Days ago (abbreviated) |
| `time.weeksAgo` | `{n} нед назад` | `{n}w ago` | Weeks ago (abbreviated) |

**Tone notes:**
- Both languages use abbreviated forms for space efficiency
- Russian uses Cyrillic abbreviations ("мин", "ч", "д", "нед")
- English uses Latin abbreviations ("m", "h", "d", "w")

---

## 9. Bad/Awkward Labels to Avoid

### ❌ Russian Anti-Patterns

| Bad Label | Why It's Bad | Use Instead |
|-----------|--------------|-------------|
| `Захватить` | Too technical/aggressive ("capture" literally) | `Сохранить` (save) |
| `Обогатить` | Sounds unnatural ("enrich" literally) | `Обработать` (process) |
| `Материализовать` | Too technical for UI | `Создать задачу` (create task) |
| `Ургентный` | Anglicism, not native Russian | `Срочно` (urgent) |
| `Отклонить` | Too formal for "dismiss" | `Закрыть` (close) |
| `Инбокс` | Transliteration, not Russian | `Входящие` (inbox) |
| `Драфт` | Anglicism | `Черновик` (draft) |
| `Статус: Пендинг` | Mixing languages | `Статус: Ожидает` |

### ❌ English Anti-Patterns

| Bad Label | Why It's Bad | Use Instead |
|-----------|--------------|-------------|
| `Capture Task` | Too technical/cold | `Add` or `What needs to be done?` |
| `Enrich Now` | Jargon-heavy | `Process` or just show status |
| `Materialize to Board` | Over-engineered | `Accept & Create Task` |
| `Inbox Item` | Redundant in context | Just `Item` or omit |
| `AI-Enriched Draft` | Too many adjectives | `AI-Generated Draft` |
| `Task Materialization Modal` | Technical architecture leak | `Create Task from Inbox` |

---

## 10. Implementation Notes

### File Structure (as per architecture doc)

**Backend:** `opti/core/lang/`
- `prompts.py` — LLM system prompts
- `heuristics.py` — Action verbs, date phrases, confidence heuristics
- `messages.py` — API error messages (if needed)

**Frontend:** `opti-frontend/src/lang/`
- `ru.ts` — Russian UI strings (this spec)
- `en.ts` — English UI strings (this spec)
- `index.ts` — Type definitions and loader

### Translation Workflow

1. **Extract hardcoded strings** from components
2. **Map to keys** defined in this spec
3. **Implement `useLanguage()` composable** as per architecture
4. **Replace hardcoded strings** with `t.section.key` references
5. **Test language switching** in settings

### Type Safety

TypeScript structure enforces matching keys:

```typescript
// ru.ts
export const ru = {
  inbox: {
    title: "Входящие",
    quickCapture: {
      placeholder: "Что нужно сделать?",
      addButton: "Добавить",
      // ...
    },
    // ...
  },
  // ...
}

export type Translations = typeof ru

// en.ts
import type { Translations } from './ru'

export const en: Translations = {
  inbox: {
    title: "Inbox",
    quickCapture: {
      placeholder: "What needs to be done?",
      addButton: "Add",
      // ...
    },
    // ...
  },
  // ...
}
```

If English structure doesn't match Russian, TypeScript will error at compile time.

---

## 11. Tone & Voice Guidelines

### Russian Voice

**Characteristics:**
- Calm, clear, direct
- Everyday verbs over technical jargon
- Shorter labels when possible (Russian is more compact)
- Formal in settings, casual in quick actions
- Positive framing ("всё разобрано!" not "пусто")

**Examples:**
- ✅ "Сохраняем..." (saving) — natural, everyday verb
- ❌ "Захватываем..." (capturing) — technical, unnatural
- ✅ "Обработать" (process) — clear action
- ❌ "Обогатить" (enrich) — sounds artificial

### English Voice

**Characteristics:**
- Product-grade, not machine-translated
- Slightly more technical than Russian (acceptable for power users)
- Action-oriented button labels
- Friendly but professional
- Consistent terminology (don't mix "task" and "item" randomly)

**Examples:**
- ✅ "Accept & Create Task" — clear two-step action
- ❌ "Materialize to Board" — architecture leak
- ✅ "Ready to Review" — action-oriented status
- ❌ "Enriched" — passive, unclear next step

---

## 12. Localization Checklist

Before shipping bilingual support:

- [ ] All hardcoded strings extracted to language files
- [ ] Russian copy reviewed by native speaker
- [ ] English copy reviewed for product tone
- [ ] Type safety enforced (EN structure matches RU)
- [ ] Language switching tested in settings
- [ ] All components reactively update on language change
- [ ] Backend receives correct language preference
- [ ] LLM prompts use correct language
- [ ] Error messages use correct language
- [ ] Empty states use correct language
- [ ] Loading states use correct language
- [ ] Validation messages use correct language
- [ ] Time/date formatting respects language
- [ ] No mixed-language labels (e.g., "Статус: Pending")
- [ ] No untranslated technical terms in Russian UI
- [ ] No awkward literal translations in either language

---

## Conclusion

This bilingual UI copy spec provides **semantic, product-grade translations** for Opti's task capture, inbox, and materialization flows. Russian copy feels native and calm; English copy is professional and action-oriented. Both languages avoid literal translation pitfalls and prioritize user clarity.

**Key takeaway:** Translation is not word-for-word replacement. It's about preserving **meaning, tone, and usability** in each language.

Ready for implementation.
