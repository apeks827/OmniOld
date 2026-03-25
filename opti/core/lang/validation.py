"""Validation rules and guardrails for task extraction by language."""

from typing import Dict, Any, Optional, List

VALIDATION_RULES = {
    "ru": {
        "field_validation": {
            "title": {
                "required": True,
                "min_length": 3,
                "max_length": 200,
                "description": "Название задачи должно быть ясным и содержать действие"
            },
            "description": {
                "required": False,
                "max_length": 1000,
                "description": "Описание задачи (необязательно)"
            },
            "priority": {
                "allowed_values": ["high", "medium", "low", None],
                "description": "Приоритет должен быть одним из: высокий, средний, низкий"
            },
            "deadline_hint": {
                "allowed_values": [
                    "today", "tomorrow", "day_after_tomorrow", "next_week",
                    "friday", "monday", "today_evening", "morning", 
                    "afternoon", "end_of_day", "time_specific", None
                ],
                "description": "Подсказка о дедлайне должна быть из допустимого списка"
            }
        },
        "confidence_thresholds": {
            "auto_materialize": 0.89,
            "review_needed": 0.60,
            "low_confidence": 0.59,
            "description": "Пороги уверенности для автоматической материализации"
        },
        "error_messages": {
            "invalid_json": "Не удалось разобрать JSON-ответ от LLM",
            "missing_fields": "Ответ LLM не содержит обязательных полей",
            "invalid_confidence": "Уверенность должна быть от 0.0 до 1.0",
            "invalid_auto_flag": "Флаг автоматической материализации должен быть boolean",
            "vague_input": "Ввод слишком расплывчатый для создания задачи",
            "no_action_verb": "Ввод не содержит ясного действия для задачи",
            "fallback_triggered": "Использовано резервное поведение: создана базовая задача"
        },
        "success_messages": {
            "auto_materialized": "Задача автоматически материализована (высокая уверенность)",
            "review_needed": "Задача требует проверки (средняя уверенность)",
            "low_confidence": "Низкая уверенность: задача создана для ручной доработки"
        }
    },
    
    "en": {
        "field_validation": {
            "title": {
                "required": True,
                "min_length": 3,
                "max_length": 200,
                "description": "Task title must be clear and contain an action"
            },
            "description": {
                "required": False,
                "max_length": 1000,
                "description": "Task description (optional)"
            },
            "priority": {
                "allowed_values": ["high", "medium", "low", None],
                "description": "Priority must be one of: high, medium, low"
            },
            "deadline_hint": {
                "allowed_values": [
                    "today", "tomorrow", "day_after_tomorrow", "next_week",
                    "friday", "monday", "today_evening", "morning", 
                    "afternoon", "end_of_day", "time_specific", None
                ],
                "description": "Deadline hint must be from the allowed list"
            }
        },
        "confidence_thresholds": {
            "auto_materialize": 0.89,
            "review_needed": 0.60,
            "low_confidence": 0.59,
            "description": "Confidence thresholds for auto-materialization"
        },
        "error_messages": {
            "invalid_json": "Failed to parse JSON response from LLM",
            "missing_fields": "LLM response missing required fields",
            "invalid_confidence": "Confidence must be between 0.0 and 1.0",
            "invalid_auto_flag": "Auto-materialize flag must be boolean",
            "vague_input": "Input too vague for task creation",
            "no_action_verb": "Input lacks clear action for task",
            "fallback_triggered": "Fallback behavior used: created basic task"
        },
        "success_messages": {
            "auto_materialized": "Task auto-materialized (high confidence)",
            "review_needed": "Task requires review (medium confidence)",
            "low_confidence": "Low confidence: task created for manual refinement"
        }
    }
}

def validate_task_draft(task_draft: Dict[str, Any], language: str = "ru") -> Dict[str, Any]:
    """
    Validate task draft against language-specific rules.
    
    Args:
        task_draft: The extracted task data
        language: Language code ("ru" or "en")
        
    Returns:
        Dict with validation results
    """
    if language not in ["ru", "en"]:
        language = "ru"  # Default to Russian
    
    rules = VALIDATION_RULES[language]
    validation_result = {
        "valid": True,
        "errors": [],
        "warnings": [],
        "field_errors": {}
    }
    
    # Validate required fields
    for field_name, field_rules in rules["field_validation"].items():
        if field_rules["required"]:
            if field_name not in task_draft or task_draft[field_name] is None:
                validation_result["valid"] = False
                validation_result["errors"].append(f"Missing required field: {field_name}")
                validation_result["field_errors"][field_name] = "required"
        
        # Validate field value if present
        if field_name in task_draft and task_draft[field_name] is not None:
            value = task_draft[field_name]
            
            # Length validation for string fields
            if isinstance(value, str):
                if "min_length" in field_rules and len(value) < field_rules["min_length"]:
                    validation_result["warnings"].append(
                        f"Field {field_name} is too short (min {field_rules['min_length']} chars)"
                    )
                if "max_length" in field_rules and len(value) > field_rules["max_length"]:
                    validation_result["warnings"].append(
                        f"Field {field_name} is too long (max {field_rules['max_length']} chars)"
                    )
            
            # Allowed values validation
            if "allowed_values" in field_rules and value not in field_rules["allowed_values"]:
                validation_result["valid"] = False
                validation_result["errors"].append(
                    f"Invalid value for {field_name}: {value}"
                )
                validation_result["field_errors"][field_name] = "invalid_value"
    
    return validation_result

def validate_confidence_response(confidence_data: Dict[str, Any], language: str = "ru") -> Dict[str, Any]:
    """
    Validate confidence response from LLM.
    
    Args:
        confidence_data: Confidence scoring data
        language: Language code ("ru" or "en")
        
    Returns:
        Dict with validation results
    """
    if language not in ["ru", "en"]:
        language = "ru"
    
    rules = VALIDATION_RULES[language]
    validation_result = {
        "valid": True,
        "errors": [],
        "warnings": []
    }
    
    # Validate confidence score
    confidence = confidence_data.get("score")
    if confidence is None:
        validation_result["valid"] = False
        validation_result["errors"].append(rules["error_messages"]["invalid_confidence"])
    elif not isinstance(confidence, (int, float)) or not (0.0 <= confidence <= 1.0):
        validation_result["valid"] = False
        validation_result["errors"].append(rules["error_messages"]["invalid_confidence"])
    
    # Validate auto-materialize flag
    auto_flag = confidence_data.get("can_auto_materialize")
    if auto_flag is None:
        validation_result["valid"] = False
        validation_result["errors"].append(rules["error_messages"]["invalid_auto_flag"])
    elif not isinstance(auto_flag, bool):
        validation_result["valid"] = False
        validation_result["errors"].append(rules["error_messages"]["invalid_auto_flag"])
    
    # Validate reason field
    reason = confidence_data.get("reason")
    if not reason or not isinstance(reason, str):
        validation_result["warnings"].append("Missing or invalid reason for confidence")
    
    return validation_result

def get_validation_message(message_key: str, language: str = "ru") -> str:
    """Get validation message in specified language."""
    if language not in ["ru", "en"]:
        language = "ru"
    
    if message_key in VALIDATION_RULES[language]["error_messages"]:
        return VALIDATION_RULES[language]["error_messages"][message_key]
    elif message_key in VALIDATION_RULES[language]["success_messages"]:
        return VALIDATION_RULES[language]["success_messages"][message_key]
    
    return f"Unknown message key: {message_key}"