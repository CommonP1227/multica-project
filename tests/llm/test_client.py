"""Tests for LLM client."""

import json
from unittest.mock import Mock, patch, MagicMock

import httpx
import pytest

from cs2_replay_analyzer.llm.client import (
    LLMClient,
    LLMError,
    LLMConfigError,
    LLMRequestError,
    LLMResponseError,
)
from cs2_replay_analyzer.llm.config import LLMConfig


@pytest.fixture
def valid_config():
    """Create a valid LLM config for testing."""
    return LLMConfig(
        api_key="sk-test123",
        base_url="https://api.openai.com/v1",
        model_id="gpt-4o",
    )


@pytest.fixture
def mock_client(valid_config):
    """Create an LLMClient with mocked HTTP client."""
    client = LLMClient(valid_config)
    client._client = MagicMock()
    return client


class TestLLMClient:
    """Test LLMClient functionality."""

    def test_init_with_valid_config(self, valid_config):
        """Test client initialization with valid config."""
        client = LLMClient(valid_config)
        assert client.config == valid_config

    def test_init_with_invalid_config(self):
        """Test client initialization fails with invalid config."""
        config = LLMConfig()  # Missing API key
        with pytest.raises(LLMConfigError) as exc_info:
            LLMClient(config)
        assert "Invalid config" in str(exc_info.value)

    def test_chat_basic(self, mock_client):
        """Test basic chat completion."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello!"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        result = mock_client.chat("Test message")
        assert result == "Hello!"

    def test_chat_with_system_prompt(self, mock_client):
        """Test chat with system prompt."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Response"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        result = mock_client.chat("User msg", system_prompt="System msg")

        # Verify the request payload
        call_args = mock_client._client.post.call_args
        payload = call_args.kwargs.get("json") or call_args[1].get("json")
        messages = payload["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "System msg"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "User msg"

    def test_chat_with_custom_params(self, mock_client):
        """Test chat with custom temperature and max_tokens."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Response"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        mock_client.chat("Test", temperature=0.5, max_tokens=1000)

        call_args = mock_client._client.post.call_args
        payload = call_args.kwargs.get("json") or call_args[1].get("json")
        assert payload["temperature"] == 0.5
        assert payload["max_tokens"] == 1000

    def test_chat_with_response_format(self, mock_client):
        """Test chat with response format."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '{"key": "value"}'}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        mock_client.chat("Test", response_format={"type": "json_object"})

        call_args = mock_client._client.post.call_args
        payload = call_args.kwargs.get("json") or call_args[1].get("json")
        assert payload["response_format"] == {"type": "json_object"}

    def test_chat_json_success(self, mock_client):
        """Test chat_json returns parsed JSON."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '{"score": 85}'}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        result = mock_client.chat_json("Analyze this")
        assert result == {"score": 85}

    def test_chat_json_markdown_fallback(self, mock_client):
        """Test chat_json extracts JSON from markdown code blocks."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '```json\n{"score": 90}\n```'}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        result = mock_client.chat_json("Analyze this")
        assert result == {"score": 90}

    def test_chat_http_error(self, mock_client):
        """Test chat raises LLMRequestError on HTTP error."""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "401", request=Mock(), response=mock_response
        )
        mock_client._client.post.return_value = mock_response

        with pytest.raises(LLMRequestError) as exc_info:
            mock_client.chat("Test")
        assert "401" in str(exc_info.value)

    def test_chat_network_error(self, mock_client):
        """Test chat raises LLMRequestError on network error."""
        mock_client._client.post.side_effect = httpx.ConnectError("Connection refused")

        with pytest.raises(LLMRequestError):
            mock_client.chat("Test")

    def test_chat_invalid_response(self, mock_client):
        """Test chat raises LLMResponseError on invalid response."""
        mock_response = Mock()
        mock_response.json.return_value = {"invalid": "structure"}
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        with pytest.raises(LLMResponseError):
            mock_client.chat("Test")

    def test_chat_json_invalid_json(self, mock_client):
        """Test chat_json raises LLMResponseError on invalid JSON."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "not json at all"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        with pytest.raises(LLMResponseError):
            mock_client.chat_json("Test")

    def test_context_manager(self, valid_config):
        """Test client works as context manager."""
        with LLMClient(valid_config) as client:
            assert client is not None
        # Should not raise after exit

    def test_url_construction(self, mock_client):
        """Test API URL is constructed correctly."""
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "ok"}}]
        }
        mock_response.raise_for_status = Mock()
        mock_client._client.post.return_value = mock_response

        mock_client.chat("Test")

        call_args = mock_client._client.post.call_args
        url = call_args[0][0] if call_args[0] else call_args.kwargs.get("url")
        assert url == "https://api.openai.com/v1/chat/completions"

    def test_url_trailing_slash(self):
        """Test URL handles trailing slash in base URL."""
        config = LLMConfig(
            api_key="sk-test",
            base_url="https://api.openai.com/v1/",
            model_id="gpt-4o",
        )
        client = LLMClient(config)
        client._client = MagicMock()

        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "ok"}}]
        }
        mock_response.raise_for_status = Mock()
        client._client.post.return_value = mock_response

        client.chat("Test")

        call_args = client._client.post.call_args
        url = call_args[0][0] if call_args[0] else call_args.kwargs.get("url")
        assert url == "https://api.openai.com/v1/chat/completions"
        assert "//" not in url.split("://", 1)[1]  # No double slashes except after protocol
