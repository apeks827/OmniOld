"""Integration tests for suggestions API."""
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from opti.api.main import app
from opti.domain.suggestions.models import SuggestionStatus


@pytest.mark.asyncio
async def test_generate_suggestions_success():
    """Test successful suggestion generation."""
    mock_suggestions = [
        {
            "id": "suggestion_1",
            "user_id": "placeholder_user_id",
            "trigger_context": {"test": "context"},
            "suggested_task": {"title": "Test task"},
            "suggested_slot": None,
            "reasoning": "Test reasoning",
            "confidence": 0.8,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat(),
            "responded_at": None,
            "response_action": None,
            "metadata": {"suggestion_type": "create_task"}
        }
    ]
    
    with patch("opti.api.routers.suggestions.get_suggestion_agent") as mock_agent:
        mock_agent_instance = AsyncMock()
        mock_agent_instance.generate_suggestions.return_value = [
            type('Suggestion', (), s)() for s in mock_suggestions
        ]
        mock_agent.return_value = mock_agent_instance
        
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/suggestions/generate?max_suggestions=3")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


@pytest.mark.asyncio
async def test_list_suggestions():
    """Test listing suggestions."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/suggestions/")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_list_suggestions_with_filters():
    """Test listing suggestions with status filter."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/suggestions/?status=pending&limit=10&offset=0")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_suggestion_not_found():
    """Test getting non-existent suggestion."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/suggestions/nonexistent_id")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_accept_suggestion_not_found():
    """Test accepting non-existent suggestion."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/suggestions/nonexistent_id/accept")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_reject_suggestion_not_found():
    """Test rejecting non-existent suggestion."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/suggestions/nonexistent_id/reject")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_accept_reject_flow(test_db):
    """Test full accept/reject flow with real database."""
    from opti.domain.suggestions import SuggestionRepository, SuggestionService
    from opti.domain.suggestions.models import Suggestion, SuggestionCreate
    
    # Create a suggestion
    repo = SuggestionRepository(test_db)
    service = SuggestionService(repo)
    
    suggestion_data = SuggestionCreate(
        trigger_context={"test": "context"},
        suggested_task={"title": "Test task"},
        reasoning="Test reasoning",
        confidence=0.8,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    
    suggestion = await service.create_suggestion(
        user_id="placeholder_user_id",
        suggestion_data=suggestion_data,
    )
    
    assert suggestion.status == SuggestionStatus.PENDING
    
    # Accept the suggestion
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/suggestions/{suggestion.id}/accept")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == SuggestionStatus.ACCEPTED
    assert data["response_action"] == "accepted"
    
    # Try to reject already accepted suggestion (should still return 200 but not change)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(f"/suggestions/{suggestion.id}/reject")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == SuggestionStatus.ACCEPTED  # Status unchanged


@pytest.mark.asyncio
async def test_generate_suggestions_with_language():
    """Test suggestion generation with language parameter."""
    with patch("opti.api.routers.suggestions.get_suggestion_agent") as mock_agent:
        mock_agent_instance = AsyncMock()
        mock_agent_instance.generate_suggestions.return_value = []
        mock_agent.return_value = mock_agent_instance
        
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/suggestions/generate?language=en")
        
        assert response.status_code == 200
        mock_agent_instance.generate_suggestions.assert_called_once()
        call_kwargs = mock_agent_instance.generate_suggestions.call_args.kwargs
        assert call_kwargs["language"] == "en"


@pytest.mark.asyncio
async def test_generate_suggestions_max_limit():
    """Test suggestion generation respects max limit."""
    with patch("opti.api.routers.suggestions.get_suggestion_agent") as mock_agent:
        mock_agent_instance = AsyncMock()
        mock_agent_instance.generate_suggestions.return_value = []
        mock_agent.return_value = mock_agent_instance
        
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/suggestions/generate?max_suggestions=10")
        
        assert response.status_code == 200
        call_kwargs = mock_agent_instance.generate_suggestions.call_args.kwargs
        assert call_kwargs["max_suggestions"] == 10


@pytest.mark.asyncio
async def test_accept_suggestion_with_feedback(test_db):
    """Test accepting suggestion with feedback."""
    from opti.domain.suggestions import SuggestionRepository, SuggestionService
    from opti.domain.suggestions.models import SuggestionCreate
    
    # Create a suggestion
    repo = SuggestionRepository(test_db)
    service = SuggestionService(repo)
    
    suggestion_data = SuggestionCreate(
        trigger_context={"test": "context"},
        reasoning="Test reasoning",
        confidence=0.8,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    
    suggestion = await service.create_suggestion(
        user_id="placeholder_user_id",
        suggestion_data=suggestion_data,
    )
    
    # Accept with feedback
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/suggestions/{suggestion.id}/accept",
            json={"action": "accepted", "feedback": "Great suggestion!"}
        )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == SuggestionStatus.ACCEPTED
