# Language Switching Architecture for Opti

**Status:** Design Proposal  
**Date:** 2025-03-25  
**Author:** architect (subagent)  
**Context:** Phase 7b currently has Russian-first hardcoded language support. This design adds minimal language selection without over-engineering.

---

## Executive Summary

Add language switching (Russian primary, English secondary) with:
- User preference stored in existing `settings` table
- Language-specific data in separate Python/TypeScript files (not database, not heavy i18n framework)
- Backend services receive language via dependency injection
- Frontend accesses language via existing Pinia settings store
- Migration: extract hardcoded strings to language files, default to Russian for existing users

**Estimated effort:** 6-8 hours (1 focused work session)

---

## 1. Language Preference Storage

**Decision: Use existing `settings` table**

The `settings` table already exists with:
- `key` (TEXT PRIMARY KEY)
- `value` (TEXT)
- `updated_at` (TEXT)

**Why this works:**
- Already has API endpoints (`GET/PATCH /api/v1/settings/{key}`)
- Already has frontend store (`useSettingsStore`)
- Already has `language` key with default `"en"`
- Persists across sessions automatically
- No new infrastructure needed

**Default value:**
- Change default from `"en"` to `"ru"` (Russian-first)
- Existing users without explicit setting will get Russian (matches current behavior)

**Valid values:**
- `"ru"` - Russian (primary)
- `"en"` - English (secondary)

---

## 2. Language-Specific Data Organization

**Decision: Separate files per layer, inline dicts (not database, not i18n framework)**

### Backend: `opti/core/lang/`

```
opti/core/lang/
├── __init__.py
├── prompts.py       # LLM system prompts and templates
├── heuristics.py    # Action verbs, date phrases, vague phrases
└── messages.py      # API error messages (if needed)
```

**Structure example (`prompts.py`):**

```python
"""LLM prompts by language."""

SYSTEM_PROMPTS = {
    "ru": """Ты помощник для извлечения задач из текста...""",
    "en": """You are an assistant for extracting tasks from text..."""
}

TASK_EXTRACTION_TEMPLATES = {
    "ru": """Извлеки задачу из текста: {text}""",
    "en": """Extract task from text: {text}"""
}
```

**Structure example (`heuristics.py`):**

```python
"""Confidence heuristics by language."""

ACTION_VERBS = {
    "ru": [
        "отправить", "позвонить", "купить", "написать", "оплатить",
        "забронировать", "записаться", "проверить", "сдать", "подготовить",
        # ... (existing list)
    ],
    "en": [
        "submit", "call", "buy", "write", "pay", "book", "schedule",
        "check", "deliver", "prepare", "do", "complete", "finish",
        # ... (existing list)
    ]
}

DATE_PHRASES = {
    "ru": {
        "tomorrow": ["завтра"],
        "today": ["сегодня"],
        "next_week": ["на следующей неделе", "на след неделе", "следующая неделя"],
        # ... (existing mappings)
    },
    "en": {
        "tomorrow": ["tomorrow"],
        "today": ["today"],
        "next_week": ["next week"],
        # ... (existing mappings)
    }
}

VAGUE_PHRASES = {
    "ru": [
        "подумать", "что-нибудь", "как-нибудь", "может быть",
        "наверное", "возможно", "что-то", "как-то"
    ],
    "en": [
        "think about", "something", "maybe", "perhaps",
        "possibly", "stuff", "thing"
    ]
}
```

### Frontend: `opti-frontend/src/lang/`

```
opti-frontend/src/lang/
├── index.ts         # Language loader and type definitions
├── ru.ts            # Russian UI strings
└── en.ts            # English UI strings
```

**Structure example (`ru.ts`):**

```typescript
export const ru = {
  common: {
    save: "Сохранить",
    cancel: "Отменить",
    delete: "Удалить",
    edit: "Редактировать",
    loading: "Загрузка...",
  },
  inbox: {
    title: "Входящие",
    quickCapture: "Быстрый ввод",
    materialize: "Материализовать",
    confidence: "Уверенность",
  },
  settings: {
    title: "Настройки",
    appearance: "Внешний вид",
    language: "Язык",
    theme: "Тема",
  },
  // ... more sections
}

export type Translations = typeof ru
```

**Structure example (`en.ts`):**

```typescript
import type { Translations } from './ru'

export const en: Translations = {
  common: {
    save: "Save",
    cancel: "Cancel",
    delete: "Delete",
    edit: "Edit",
    loading: "Loading...",
  },
  inbox: {
    title: "Inbox",
    quickCapture: "Quick Capture",
    materialize: "Materialize",
    confidence: "Confidence",
  },
  settings: {
    title: "Settings",
    appearance: "Appearance",
    language: "Language",
    theme: "Theme",
  },
  // ... more sections
}
```

**Why this approach:**
- Type-safe (TypeScript enforces structure match)
- Simple to maintain (just edit files)
- No runtime overhead (static imports)
- No heavy i18n framework needed
- Clear separation from logic

