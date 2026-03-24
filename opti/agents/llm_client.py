"""LLM client for OpenRouter API integration."""
import asyncio
import json
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field

from ..shared.config import get_config
from ..shared.logging import get_logger

logger = get_logger(__name__)


class LLMMessage(BaseModel):
    """LLM message structure."""
    
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str


class LLMResponse(BaseModel):
    """LLM response structure."""
    
    content: str
    model: str
    usage: Dict[str, int] = Field(default_factory=dict)
    finish_reason: Optional[str] = None


class LLMClientError(Exception):
    """Base exception for LLM client errors."""
    pass


class LLMClient:
    """Client for interacting with LLM providers via OpenRouter."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
    ):
        config = get_config().llm
        
        self.api_key = api_key or config.api_key
        self.model = model or config.default_model
        self.timeout = timeout or config.timeout_seconds
        self.max_retries = max_retries or config.max_retries
        self.base_url = "https://openrouter.ai/api/v1"
        
        if not self.api_key:
            raise LLMClientError("OpenRouter API key is required")
        
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": "https://github.com/opti-app",
                "X-Title": "Opti Personal OS",
            }
        )
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def complete(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
    ) -> LLMResponse:
        """
        Send a completion request to the LLM.
        
        Args:
            messages: List of conversation messages
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            model: Override default model
            
        Returns:
            LLMResponse with generated content
            
        Raises:
            LLMClientError: On API errors or network issues
        """
        model_to_use = model or self.model
        
        payload = {
            "model": model_to_use,
            "messages": [msg.model_dump() for msg in messages],
            "temperature": temperature,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(
                    f"LLM request attempt {attempt + 1}/{self.max_retries}",
                    extra={"model": model_to_use, "messages_count": len(messages)}
                )
                
                response = await self._client.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                )
                
                if response.status_code == 429:
                    # Rate limit - exponential backoff
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limited, waiting {wait_time}s before retry")
                    await asyncio.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                
                data = response.json()
                
                if "choices" not in data or not data["choices"]:
                    raise LLMClientError("No choices in LLM response")
                
                choice = data["choices"][0]
                message = choice.get("message", {})
                
                return LLMResponse(
                    content=message.get("content", ""),
                    model=data.get("model", model_to_use),
                    usage=data.get("usage", {}),
                    finish_reason=choice.get("finish_reason"),
                )
                
            except httpx.HTTPStatusError as e:
                last_error = e
                logger.error(
                    f"HTTP error on attempt {attempt + 1}: {e.response.status_code}",
                    extra={"response_body": e.response.text}
                )
                
                if e.response.status_code < 500:
                    # Client error - don't retry
                    raise LLMClientError(f"API error: {e.response.text}") from e
                
                # Server error - retry with backoff
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)
                    
            except httpx.RequestError as e:
                last_error = e
                logger.error(f"Network error on attempt {attempt + 1}: {e}")
                
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt
                    await asyncio.sleep(wait_time)
            
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
                raise LLMClientError(f"Unexpected error: {e}") from e
        
        # All retries exhausted
        raise LLMClientError(f"Failed after {self.max_retries} attempts: {last_error}") from last_error
    
    async def complete_json(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a completion request expecting JSON response.
        
        Args:
            messages: List of conversation messages
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            model: Override default model
            
        Returns:
            Parsed JSON response as dict
            
        Raises:
            LLMClientError: On API errors or invalid JSON
        """
        response = await self.complete(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model,
        )
        
        try:
            # Try to extract JSON from markdown code blocks if present
            content = response.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            
            return json.loads(content.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {response.content}")
            raise LLMClientError(f"Invalid JSON response: {e}") from e
