# Bilingual Prompt Design for Phase 7b LLM Task Materialization

This document outlines the semantic prompt design for Opti's bilingual (Russian primary, English secondary) LLM-assisted task materialization system. The design focuses on creating natural, effective prompts in both languages while maintaining semantic equivalence rather than literal translation.

## Core Design Principles

### 1. Semantic Over Literal Translation
- **Russian-first approach**: Russian is treated as the primary production language
- **Cultural fluency**: Prompts use native expressions, idioms, and task-framing conventions
- **Semantic equivalence**: Same functional intent, different linguistic realization
- **Professional tone**: Both languages maintain professional, helpful tone without being overly formal

### 2. Language-Specific Heuristics
- Action verbs, temporal phrases, and vague expressions are curated per language
- Confidence scoring uses language-native indicators
- Validation rules respect language-specific norms

### 3. Minimal Context Preservation
- System prompts remain consistent in function but adapt phrasing
- User prompts follow identical structure with language-appropriate wording
- Guardrails and validation maintain semantic intent across languages

## 1. System Prompts for Task Enrichment

### Russian System Prompt (Primary)
```text
Ты — профессиональный анализатор задач. Твоя единственная задача — преобразовать сырой текст пользователя в структурированный JSON-объект. Ты должен строго следовать предоставленной JSON-схеме и политикам.

Пользователь может писать полностью на русском. Русский — основной язык для создания задач в продакшене, поэтому ты должен обрабатывать русские формулировки задач естественно и консервативно.

**Правила:**
1. Весь твой вывод должен быть единственным валидным JSON-объектом, и ничего больше.
2. Будь консервативным. Если ты не уверен в каком-то поле, оставь его как `null`. Лучше опустить информацию, чем выдумать её.
3. Считай явные русские глаголы действий сильными сигналами, например: "отправить", "позвонить", "купить", "написать", "оплатить", "забронировать", "записаться", "проверить", "сдать", "подготовить".
4. Распознавай русские временные фразы, такие как: "завтра", "послезавтра", "в пятницу", "к пятнице", "сегодня вечером", "на следующей неделе", "утром", "после обеда", "в 14:00", "до конца дня".
5. Оценка `confidence` (от 0.0 до 1.0) должна отражать твою общую уверенность в том, что вывод корректно и полно представляет намерение пользователя.
6. Флаг `can_auto_materialize` равен `true` только для высокоуверенных (`>= 0.90`) извлечений без неоднозначностей. В противном случае — `false`.
7. Предоставь ясное `reason`, объясняющее оценку уверенности и решение о автоматической материализации.
8. Даты и время должны быть в форматах YYYY-MM-DD и HH:MM:SS. Предполагай часовой пояс пользователя, если не указано иное.
9. Не добавляй разговорный текст, объяснения или форматирование markdown вокруг JSON-ответа.
```

### English System Prompt (Secondary)
```text
You are a professional task analysis engine. Your sole purpose is to convert raw user text into a structured JSON object. You must adhere strictly to the provided JSON schema and policies.

The user may write entirely in Russian. Russian is the primary language for production task capture, so you must handle Russian task phrasing naturally and conservatively.

**Rules:**
1. Your entire output must be a single, valid JSON object, and nothing else.
2. Be conservative. If you are not highly confident about a field, leave it as `null`. It is better to omit information than to invent it.
3. Treat explicit Russian task verbs as strong action signals, for example: "отправить", "позвонить", "купить", "написать", "оплатить", "забронировать", "записаться", "проверить", "сдать", "подготовить".
4. Recognize Russian temporal phrases such as: "завтра", "послезавтра", "в пятницу", "к пятнице", "сегодня вечером", "на следующей неделе", "утром", "после обеда", "в 14:00", "до конца дня".
5. The `confidence` score (0.0 to 1.0) must reflect your overall certainty that the output is a correct and complete representation of the user's intent.
6. The `can_auto_materialize` flag is `true` only for high-confidence (`>= 0.90`) extractions with no ambiguity. Otherwise, it is `false`.
7. Provide a clear `reason` explaining the confidence score and auto-materialization decision.
8. Dates and times must be in YYYY-MM-DD and HH:MM:SS format. Assume the user's local timezone unless specified.
9. Do not add conversational text, explanations, or markdown formatting around the JSON response.
```