---

## 3. Backend Language Access

**Decision: Dependency injection via FastAPI Depends**

### Add language context dependency (`opti/api/deps.py`):

```python
from fastapi import Depends, Request
from opti.domains.settings.service import SettingsService

async def get_current_language(
    request: Request,
    settings_service: SettingsService = Depends(get_settings_service)
) -> str:
    """
    Get current user language preference.
    
    Returns:
        Language code ("ru" or "en"), defaults to "ru"
    """
    try:
        setting = await settings_service.get_setting("language")
        lang = setting.value
        if lang not in ["ru", "en"]:
            return "ru"  # fallback to Russian
        return lang
    except Exception:
        return "ru"  # fallback to Russian on error
```

### Update `LLMService` to accept language:

```python
class LLMService:
    """A bounded service for interacting with a Large Language Model."""

    def __init__(self, language: str = "ru"):
        self.language = language

    async def extract_task_draft_with_confidence(
        self, text: str
    ) -> Optional[Dict[str, Any]]:
        """Extract structured task data with confidence scoring."""
        # Use self.language to select prompts/heuristics
        from opti.core.lang.prompts import SYSTEM_PROMPTS
        from opti.core.lang.heuristics import ACTION_VERBS, DATE_PHRASES, VAGUE_PHRASES
        
        system_prompt = SYSTEM_PROMPTS[self.language]
        action_verbs = ACTION_VERBS[self.language]
        date_phrases = DATE_PHRASES[self.language]
        vague_phrases = VAGUE_PHRASES[self.language]
        
        # ... rest of extraction logic using language-specific data
```

### Update dependency factory (`opti/api/deps.py`):

```python
async def get_llm_service(
    language: str = Depends(get_current_language)
) -> LLMService:
    """Get LLM service instance with current language."""
    return LLMService(language=language)
```

**Why this works:**
- Language resolved once per request
- Services remain stateless
- Easy to test (inject language directly)
- No global state
- Follows existing FastAPI patterns

---

## 4. Frontend Language Access

**Decision: Pinia composable + existing settings store**

### Create language composable (`opti-frontend/src/composables/useLanguage.ts`):

```typescript
import { computed } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { SETTING_KEYS } from '@/types/settings'
import { ru } from '@/lang/ru'
import { en } from '@/lang/en'
import type { Translations } from '@/lang/ru'

const TRANSLATIONS: Record<string, Translations> = {
  ru,
  en
}

export function useLanguage() {
  const settingsStore = useSettingsStore()
  
  const currentLanguage = computed(() => {
    const lang = settingsStore.getSetting(SETTING_KEYS.LANGUAGE, 'ru')
    return lang in TRANSLATIONS ? lang : 'ru'
  })
  
  const t = computed(() => TRANSLATIONS[currentLanguage.value])
  
  return {
    currentLanguage,
    t
  }
}
```

### Usage in components:

```vue
<script setup lang="ts">
import { useLanguage } from '@/composables/useLanguage'

const { t } = useLanguage()
</script>

<template>
  <div>
    <h1>{{ t.inbox.title }}</h1>
    <button>{{ t.common.save }}</button>
  </div>
</template>
```

**Why this works:**
- Reactive (updates when settings change)
- Type-safe (TypeScript autocomplete)
- Simple API (just `t.section.key`)
- No global state pollution
- Leverages existing settings store

---

## 5. API Contract for Language Switching

**No new endpoints needed.** Use existing settings API:

### Get current language:
```http
GET /api/v1/settings/language
```

**Response:**
```json
{
  "key": "language",
  "value": "ru",
  "updated_at": "2025-03-25T10:00:00"
}
```

### Change language:
```http
PATCH /api/v1/settings/language
Content-Type: application/json

{
  "value": "en"
}
```

**Response:**
```json
{
  "key": "language",
  "value": "en",
  "updated_at": "2025-03-25T10:05:00"
}
```

**Frontend flow:**
1. User selects language in settings dropdown
2. Frontend calls `settingsStore.updateSetting('language', { value: 'en' })`
3. Settings store updates
4. All components using `useLanguage()` reactively update
5. Next API calls to backend use new language (via `get_current_language` dependency)

---

## 6. Migration Strategy

### Phase 1: Backend (2-3 hours)

1. **Create language files:**
   - Create `opti/core/lang/` directory
   - Extract hardcoded Russian strings from `llm_service.py` to `prompts.py`
   - Extract action verbs, date phrases, vague phrases to `heuristics.py`
   - Add English translations

2. **Update `LLMService`:**
   - Add `language` parameter to `__init__`
   - Replace hardcoded lists with language file imports
   - Update confidence calculation to use language-specific data

3. **Add language dependency:**
   - Add `get_current_language()` to `opti/api/deps.py`
   - Update `get_llm_service()` to inject language

4. **Update default language:**
   - Change default in `opti/domains/settings/service.py` from `"en"` to `"ru"`

