"""Unit tests for LLM client."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from opti.agents.llm_client import LLMClient, LLMClientError, LLMMessage, LLMResponse


@pytest.fixture
def mock_config():
    """Mock configuration."""
    with patch("opti.agents.llm_client.get_config") as mock:
        config = MagicMock()
        config.llm.api_key = "test_api_key"
        config.llm.default_model = "test/model"
        config.llm.timeout_seconds = 10
        config.llm.max_retries = 3
        mock.return_value = config
        yield config


@pytest.fixture
def llm_client(mock_config):
    """Create LLM client instance."""
    return LLMClient(api_key="test_api_key")


@pytest.mark.asyncio
async def test_llm_client_initialization(mock_config):
    """Test LLM client initialization."""
    client = LLMClient()
    
    assert client.api_key == "test_api_key"
    assert client.model == "test/model"
    assert client.timeout == 10
    assert client.max_retries == 3
    
    await client.close()


@pytest.mark.asyncio
async def test_llm_client_no_api_key():
    """Test LLM client fails without API key."""
    with patch("opti.agents.llm_client.get_config") as mock:
        config = MagicMock()
        config.llm.api_key = ""
        config.llm.default_model = "test/model"
        config.llm.timeout_seconds = 10
        config.llm.max_retries = 3
        mock.return_value = config
        
        with pytest.raises(LLMClientError, match="API key is required"):
            LLMClient()


@pytest.mark.asyncio
async def test_complete_success(llm_client):
    """Test successful completion request."""
    mock_response = {
        "choices": [
            {
                "message": {"content": "Test response"},
                "finish_reason": "stop"
            }
        ],
        "model": "test/model",
        "usage": {"prompt_tokens": 10, "completion_tokens": 5}
    }
    
    with patch.object(llm_client._client, "post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response
        )
        mock_post.return_value.raise_for_status = MagicMock()
        
        messages = [
            LLMMessage(role="system", content="You are a helpful assistant"),
            LLMMessage(role="user", content="Hello")
        ]
        
        response = await llm_client.complete(messages)
        
        assert isinstance(response, LLMResponse)
        assert response.content == "Test response"
        assert response.model == "test/model"
        assert response.finish_reason == "stop"
        assert response.usage["prompt_tokens"] == 10


@pytest.mark.asyncio
async def test_complete_rate_limit_retry(llm_client):
    """Test retry on rate limit."""
    mock_response_429 = MagicMock(status_code=429, text="Rate limited")
    mock_response_200 = {
        "choices": [{"message": {"content": "Success"}, "finish_reason": "stop"}],
        "model": "test/model",
        "usage": {}
    }
    
    with patch.object(llm_client._client, "post") as mock_post:
        # First call returns 429, second succeeds
        mock_post.side_effect = [
            AsyncMock(status_code=429, text="Rate limited"),
            AsyncMock(status_code=200, json=lambda: mock_response_200)
        ]
        mock_post.return_value.raise_for_status = MagicMock()
        
        with patch("asyncio.sleep") as mock_sleep:
            messages = [LLMMessage(role="user", content="Test")]
            response = await llm_client.complete(messages)
            
            assert response.content == "Success"
            assert mock_post.call_count == 2
            mock_sleep.assert_called_once()


@pytest.mark.asyncio
async def test_complete_client_error_no_retry(llm_client):
    """Test client error (4xx) doesn't retry."""
    with patch.object(llm_client._client, "post") as mock_post:
        mock_response = MagicMock(status_code=400, text="Bad request")
        mock_http_response = MagicMock(status_code=400, text="Bad request")
        mock_http_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Bad request", request=MagicMock(), response=mock_response
        )
        mock_post.return_value = mock_http_response
        
        messages = [LLMMessage(role="user", content="Test")]
        
        with pytest.raises(LLMClientError, match="API error"):
            await llm_client.complete(messages)
        
        assert mock_post.call_count == 1


@pytest.mark.asyncio
async def test_complete_server_error_retry(llm_client):
    """Test server error (5xx) retries."""
    with patch.object(llm_client._client, "post") as mock_post:
        mock_response = MagicMock(status_code=500, text="Server error")
        mock_http_response = MagicMock(status_code=500, text="Server error")
        mock_http_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error", request=MagicMock(), response=mock_response
        )
        mock_post.return_value = mock_http_response
        
        with patch("asyncio.sleep"):
            messages = [LLMMessage(role="user", content="Test")]
            
            with pytest.raises(LLMClientError, match="Failed after"):
                await llm_client.complete(messages)
            
            assert mock_post.call_count == 3  # max_retries


@pytest.mark.asyncio
async def test_complete_json_success(llm_client):
    """Test successful JSON completion."""
    json_content = {"key": "value", "number": 42}
    mock_response = {
        "choices": [
            {
                "message": {"content": json.dumps(json_content)},
                "finish_reason": "stop"
            }
        ],
        "model": "test/model",
        "usage": {}
    }
    
    with patch.object(llm_client._client, "post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response
        )
        mock_post.return_value.raise_for_status = MagicMock()
        
        messages = [LLMMessage(role="user", content="Return JSON")]
        response = await llm_client.complete_json(messages)
        
        assert response == json_content


@pytest.mark.asyncio
async def test_complete_json_with_markdown(llm_client):
    """Test JSON extraction from markdown code blocks."""
    json_content = {"key": "value"}
    markdown_response = f"```json\n{json.dumps(json_content)}\n```"
    
    mock_response = {
        "choices": [
            {
                "message": {"content": markdown_response},
                "finish_reason": "stop"
            }
        ],
        "model": "test/model",
        "usage": {}
    }
    
    with patch.object(llm_client._client, "post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response
        )
        mock_post.return_value.raise_for_status = MagicMock()
        
        messages = [LLMMessage(role="user", content="Return JSON")]
        response = await llm_client.complete_json(messages)
        
        assert response == json_content


@pytest.mark.asyncio
async def test_complete_json_invalid(llm_client):
    """Test invalid JSON response."""
    mock_response = {
        "choices": [
            {
                "message": {"content": "Not valid JSON"},
                "finish_reason": "stop"
            }
        ],
        "model": "test/model",
        "usage": {}
    }
    
    with patch.object(llm_client._client, "post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response
        )
        mock_post.return_value.raise_for_status = MagicMock()
        
        messages = [LLMMessage(role="user", content="Return JSON")]
        
        with pytest.raises(LLMClientError, match="Invalid JSON"):
            await llm_client.complete_json(messages)


@pytest.mark.asyncio
async def test_context_manager(mock_config):
    """Test async context manager."""
    async with LLMClient(api_key="test_key") as client:
        assert client.api_key == "test_key"
    
    # Client should be closed after context exit
    # (we can't easily test this without accessing internals)