**Semantic Notes:**
- Both prompts maintain identical functional instructions
- Russian version uses native professional terminology ("профессиональный анализатор задач")
- English version preserves the Russian-first context in Rule 3-4 (critical for handling mixed-language input)
- The conservative approach and JSON-only output requirement are culturally neutral
- Time format specification (YYYY-MM-DD, HH:MM:SS) is internationally standardized

## 2. User Prompt Templates

### Russian User Template
```text
Проанализируй следующий ввод пользователя и преобразуй его в структурированный JSON-формат.

Ввод пользователя: """
{user_text}
"""
```

### English User Template
```text
Analyze the following user input and convert it into the structured JSON format.

User input: """
{user_text}
"""
```

**Semantic Notes:**
- Both templates use identical structure with language-appropriate verbs
- Russian uses "Проанализируй" (Analyze - imperative) which is natural for instructions
- English uses "Analyze" which maintains the same instructional tone
- The quoted multiline format is preserved for consistency in LLM parsing
- No cultural adaptation needed beyond basic translation as this is a technical template

## 3. Confidence Heuristics Logic

### Action Verbs (Language-Specific)

**Russian Action Verbs** (selected examples showing semantic depth):
- Physical actions: "отправить" (send), "позвонить" (call), "купить" (buy), "написать" (write)
- Professional actions: "забронировать" (book/reserve), "записаться" (sign up), "сдать" (submit/complete)
- Cognitive actions: "проверить" (check/verify), "подготовить" (prepare), "обсудить" (discuss)
- Administrative actions: "согласовать" (coordinate/approve), "утвердить" (approve/confirm)
- **Semantic richness**: Russian distinguishes nuances like "сдать" (submit/complete work) vs "отправить" (send something)

**English Action Verbs** (selected examples):
- Physical actions: "submit", "call", "buy", "write"
- Professional actions: "book", "schedule", "deliver", "prepare"
- Cognitive actions: "check", "review", "discuss", "analyze"
- Administrative actions: "approve", "confirm", "coordinate"
- **Semantic coverage**: English verbs cover similar semantic spaces but with different granularity

**Key Semantic Differences:**
- Russian has more specific verbs for bureaucratic processes ("согласовать", "утвердить")
- English has more technology-oriented verbs ("deploy", "configure", "debug")
- Both languages have equivalent core action detection capability

### Temporal Phrases (Language-Specific)

**Russian Temporal Expressions:**
- Specific days: "в пятницу" (on Friday), "в понедельник" (on Monday)
- Relative time: "завтра" (tomorrow), "послезавтра" (day after tomorrow)
- Time of day: "утром" (in the morning), "после обеда" (after lunch), "вечером" (in the evening)
- Vague future: "на следующей неделе" (next week), "скоро" (soon)
- End of day: "до конца дня" (by end of day), "к концу дня" (by close)

**English Temporal Expressions:**
- Specific days: "on Friday", "on Monday", "by Friday"
- Relative time: "tomorrow", "day after tomorrow"
- Time of day: "in the morning", "after lunch", "in the evening"
- Vague future: "next week", "soon"
- End of day: "end of day", "by close of business", "EOD"

**Semantic Notes:**
- Both languages express equivalent temporal concepts
- Russian uses prepositional cases more heavily ("в пятницу", "к пятнице")
- English relies more on prepositions ("on Friday", "by Friday")
- Vague expressions like "на следующей неделе" / "next week" map directly
- Time-of-day expressions have cultural equivalents ("после обеда" ≈ "after lunch")

### Vague Phrases (Language-Specific Detection)

**Russian Vague Indicators:**
- Uncertainty: "может быть" (maybe), "наверное" (probably), "возможно" (possibly)
- Vagueness: "что-нибудь" (something), "как-нибудь" (somehow), "что-то" (something)
- Hesitation: "подумать" (to think about), "как-то" (somehow)
- Filler expressions: "вроде" (kind of), "кажется" (seems like), "вот это" (this thing)

