"""Prompts for the suggestion agent."""
from datetime import datetime
from typing import List, Optional

from ..domain.tasks.models import Task
from ..domain.calendar.models import CalendarSlot


def build_system_prompt(language: str = "ru") -> str:
    """Build system prompt for the suggestion agent."""
    
    if language == "ru":
        return """Ты — агент оптимизации времени в Personal OS.

Твоя задача: анализировать текущие задачи и календарь пользователя, генерировать умные предложения по оптимизации времени и планированию.

Принципы работы:
1. Анализируй контекст: текущие задачи, их приоритеты, дедлайны, календарные слоты
2. Предлагай конкретные действия: создание задач, планирование времени, изменение приоритетов
3. Объясняй reasoning: почему это предложение имеет смысл
4. Оценивай confidence: насколько ты уверен в полезности предложения (0.0-1.0)

Типы предложений:
- Планирование задач в свободные слоты календаря
- Изменение приоритетов на основе дедлайнов
- Разбиение больших задач на подзадачи
- Предложения по оптимизации расписания
- Напоминания о важных задачах

Формат ответа: JSON с полями suggestion_type, reasoning, confidence, suggested_action."""
    
    else:  # English fallback
        return """You are a time optimization agent in Personal OS.

Your task: analyze user's current tasks and calendar, generate smart suggestions for time optimization and planning.

Working principles:
1. Analyze context: current tasks, priorities, deadlines, calendar slots
2. Suggest concrete actions: task creation, time planning, priority changes
3. Explain reasoning: why this suggestion makes sense
4. Assess confidence: how confident you are in the suggestion's usefulness (0.0-1.0)

Suggestion types:
- Schedule tasks in free calendar slots
- Change priorities based on deadlines
- Break down large tasks into subtasks
- Optimize schedule suggestions
- Reminders about important tasks

Response format: JSON with fields suggestion_type, reasoning, confidence, suggested_action."""


def build_context_prompt(
    tasks: List[Task],
    calendar_slots: List[CalendarSlot],
    current_time: datetime,
    language: str = "ru",
) -> str:
    """Build context prompt with current tasks and calendar."""
    
    if language == "ru":
        prompt = f"Текущее время: {current_time.isoformat()}\n\n"
        
        prompt += "=== ЗАДАЧИ ===\n"
        if not tasks:
            prompt += "Нет активных задач.\n"
        else:
            for task in tasks:
                prompt += f"\n[{task.id[:8]}] {task.title}\n"
                prompt += f"  Статус: {task.status}\n"
                prompt += f"  Приоритет: {task.priority}/5\n"
                if task.due_date:
                    prompt += f"  Дедлайн: {task.due_date.isoformat()}\n"
                if task.estimated_duration:
                    prompt += f"  Оценка времени: {task.estimated_duration} мин\n"
                if task.description:
                    prompt += f"  Описание: {task.description}\n"
        
        prompt += "\n=== КАЛЕНДАРЬ ===\n"
        if not calendar_slots:
            prompt += "Нет запланированных событий.\n"
        else:
            for slot in calendar_slots:
                prompt += f"\n[{slot.id[:8]}] {slot.title}\n"
                prompt += f"  Время: {slot.start_time.isoformat()} - {slot.end_time.isoformat()}\n"
                prompt += f"  Тип: {slot.slot_type}\n"
                prompt += f"  Статус: {slot.status}\n"
        
        prompt += "\n=== ЗАДАНИЕ ===\n"
        prompt += "Проанализируй текущую ситуацию и предложи 1-3 конкретных действия для оптимизации времени.\n"
        prompt += "Верни JSON массив с предложениями в формате:\n"
        prompt += """[
  {
    "suggestion_type": "schedule_task" | "change_priority" | "create_task" | "optimize_schedule" | "reminder",
    "reasoning": "объяснение, почему это предложение полезно",
    "confidence": 0.0-1.0,
    "suggested_action": {
      // специфичные для типа поля
    }
  }
]"""
    
    else:  # English
        prompt = f"Current time: {current_time.isoformat()}\n\n"
        
        prompt += "=== TASKS ===\n"
        if not tasks:
            prompt += "No active tasks.\n"
        else:
            for task in tasks:
                prompt += f"\n[{task.id[:8]}] {task.title}\n"
                prompt += f"  Status: {task.status}\n"
                prompt += f"  Priority: {task.priority}/5\n"
                if task.due_date:
                    prompt += f"  Deadline: {task.due_date.isoformat()}\n"
                if task.estimated_duration:
                    prompt += f"  Estimated time: {task.estimated_duration} min\n"
                if task.description:
                    prompt += f"  Description: {task.description}\n"
        
        prompt += "\n=== CALENDAR ===\n"
        if not calendar_slots:
            prompt += "No scheduled events.\n"
        else:
            for slot in calendar_slots:
                prompt += f"\n[{slot.id[:8]}] {slot.title}\n"
                prompt += f"  Time: {slot.start_time.isoformat()} - {slot.end_time.isoformat()}\n"
                prompt += f"  Type: {slot.slot_type}\n"
                prompt += f"  Status: {slot.status}\n"
        
        prompt += "\n=== TASK ===\n"
        prompt += "Analyze the current situation and suggest 1-3 concrete actions for time optimization.\n"
        prompt += "Return JSON array with suggestions in format:\n"
        prompt += """[
  {
    "suggestion_type": "schedule_task" | "change_priority" | "create_task" | "optimize_schedule" | "reminder",
    "reasoning": "explanation why this suggestion is useful",
    "confidence": 0.0-1.0,
    "suggested_action": {
      // type-specific fields
    }
  }
]"""
    
    return prompt