5. **Test:**
   - Verify Russian extraction still works
   - Verify English extraction works when language setting is `"en"`

### Phase 2: Frontend (2-3 hours)

1. **Create language files:**
   - Create `opti-frontend/src/lang/` directory
   - Create `ru.ts` with Russian UI strings
   - Create `en.ts` with English UI strings (matching structure)
   - Create `index.ts` with type definitions

2. **Create composable:**
   - Create `opti-frontend/src/composables/useLanguage.ts`
   - Implement reactive language switching

3. **Update components:**
   - Replace hardcoded strings in key components:
     - `QuickTaskCapture.vue`
     - `MaterializeModal.vue`
     - `InboxFeed.vue`
     - `SettingsForm.vue`
     - Navigation components
   - Use `useLanguage()` composable

4. **Update settings UI:**
   - Ensure language dropdown shows current selection
   - Verify language change triggers UI update

5. **Test:**
   - Switch language in settings
   - Verify all UI strings update
   - Verify backend receives correct language on next API call

### Phase 3: Polish (1-2 hours)

1. **Add missing translations:**
   - Review all components for hardcoded strings
   - Add to language files

2. **Error messages:**
   - If needed, add API error messages to `opti/core/lang/messages.py`
   - Update error responses to use language-specific messages

3. **Documentation:**
   - Update README with language switching instructions
   - Document language file structure for future contributors

---

## 7. File Structure Summary

```
opti/
├── core/
│   ├── lang/
│   │   ├── __init__.py
│   │   ├── prompts.py          # LLM prompts by language
│   │   ├── heuristics.py       # Action verbs, date phrases, vague phrases
│   │   └── messages.py         # API error messages (optional)
│   └── llm_service.py          # Updated to use language files
├── api/
│   └── deps.py                 # Added get_current_language()
└── domains/
    └── settings/
        └── service.py          # Default language changed to "ru"

opti-frontend/
├── src/
│   ├── lang/
│   │   ├── index.ts            # Type definitions and loader
│   │   ├── ru.ts               # Russian UI strings
│   │   └── en.ts               # English UI strings
│   ├── composables/
│   │   └── useLanguage.ts      # Language composable
│   └── components/
│       └── ...                 # Updated to use useLanguage()
```

---

## 8. Complexity Assessment

**Minimal complexity:**
- ✅ No new database tables
- ✅ No new API endpoints
- ✅ No heavy i18n framework (vue-i18n, react-intl, etc.)
- ✅ No runtime translation loading
- ✅ No pluralization/interpolation complexity (can add later if needed)
- ✅ Clear separation of concerns (language data vs logic)

**What we're NOT doing:**
- ❌ Database-stored translations (overkill for 2 languages)
- ❌ Dynamic translation loading (not needed for personal project)
- ❌ Complex pluralization rules (can hardcode if needed)
- ❌ Date/number formatting per locale (can add later if needed)
- ❌ Right-to-left language support (not needed for ru/en)

**Estimated effort:**
- Backend: 2-3 hours
- Frontend: 2-3 hours
- Polish: 1-2 hours
- **Total: 6-8 hours** (1 focused work session)

---

## 9. Future Extensions (Out of Scope)

If needed later:
- Add more languages (just add new files: `es.ts`, `fr.ts`, etc.)
- Add pluralization helpers (e.g., `t.tasks.count(n)`)
- Add date/time formatting per locale
- Add translation interpolation (e.g., `t.welcome({ name: "Sergey" })`)

But for now: **keep it simple.**

---

## 10. Decision Rationale

**Why not vue-i18n or similar?**
- Adds 50KB+ to bundle
- Adds runtime overhead
- Adds API complexity (pluralization, interpolation, fallbacks)
- Overkill for 2 languages in a personal project

**Why not database-stored translations?**
- Requires migration
- Requires admin UI for editing
- Harder to version control
- Slower than static imports
- Overkill for 2 languages

**Why separate files instead of inline dicts?**
- Easier to maintain (one file per language)
- Easier to review (git diff shows language changes clearly)
- Easier to extend (add new language = add new file)
- Type-safe (TypeScript enforces structure match)

**Why dependency injection for backend?**
- Stateless services (easier to test)
- Per-request language resolution (correct for multi-user future)
- Follows existing FastAPI patterns
- No global state

**Why Pinia composable for frontend?**
- Reactive (updates when settings change)
- Leverages existing settings store
- No new state management needed
- Simple API for components

---

## Conclusion

This architecture provides minimal, practical language switching for Opti:
- **Storage:** Existing `settings` table (no new infrastructure)
- **Organization:** Separate files per language (clear, maintainable)
- **Backend access:** Dependency injection (stateless, testable)
- **Frontend access:** Pinia composable (reactive, type-safe)
- **Migration:** Extract hardcoded strings, default to Russian
- **Effort:** 6-8 hours (1 focused session)

No over-engineering. No heavy frameworks. Just clean separation of language data from logic.

Ready for implementation.