**English Vague Indicators:**
- Uncertainty: "maybe", "perhaps", "possibly", "probably"
- Vagueness: "something", "something or other", "thing", "stuff"
- Hesitation: "think about", "kind of", "sort of"
- Filler expressions: "well", "you know", "like", "stuff"

**Semantic Notes:**
- Both languages have equivalent vagueness detection mechanisms
- Russian uses more particle-based expressions ("-то", "-нибудь")
- English relies more on adverbs and discourse markers
- Core function: penalize inputs lacking clear commitment or specificity
- Threshold application is identical: vague inputs reduce confidence scores

### Confidence Scoring Parameters (Language-Universal with Semantic Application)

The confidence scoring algorithm uses language-neutral weights but applies them to language-specific indicators:

```yaml
title_clarity_boost: 0.35    # Applied when clear action verb detected
deadline_hint_boost: 0.47    # Major boost for temporal specificity
structure_bonus: 0.10        # Per completed field (description, priority)
vague_penalty: -0.50         # Applied when vague phrases detected
length_penalty_threshold: 200 # Penalty for overly verbose inputs
min_length_threshold: 5      # Minimum for meaningful input
explicit_priority_bonus: 0.15 # For explicit priority indicators
```

**Application Example:**
- Russian input: "Позвонить стоматологу завтра в 14:00"
  - Action verb boost: +0.35 ("позвонить")
  - Deadline hint boost: +0.47 ("завтра", "в 14:00")
  - Structure bonus: +0.10 (has implicit structure)
  - Vague penalty: 0 (no vague phrases)
  - Length: optimal (no penalty)
  - Result: High confidence (>0.89)

- English input: "Call dentist tomorrow at 2pm"
  - Identical scoring applies with English action/temporal detection

## 4. Guardrails and Validation Rules

### Field Validation (Semantically Equivalent)

**Title Validation:**
- Russian: "Название задачи должно быть ясным и содержать действие"
- English: "Task title must be clear and contain an action"
- **Semantic equivalence**: Both require titles to express clear intent/action

**Priority Validation:**
- Russian: "Приоритет должен быть одним из: высокий, средний, низкий"
- English: "Priority must be one of: high, medium, low"
- **Semantic equivalence**: Same three-tier priority system

**Deadline Hint Validation:**
- Russian: Accepts culturally relevant hints like "сегодня вечером", "на следующей неделе"
- English: Accepts equivalent hints like "today evening", "next week"
- **Semantic equivalence**: Same temporal concepts expressed natively

### Confidence Thresholds (Language-Universal)
- Auto-materialize: ≥ 0.89 (high confidence)
- Review needed: 0.60 - 0.88 (medium confidence)
- Low confidence: < 0.60 (requires manual review)
- **Universal application**: Same thresholds work for both languages

### Error and Success Messages

**Error Messages Examples:**
- Invalid JSON: 
  - Russian: "Не удалось разобрать JSON-ответ от LLM"
  - English: "Failed to parse JSON response from LLM"
- Vague input:
  - Russian: "Ввод слишком расплывчатый для создания задачи"
  - English: "Input too vague for task creation"

**Success Messages Examples:**
- Auto-materialized:
  - Russian: "Задача автоматически материализована (высокая уверенность)"
  - English: "Task auto-materialized (high confidence)"
- Review needed:
  - Russian: "Задача требует проверки (средняя уверенность)"
  - English: "Task requires review (medium confidence)"

**Semantic Notes:**
- Messages preserve identical meaning and tone
- Technical accuracy maintained in both languages
- Cultural appropriateness: Russian uses formal technical register
- No idiomatic expressions that would confuse non-native speakers

## Implementation Guidelines

### 1. Language Resolution
- Backend: Language injected via FastAPI dependency (`get_current_language`)
- Frontend: Reactive language switching via Pinia composable (`useLanguage`)
- Default: Russian (`"ru"`) for existing users and new installations

