"""Tests for LLM configuration."""

import json
import os
import tempfile
from pathlib import Path

import pytest

from cs2_replay_analyzer.llm.config import LLMConfig


class TestLLMConfig:
    """Test LLMConfig dataclass and methods."""

    def test_default_values(self):
        """Test default configuration values."""
        config = LLMConfig()
        assert config.api_key == ""
        assert config.base_url == "https://api.openai.com/v1"
        assert config.model_id == "gpt-4o"
        assert config.max_tokens == 4096
        assert config.temperature == 0.3

    def test_custom_values(self):
        """Test custom configuration values."""
        config = LLMConfig(
            api_key="sk-test123",
            base_url="https://custom.api.com/v1",
            model_id="claude-3-opus",
            max_tokens=8192,
            temperature=0.5,
        )
        assert config.api_key == "sk-test123"
        assert config.base_url == "https://custom.api.com/v1"
        assert config.model_id == "claude-3-opus"
        assert config.max_tokens == 8192
        assert config.temperature == 0.5

    def test_validate_valid_config(self):
        """Test validation passes for valid config."""
        config = LLMConfig(api_key="sk-test", base_url="https://api.com", model_id="gpt-4o")
        errors = config.validate()
        assert errors == []
        assert config.is_valid() is True

    def test_validate_missing_api_key(self):
        """Test validation fails when API key is missing."""
        config = LLMConfig(base_url="https://api.com", model_id="gpt-4o")
        errors = config.validate()
        assert "API key is required" in errors
        assert config.is_valid() is False

    def test_validate_missing_base_url(self):
        """Test validation fails when base URL is missing."""
        config = LLMConfig(api_key="sk-test", base_url="", model_id="gpt-4o")
        errors = config.validate()
        assert "Base URL is required" in errors

    def test_validate_missing_model_id(self):
        """Test validation fails when model ID is missing."""
        config = LLMConfig(api_key="sk-test", base_url="https://api.com", model_id="")
        errors = config.validate()
        assert "Model ID is required" in errors

    def test_save_and_load(self, tmp_path):
        """Test saving and loading config to/from file."""
        config = LLMConfig(
            api_key="sk-test",
            base_url="https://api.com",
            model_id="gpt-4o",
            max_tokens=2048,
            temperature=0.7,
        )
        config_path = tmp_path / "config.json"
        config.save(config_path)

        loaded = LLMConfig.load(config_path)
        assert loaded.api_key == "sk-test"
        assert loaded.base_url == "https://api.com"
        assert loaded.model_id == "gpt-4o"
        assert loaded.max_tokens == 2048
        assert loaded.temperature == 0.7

    def test_load_from_env(self, monkeypatch):
        """Test loading config from environment variables."""
        monkeypatch.setenv("CS2_LLM_API_KEY", "sk-env-test")
        monkeypatch.setenv("CS2_LLM_BASE_URL", "https://env.api.com/v1")
        monkeypatch.setenv("CS2_LLM_MODEL_ID", "claude-3")

        config = LLMConfig.from_env()
        assert config.api_key == "sk-env-test"
        assert config.base_url == "https://env.api.com/v1"
        assert config.model_id == "claude-3"

    def test_env_overrides_file(self, tmp_path, monkeypatch):
        """Test that environment variables override config file."""
        # Save config file
        config = LLMConfig(api_key="sk-file", base_url="https://file.api.com", model_id="gpt-3.5")
        config_path = tmp_path / "config.json"
        config.save(config_path)

        # Set env vars
        monkeypatch.setenv("CS2_LLM_API_KEY", "sk-env")

        # Load - env should override file
        loaded = LLMConfig.load(config_path)
        assert loaded.api_key == "sk-env"
        assert loaded.base_url == "https://file.api.com"  # From file

    def test_save_creates_parent_dirs(self, tmp_path):
        """Test that save creates parent directories if needed."""
        config = LLMConfig(api_key="sk-test", base_url="https://api.com", model_id="gpt-4o")
        nested_path = tmp_path / "nested" / "dir" / "config.json"
        config.save(nested_path)
        assert nested_path.exists()

    def test_load_missing_file_returns_defaults(self, tmp_path):
        """Test loading from non-existent file returns defaults."""
        config = LLMConfig.load(tmp_path / "nonexistent.json")
        assert config.api_key == ""
        assert config.model_id == "gpt-4o"

    def test_load_invalid_json(self, tmp_path):
        """Test loading from invalid JSON file returns defaults."""
        bad_file = tmp_path / "bad.json"
        bad_file.write_text("not json {")
        config = LLMConfig.load(bad_file)
        assert config.model_id == "gpt-4o"  # Falls back to default
