"""Unit test for LLM response_format fallback behavior.

Regression test for omniroute/simple-tasks compatibility:
- Some models return empty choices when response_format=json_object is set
- LLMService should retry without response_format and parse markdown-wrapped JSON
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from opti.core.llm_service import LLMService


@pytest.mark.asyncio
async def test_chat_json_fallback_on_empty_choices():
    """
    Test that _chat_json retries without response_format when first call returns empty choices.

    Scenario:
    1. First call with response_format returns {"choices": []}
    2. Second call without response_format returns markdown-wrapped JSON
    3. Result is cleaned and returned
    """
    service = LLMService()

    # Mock httpx.AsyncClient to simulate omniroute/simple-tasks behavior
    with patch("opti.core.llm_service.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_context = AsyncMock()
        mock_context.__aenter__.return_value = mock_client
        mock_client_class.return_value = mock_context

        # First call: empty choices with response_format
        first_response = MagicMock()
        first_response.json.return_value = {
            "id": "test-1",
            "choices": [],
            "usage": {"prompt_tokens": 10, "completion_tokens": 0}
        }
        first_response.raise_for_status = MagicMock()

        # Second call: markdown-wrapped JSON without response_format
        second_response = MagicMock()
        second_response.json.return_value = {
            "id": "test-2",
            "choices": [{
                "message": {
                    "content": '```json\n{"estimated_duration_minutes": 30}\n```'
                }
            }]
        }
        second_response.raise_for_status = MagicMock()

        mock_client.post = AsyncMock(side_effect=[first_response, second_response])

        result = await service._chat_json(
            sys_prompt="Return JSON",
            usr_prompt="Estimate duration"
        )

        # Should have made two calls
        assert mock_client.post.call_count == 2

        # First call should have response_format
        first_call_payload = mock_client.post.call_args_list[0][1]["json"]
        assert "response_format" in first_call_payload
        assert first_call_payload["response_format"] == {"type": "json_object"}

        # Second call should NOT have response_format
        second_call_payload = mock_client.post.call_args_list[1][1]["json"]
        assert "response_format" not in second_call_payload

        # Result should be cleaned JSON (no markdown fences)
        assert result == '{"estimated_duration_minutes": 30}'


@pytest.mark.asyncio
async def test_chat_json_no_fallback_when_first_succeeds():
    """
    Test that _chat_json does NOT retry when first call succeeds.
    """
    service = LLMService()

    with patch("opti.core.llm_service.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_context = AsyncMock()
        mock_context.__aenter__.return_value = mock_client
        mock_client_class.return_value = mock_context

        # First call succeeds with clean JSON
        first_response = MagicMock()
        first_response.json.return_value = {
            "id": "test-1",
            "choices": [{
                "message": {
                    "content": '{"estimated_duration_minutes": 45}'
                }
            }]
        }
        first_response.raise_for_status = MagicMock()

        mock_client.post = AsyncMock(return_value=first_response)

        result = await service._chat_json(
            sys_prompt="Return JSON",
            usr_prompt="Estimate duration"
        )

        # Should have made only one call
        assert mock_client.post.call_count == 1

        # Result should be returned as-is
        assert result == '{"estimated_duration_minutes": 45}'


@pytest.mark.asyncio
async def test_chat_json_markdown_fence_variants():
    """
    Test that markdown fence cleaning handles different variants.
    """
    service = LLMService()

    test_cases = [
        ('```json\n{"ok": true}\n```', '{"ok": true}'),
        ('```\n{"ok": true}\n```', '{"ok": true}'),
        ('{"ok": true}', '{"ok": true}'),  # no fences
        ('  ```json\n{"ok": true}\n```  ', '{"ok": true}'),  # with whitespace
    ]

    for input_content, expected_output in test_cases:
        with patch("opti.core.llm_service.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_context = AsyncMock()
            mock_context.__aenter__.return_value = mock_client
            mock_client_class.return_value = mock_context

            # First call returns empty, second returns test content
            first_response = MagicMock()
            first_response.json.return_value = {"choices": []}
            first_response.raise_for_status = MagicMock()

            second_response = MagicMock()
            second_response.json.return_value = {
                "choices": [{"message": {"content": input_content}}]
            }
            second_response.raise_for_status = MagicMock()

            mock_client.post = AsyncMock(side_effect=[first_response, second_response])

            result = await service._chat_json(
                sys_prompt="Return JSON",
                usr_prompt="test"
            )

            assert result == expected_output, f"Failed for input: {input_content}"