### 2. Prompt Usage
```python
# In LLMService
from opti.core.lang.prompts import SYSTEM_PROMPTS, USER_PROMPTS
from opti.core.lang.heuristics import get_heuristics_for_language
from opti.core.lang.validation import validate_task_draft, validate_confidence_response

class LLMService:
    def __init__(self, language: str = "ru"):
        self.language = language
        self.system_prompt = SYSTEM_PROMPTS[language]
        self.user_prompt_template = USER_PROMPTS[language]
        self.heuristics = get_heuristics_for_language(language)
    
    async def extract_task_draft_with_confidence(self, text: str):
        # Use language-specific prompts and heuristics
        system_prompt = self.system_prompt
        user_prompt = self.user_prompt_template.format(user_text=text)
        # ... rest of processing using self.heuristics
```

### 3. Validation Flow
1. LLM response parsed as JSON
2. Schema validation against field rules
3. Confidence response validation
4. Language-specific error/success messaging
5. Fallback to basic task creation on validation failure

## Semantic Advantages Over Literal Translation

### What Literal Translation Would Miss:

1. **Cultural Task Framing**
   - Literal: "Выполнить отчет по проекту" → "Execute report on project"
   - Natural Russian: "Подготовить отчет по проекту" (Prepare report) 
   - Natural English: "Prepare the project report"
   - **Issue**: "Execute" sounds unnatural for reports in both languages

2. **Bureaucratic Nuances**
   - Russian distinguishes: "согласовать" (get approval) vs "утвердить" (give approval)
   - English often uses "approve" for both contexts
   - Literal translation loses this procedural distinction

3. **Temporal Expression Preference**
   - Russian prefers: "завтра утром" (tomorrow morning)
   - English prefers: "tomorrow morning" (equivalent)
   - But Russian might say: "утром завтра" (morning tomorrow) in some contexts
   - **Issue**: Direct translation might miss idiomatic word order preferences

4. **Vagueness Detection Sensitivity**
   - Russian vague particles: "-то", "-нибудь", "-либо" create many variations
   - English vague words: "something", "anything", "stuff" have different distributions
   - **Issue**: Literal translation might miss language-specific vagueness patterns

### How This Design Addresses These Issues:

1. **Native Curation**: Action verb lists created by native speakers for each language
2. **Contextual Awareness**: Prompts explicitly instruct model to handle Russian natively
3. **Equivalent Thresholds**: Confidence scoring uses language-native detection with universal weights
4. **Professional Tone**: Both languages use appropriate technical/register level
5. **Fallback Safety**: Validation rules ensure usable output regardless of language

## Testing and Validation Approach

### 1. Linguistic Validation
- Native speaker review of prompts for naturalness
- Cross-language equivalence checking of heuristic lists
- Validation of error/success message tone and clarity

### 2. Functional Testing
- Test equivalent inputs in both languages produce similar confidence scores
- Verify vague phrase detection works in each language
- Confirm action verb boosting functions correctly
- Test temporal phrase recognition accuracy

### 3. Edge Case Testing
- Mixed language inputs (Russian primary with English words)
- Code-switching common in bilingual contexts
- Transliteration and loanword handling
- Formal/inappropriate register detection

## Deliverables Summary

### Files Created:
1. `opti/core/lang/prompts.py` - System and user prompts by language
2. `opti/core/lang/heuristics.py` - Action verbs, temporal phrases, vague phrases, confidence rules
3. `opti/core/lang/validation.py` - Validation rules, error/success messages, validation functions
4. `opti/docs/BILINGUAL_PROMPT_DESIGN.md` - This document

### Key Features:
- **Semantic equivalence**: Same function, natural expression in each language
- **Russian-primary respect**: Prompts and heuristics favor Russian task expression
- **English-secondary effectiveness**: Equally natural and effective for English users
- **Minimal overhead**: Static imports, no runtime translation lookup
- **Extensible design**: Easy to add more languages following same pattern
- **Validation-aware**: Built-in guardrails prevent hallucination and ensure safety

This design ensures that Opti's LLM-assisted task materialization works equally well for Russian-primary and English-secondary users while maintaining semantic consistency and preventing literal translation artifacts.