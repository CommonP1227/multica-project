"""
Unified LLM API client.

Provides a consistent interface for calling LLM APIs (OpenAI-compatible).
Handles request/response formatting, error handling, and retry logic.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

import httpx

from .config import LLMConfig

logger = logging.getLogger(__name__)

# Default timeout for LLM requests (seconds)
DEFAULT_TIMEOUT = 120


class LLMError(Exception):
    """Base exception for LLM client errors."""
    pass


class LLMConfigError(LLMError):
    """Configuration validation error."""
    pass


class LLMRequestError(LLMError):
    """API request error."""
    pass


class LLMResponseError(LLMError):
    """Response parsing error."""
    pass


class LLMClient:
    """Unified LLM API client.

    Supports any OpenAI-compatible API endpoint. Users configure
    their own API key, base URL, and model ID.

    Usage:
        config = LLMConfig(api_key="sk-...", base_url="https://api.openai.com/v1", model_id="gpt-4o")
        client = LLMClient(config)
        response = client.chat("Analyze this CS2 data...", system_prompt="You are a CS2 coach.")
    """

    def __init__(self, config: LLMConfig):
        """Initialize client with configuration.

        Args:
            config: LLM configuration with API key, base URL, model ID.

        Raises:
            LLMConfigError: If configuration is invalid.
        """
        errors = config.validate()
        if errors:
            raise LLMConfigError(f"Invalid config: {'; '.join(errors)}")
        self.config = config
        self._client = httpx.Client(timeout=DEFAULT_TIMEOUT)

    def chat(
        self,
        user_message: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        response_format: Optional[dict] = None,
    ) -> str:
        """Send a chat completion request.

        Args:
            user_message: The user message content.
            system_prompt: Optional system prompt for context.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.
            response_format: Optional response format (e.g. {"type": "json_object"}).

        Returns:
            The assistant's response content as a string.

        Raises:
            LLMRequestError: If the API request fails.
            LLMResponseError: If the response cannot be parsed.
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_message})

        payload: dict[str, Any] = {
            "model": self.config.model_id,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
        }
        if response_format:
            payload["response_format"] = response_format

        url = f"{self.config.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = self._client.post(url, json=payload, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise LLMRequestError(
                f"API request failed with status {e.response.status_code}: {e.response.text}"
            ) from e
        except httpx.RequestError as e:
            raise LLMRequestError(f"API request failed: {e}") from e

        try:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise LLMResponseError(f"Failed to parse API response: {e}") from e

    def chat_json(
        self,
        user_message: str,
        system_prompt: str = "",
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict:
        """Send a chat request expecting JSON output.

        Automatically requests JSON response format and parses the result.

        Args:
            user_message: The user message content.
            system_prompt: Optional system prompt.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.

        Returns:
            Parsed JSON response as a dictionary.

        Raises:
            LLMRequestError: If the API request fails.
            LLMResponseError: If the response is not valid JSON.
        """
        # Ensure system prompt mentions JSON output
        if system_prompt and "json" not in system_prompt.lower():
            system_prompt += "\n\nYou MUST respond with valid JSON only, no markdown or explanation."

        content = self.chat(
            user_message=user_message,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )

        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            # Try to extract JSON from markdown code blocks
            if "```json" in content:
                start = content.index("```json") + 7
                end = content.index("```", start)
                return json.loads(content[start:end].strip())
            elif "```" in content:
                start = content.index("```") + 3
                end = content.index("```", start)
                return json.loads(content[start:end].strip())
            raise LLMResponseError(f"Response is not valid JSON: {e}") from e

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> LLMClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
