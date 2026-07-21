"""
LLM configuration management.

Supports loading config from environment variables, config files,
or direct instantiation.
"""

from __future__ import annotations

import os
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# Default config file location
DEFAULT_CONFIG_DIR = Path.home() / ".cs2_coach"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "llm_config.json"


@dataclass
class LLMConfig:
    """Configuration for LLM API access.

    Users provide their own API key, base URL, and model ID.
    The system does not store or proxy API keys.
    """
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model_id: str = "gpt-4o"
    max_tokens: int = 4096
    temperature: float = 0.3

    def validate(self) -> list[str]:
        """Validate configuration, returning list of errors."""
        errors = []
        if not self.api_key:
            errors.append("API key is required")
        if not self.base_url:
            errors.append("Base URL is required")
        if not self.model_id:
            errors.append("Model ID is required")
        return errors

    def is_valid(self) -> bool:
        """Check if configuration is valid."""
        return len(self.validate()) == 0

    def save(self, path: Optional[Path] = None) -> None:
        """Save configuration to file."""
        config_path = path or DEFAULT_CONFIG_FILE
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps({
            "api_key": self.api_key,
            "base_url": self.base_url,
            "model_id": self.model_id,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }, indent=2))

    @classmethod
    def load(cls, path: Optional[Path] = None) -> LLMConfig:
        """Load configuration from file or environment variables.

        Priority: environment variables > config file > defaults.
        """
        config_path = path or DEFAULT_CONFIG_FILE

        # Start with defaults
        config = cls()

        # Load from file if exists
        if config_path.exists():
            try:
                data = json.loads(config_path.read_text())
                config.api_key = data.get("api_key", "")
                config.base_url = data.get("base_url", config.base_url)
                config.model_id = data.get("model_id", config.model_id)
                config.max_tokens = data.get("max_tokens", config.max_tokens)
                config.temperature = data.get("temperature", config.temperature)
            except (json.JSONDecodeError, KeyError):
                pass

        # Override with environment variables
        if os.environ.get("CS2_LLM_API_KEY"):
            config.api_key = os.environ["CS2_LLM_API_KEY"]
        if os.environ.get("CS2_LLM_BASE_URL"):
            config.base_url = os.environ["CS2_LLM_BASE_URL"]
        if os.environ.get("CS2_LLM_MODEL_ID"):
            config.model_id = os.environ["CS2_LLM_MODEL_ID"]

        return config

    @classmethod
    def from_env(cls) -> LLMConfig:
        """Create config from environment variables only."""
        return cls(
            api_key=os.environ.get("CS2_LLM_API_KEY", ""),
            base_url=os.environ.get("CS2_LLM_BASE_URL", "https://api.openai.com/v1"),
            model_id=os.environ.get("CS2_LLM_MODEL_ID", "gpt-4o"),
        )
