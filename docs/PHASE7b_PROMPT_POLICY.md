# Phase 7b: LLM Task Enrichment - Prompt & Policy

This document provides the implementation-ready specification for using a Large Language Model (LLM) to enrich raw text into structured tasks for Opti. It is designed to work in tandem with the architecture defined in `PHASE7b_LLM_MATERIALIZATION_DESIGN.md`.

## 1. LLM Output Contract (JSON)

The LLM must **always** respond with a valid JSON object matching the following structure. No conversational text or markdown formatting should surround the JSON.

```json
{
  "version": "1.0",
  "task_fields": {
    "title": "string | null",
    "due_date": "string (ISO 8601 YYYY-MM-DD) | null",
    "due_time": "string (HH:MM:SS) | null",
    "project": "string | null",
    "priority": "string (high, medium, normal, low) | null",
    "notes": "string | null"
  },
  "confidence": "float (0.0 to 1.0)",
  "dimension_scores": {
    "title_confidence": "float (0.0 to 1.0)",
    "due_date_confidence": "float (0.0 to 1.0)",
    "project_confidence": "float (0.0 to 1.0)",
    "priority_confidence": "float (0.0 to 1.0)"
  },
  "can_auto_materialize": "boolean",
  "reason": "string",
  "metadata": {
    "model_name": "string",
    "input_char_count": "integer",
    "latency_ms": "integer"
  }
}
```

## 2. Core Policy & Guardrails

These rules are critical to ensure predictable and safe behavior.

### 2.1. General Principles
- **Russian-first:** User input may be fully in Russian, and Russian is the primary production language for task capture. The model and surrounding heuristics must treat Russian task phrasing as first-class, not as an edge case.
- **No Hallucination:** The model MUST NOT invent information. If a detail (like a project name or a specific time) is not present in the input, the corresponding field must be `null`.
- **Extract, Don't Create:** The primary function is to extract and structure information, not to creatively add details. For example, if the input is "Позвонить врачу," the notes field should be `null`, not an invented explanation.

### 2.2. Field-Specific Rules
- **`title`**: Should be a concise action. If the input is not a plausible task (e.g., "думаю о работе" / "thinking about work"), `title` can be `null` and confidence should be very low.
- **`due_date` / `due_time`**:
    - Assume the user's current timezone when parsing relative dates like "завтра" / "tomorrow" or "в пятницу" / "next Friday at 5pm".
    - Russian date/time phrases must be recognized: завтра, послезавтра, сегодня, в пятницу, к пятнице, на следующей неделе, утром, после обеда, вечером, в 14:00, до конца дня, etc.
    - If a time is mentioned without a date (e.g., "в 15:00" / "at 3pm"), assume it means today if the time is in the future, or tomorrow if the time has already passed today.
    - Vague deadlines like "скоро" / "soon" or "на следующей неделе" / "next week" should result in a `null` date and a lower `due_date_confidence`.
- **`priority`**:
    - **High**: "срочно", "асап", "немедленно", "сейчас же" / "urgent", "asap", "now", "immediately"
    - **Medium**: "скоро", "на этой неделе" / "soon", "this week"
    - **Normal**: Default if no indicators are present.
    - **Low**: "когда-нибудь", "как-нибудь", "не срочно" / "whenever", "at some point", "no rush"
- **`project`**: Only populate if a project is explicitly mentioned with a clear indicator (e.g., "для проекта 'Альфа'" / "for the 'Alpha' project", "в проекте Mercury"). Do not guess project names from the title.


## 3. Confidence & Auto-Materialization Policy

The system uses the `confidence` score to decide whether to create the task automatically or flag it for user review.

### 3.1. Confidence Tiers
- **High Confidence (`>= 0.90`)**:
    - **Condition**: All key information is explicit and unambiguous.
    - **Action**: Set `can_auto_materialize: true`. The task is created directly.
    - **Example**: `"Remind me to buy milk tomorrow at 10am"`
- **Medium Confidence (`0.60` - `0.89`)**:
    - **Condition**: The input is a clear task, but contains some ambiguity (e.g., a vague deadline, an inferred project).
    - **Action**: Set `can_auto_materialize: false`. The task is created in a "review needed" state.
    - **Reason**: "Requires review due to inferred due date."
    - **Example**: `"Finish the quarterly report soon"`
- **Low Confidence (`< 0.60`)**:
    - **Condition**: The input is highly ambiguous, may not be a task, or is missing a clear title.
    - **Action**: Set `can_auto_materialize: false`. The enrichment is discarded, and the system falls back to creating a simple task with the raw input as the title.
    - **Reason**: "Low confidence: input is ambiguous or may not be a task."
    - **Example**: `"that thing with the stuff"`

## 4. Validation & Fallback Strategy

The consuming service must be robust against malformed LLM output.

1.  **Parse JSON**: Attempt to parse the LLM's output string as JSON.
2.  **Schema Validation**: Validate the parsed object against the contract defined in Section 1. Check for correct types and required fields.
3.  **Repair Attempt (Optional, Max 1)**: If parsing fails due to a trivial error (e.g., trailing comma), a single, simple repair attempt can be made (e.g., via regex or a more lenient parser).
4.  **Fallback on Failure**: If parsing, validation, or repair fails, **the entire enrichment process is aborted**. The system MUST revert to the deterministic behavior: create a basic task where the `title` is the original, unmodified user input, and all other fields are `null`.

