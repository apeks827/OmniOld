"""Unit tests for Phase 7b confidence calibration.

Tests the exact examples from the calibration task to ensure correct routing.
"""

import pytest
from opti.core.llm_service import LLMService


@pytest.mark.asyncio
async def test_high_confidence_russian_deadline():
    """High-confidence RU: 'Отправить квартальный отчет к пятнице' should be >= 0.90."""
    service = LLMService()
    result = await service.extract_task_draft_with_confidence("Отправить квартальный отчет к пятнице")
    
    assert result is not None
    confidence = result["confidence"]
    
    assert confidence["score"] >= 0.90, f"Expected >= 0.90, got {confidence['score']}"
    assert confidence["can_auto_materialize"] is True
    assert result["task"]["deadline_hint"] == "friday"


@pytest.mark.asyncio
async def test_low_confidence_russian_vague():
    """Low-confidence RU: 'Сделать что-нибудь' should be < 0.60."""
    service = LLMService()
    result = await service.extract_task_draft_with_confidence("Сделать что-нибудь")
    
    assert result is not None
    confidence = result["confidence"]
    
    assert confidence["score"] < 0.60, f"Expected < 0.60, got {confidence['score']}"
    assert confidence["can_auto_materialize"] is False


@pytest.mark.asyncio
async def test_high_confidence_english_deadline_time():
    """High-confidence EN: 'Call dentist tomorrow at 2pm' should be >= 0.90."""
    service = LLMService()
    result = await service.extract_task_draft_with_confidence("Call dentist tomorrow at 2pm")
    
    assert result is not None
    confidence = result["confidence"]
    
    assert confidence["score"] >= 0.90, f"Expected >= 0.90, got {confidence['score']}"
    assert confidence["can_auto_materialize"] is True
    assert result["task"]["deadline_hint"] in ["tomorrow", "tomorrow_time"]


@pytest.mark.asyncio
async def test_confidence_dimensions_breakdown():
    """Verify that confidence dimensions are calculated correctly."""
    service = LLMService()
    
    # High-confidence case
    result_high = await service.extract_task_draft_with_confidence("Отправить квартальный отчет к пятнице")
    dims_high = result_high["confidence"]["dimensions"]
    
    assert "title_clarity" in dims_high
    assert "structure_completeness" in dims_high
    assert "input_quality" in dims_high
    
    # Title should be high (action verb present)
    assert dims_high["title_clarity"] >= 0.90
    # Structure should be high (deadline present)
    assert dims_high["structure_completeness"] >= 0.80
    # Input quality should be high (no vague phrases)
    assert dims_high["input_quality"] >= 0.90
    
    # Low-confidence case
    result_low = await service.extract_task_draft_with_confidence("Сделать что-нибудь")
    dims_low = result_low["confidence"]["dimensions"]
    
    # Title should be low (vague phrase overrides action verb)
    assert dims_low["title_clarity"] <= 0.40
    # Input quality should be low (vague phrase)
    assert dims_low["input_quality"] <= 0.30


@pytest.mark.asyncio
async def test_action_verb_detection_russian():
    """Verify Russian action verbs are properly detected."""
    service = LLMService()
    
    test_cases = [
        ("Отправить отчет", True, "отправить"),
        ("Позвонить клиенту", True, "позвонить"),
        ("Купить продукты", True, "купить"),
        ("Подумать о проекте", False, "подумать (not action)"),
    ]
    
    for text, should_be_high, description in test_cases:
        result = await service.extract_task_draft_with_confidence(text)
        clarity = result["confidence"]["dimensions"]["title_clarity"]
        
        if should_be_high:
            assert clarity >= 0.90, f"{description}: expected high clarity, got {clarity}"
        else:
            # "подумать" is vague, should be penalized
            assert clarity <= 0.50, f"{description}: expected low clarity, got {clarity}"


@pytest.mark.asyncio
async def test_action_verb_detection_english():
    """Verify English action verbs are properly detected."""
    service = LLMService()
    
    test_cases = [
        ("Call the client", True),
        ("Buy groceries", True),
        ("Submit the report", True),
        ("Think about the project", False),  # vague
    ]
    
    for text, should_be_high in test_cases:
        result = await service.extract_task_draft_with_confidence(text)
        clarity = result["confidence"]["dimensions"]["title_clarity"]
        
        if should_be_high:
            assert clarity >= 0.90, f"{text}: expected high clarity, got {clarity}"
        else:
            assert clarity <= 0.50, f"{text}: expected low clarity, got {clarity}"


@pytest.mark.asyncio
async def test_deadline_boost():
    """Verify that deadline presence significantly boosts structure score."""
    service = LLMService()
    
    # With deadline
    result_with = await service.extract_task_draft_with_confidence("Отправить отчет к пятнице")
    structure_with = result_with["confidence"]["dimensions"]["structure_completeness"]
    
    # Without deadline
    result_without = await service.extract_task_draft_with_confidence("Отправить отчет")
    structure_without = result_without["confidence"]["dimensions"]["structure_completeness"]
    
    # Deadline should add at least 0.3 to structure score
    assert structure_with >= structure_without + 0.3, \
        f"Deadline boost insufficient: with={structure_with}, without={structure_without}"


@pytest.mark.asyncio
async def test_vague_phrase_penalty():
    """Verify that vague phrases strongly penalize confidence."""
    service = LLMService()
    
    vague_cases = [
        "Сделать что-нибудь",
        "Может быть позвонить",
        "Подумать о чём-то",
        "Something about the meeting",
        "Maybe call someone",
    ]
    
    for text in vague_cases:
        result = await service.extract_task_draft_with_confidence(text)
        score = result["confidence"]["score"]
        
        assert score < 0.60, f"Vague phrase '{text}' should score < 0.60, got {score}"
        assert result["confidence"]["can_auto_materialize"] is False


@pytest.mark.asyncio
async def test_calibration_edge_cases():
    """Test edge cases near threshold boundaries."""
    service = LLMService()
    
    # Should be just above 0.90 (action + deadline)
    result_high = await service.extract_task_draft_with_confidence("Позвонить завтра")
    assert result_high["confidence"]["score"] >= 0.90
    
    # Should be in medium range (action but no deadline, no vague)
    result_med = await service.extract_task_draft_with_confidence("Проверить статус")
    score_med = result_med["confidence"]["score"]
    assert 0.60 <= score_med < 0.90, f"Expected medium range, got {score_med}"
    
    # Should be low (vague phrase)
    result_low = await service.extract_task_draft_with_confidence("Что-то сделать")
    assert result_low["confidence"]["score"] < 0.60