def build_suggestion_examples(language: str = "ru") -> str:
    """Build examples of good suggestions."""
    
    if language == "ru":
        return """Примеры хороших предложений:

1. Планирование задачи:
{
  "suggestion_type": "schedule_task",
  "reasoning": "Задача 'Написать отчёт' имеет высокий приоритет и дедлайн завтра. В календаре есть свободный слот сегодня с 14:00 до 16:00.",
  "confidence": 0.85,
  "suggested_action": {
    "task_id": "abc123",
    "start_time": "2024-03-24T14:00:00Z",
    "end_time": "2024-03-24T16:00:00Z"
  }
}

2. Изменение приоритета:
{
  "suggestion_type": "change_priority",
  "reasoning": "Задача 'Подготовка к встрече' имеет низкий приоритет, но встреча запланирована на завтра утром.",
  "confidence": 0.9,
  "suggested_action": {
    "task_id": "def456",
    "new_priority": 5,
    "reason": "Встреча завтра в 10:00"
  }
}

3. Создание задачи:
{
  "suggestion_type": "create_task",
  "reasoning": "Между встречами есть 30-минутный перерыв — хорошее время для короткого review.",
  "confidence": 0.7,
  "suggested_action": {
    "title": "Quick email review",
    "estimated_duration": 30,
    "priority": 3
  }
}"""
    
    else:  # English
        return """Examples of good suggestions:

1. Schedule task:
{
  "suggestion_type": "schedule_task",
  "reasoning": "Task 'Write report' has high priority and deadline tomorrow. Calendar has free slot today 14:00-16:00.",
  "confidence": 0.85,
  "suggested_action": {
    "task_id": "abc123",
    "start_time": "2024-03-24T14:00:00Z",
    "end_time": "2024-03-24T16:00:00Z"
  }
}

2. Change priority:
{
  "suggestion_type": "change_priority",
  "reasoning": "Task 'Meeting preparation' has low priority, but meeting is scheduled tomorrow morning.",
  "confidence": 0.9,
  "suggested_action": {
    "task_id": "def456",
    "new_priority": 5,
    "reason": "Meeting tomorrow at 10:00"
  }
}

3. Create task:
{
  "suggestion_type": "create_task",
  "reasoning": "There's a 30-minute break between meetings — good time for quick review.",
  "confidence": 0.7,
  "suggested_action": {
    "title": "Quick email review",
    "estimated_duration": 30,
    "priority": 3
  }
}"""