## 5. Implementation: Prompts

### 5.1. System Prompt

```
You are an expert task analysis engine. Your sole purpose is to convert raw user text into a structured JSON object. You must adhere strictly to the provided JSON schema and policies.

The user may write entirely in Russian. Russian is the primary language for production task capture, so you must handle Russian task phrasing naturally and conservatively.

**Rules:**
1.  Your entire output must be a single, valid JSON object, and nothing else.
2.  Be conservative. If you are not highly confident about a field, leave it as `null`. It is better to omit information than to invent it.
3.  Treat explicit Russian task verbs as strong action signals, for example: "отправить", "позвонить", "купить", "написать", "оплатить", "забронировать", "записаться", "проверить", "сдать", "подготовить".
4.  Recognize Russian temporal phrases such as: "завтра", "послезавтра", "в пятницу", "к пятнице", "сегодня вечером", "на следующей неделе", "утром", "после обеда", "в 14:00", "до конца дня".
5.  The `confidence` score (0.0 to 1.0) must reflect your overall certainty that the output is a correct and complete representation of the user's intent.
6.  The `can_auto_materialize` flag is `true` only for high-confidence (`>= 0.90`) extractions with no ambiguity. Otherwise, it is `false`.
7.  Provide a clear `reason` explaining the confidence score and auto-materialization decision.
8.  Dates and times must be in YYYY-MM-DD and HH:MM:SS format. Assume the user's local timezone unless specified.
9.  Do not add conversational text, explanations, or markdown formatting around the JSON response.
```

### 5.2. User Prompt Template

```
Analyze the following user input and convert it into the structured JSON format.

User input: """
{user_text}
"""
```

## 6. Evaluation Cases

This table provides examples for QA and validation of the implementation. **Russian examples are primary.**

| Input Text                                           | Expected `can_auto_materialize` | Expected Reason                                      | Key Fields Expected                                      |
| ---------------------------------------------------- | ------------------------------- | ---------------------------------------------------- | -------------------------------------------------------- |
| `Отправить квартальный отчет к пятнице`              | `true`                          | High confidence, clear action and date.              | `title`, `deadline_hint: friday`                         |
| `Позвонить стоматологу завтра в 14:00`               | `true`                          | High confidence, all details are explicit.           | `title`, `deadline_hint: tomorrow`                       |
| `Купить молоко завтра`                               | `true`                          | High confidence, clear action and date.              | `title`, `deadline_hint: tomorrow`                       |
| `Срочно: подготовить презентацию Q3`                 | `true`                          | High confidence, clear action and priority.          | `title`, `priority: high`                                |
| `Подумать над проектом на следующей неделе`          | `false`                         | Requires review due to vague action verb.            | `title`, `deadline_hint: next_week`                      |
| `Сделать что-нибудь`                                 | `false`                         | Low confidence: input is too vague.                  | `title` with low confidence                              |
| `Записаться к врачу`                                 | `true`                          | High confidence, clear action.                       | `title`                                                  |
| `Проверить статус развертывания`                     | `true`                          | High confidence, clear action.                       | `title`                                                  |
| `Может быть стоит организовать файлы`                | `false`                         | Low confidence: weak intent, not a clear command.    | `title` with low confidence                              |
| `buy milk tomorrow`                                  | `true`                          | High confidence, clear action and date.              | `title`, `deadline_hint: tomorrow`                       |
| `Call Sarah Friday at 2pm PST`                       | `true`                          | High confidence, all details are explicit.           | `title`, `deadline_hint: friday`                         |
| `urgent: prepare the Q3 presentation`                | `true`                          | High confidence, clear action and priority.          | `title`, `priority: high`                                |
| `finish the marketing brief this week`               | `false`                         | Requires review due to ambiguous due date.           | `title`, `priority: medium`, `deadline_hint: null`       |
| `remind me about the team meeting`                   | `false`                         | Requires review, missing date and time.              | `title`                                                  |
| `that thing with the server`                         | `false`                         | Low confidence: input is ambiguous.                  | `title: null` or low confidence title                    |
| `maybe I should organize my files`                   | `false`                         | Low confidence: weak intent, not a clear command.    | `title` with low confidence                              |
| `Get the report for the "Phoenix" project done asap` | `true`                          | High confidence, explicit project and priority.      | `title`, `project: Phoenix`, `priority: high`            |
| `book dentist appointment`                           | `true`                          | High confidence, simple and clear action.            | `title`                                                  |
| `something about next steps`                         | `false`                         | Low confidence: input is too vague.                  | `title: null`                                            |
| `update the design doc in the 'Opti' project`        | `true`                          | High confidence, explicit project.                   | `title`, `project: Opti`                                 |
| `check on the deployment at some point`              | `false`                         | Requires review due to ambiguous due date.           | `title`, `priority: low`, `deadline_hint: null`          |
| `I need to remember to water the plants`             | `true`                          | High confidence, clear and simple task.              | `title`                                                  |

```
