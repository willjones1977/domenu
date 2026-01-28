"""Tests for configuration handling."""

from pathlib import Path

import pytest
import yaml

from docqa.config import (
    Config,
    ModelConfig,
    load_config,
    save_config,
    get_model_config,
    ConfigError,
)


class TestConfig:
    """Tests for Config dataclass."""

    def test_default_config(self) -> None:
        """Test default configuration values."""
        config = Config()

        assert config.default_model == "claude-sonnet-4-20250514"
        assert config.max_file_size_kb == 1000
        assert config.max_iterations == 10
        assert len(config.models) > 0
        assert len(config.excluded_patterns) > 0

    def test_default_models(self) -> None:
        """Test that default models are configured."""
        config = Config()

        assert "claude-sonnet-4-20250514" in config.models
        assert "gpt-4o" in config.models
        assert "llama3" in config.models

        assert config.models["claude-sonnet-4-20250514"].provider == "anthropic"
        assert config.models["gpt-4o"].provider == "openai"
        assert config.models["llama3"].provider == "ollama"


class TestLoadConfig:
    """Tests for loading configuration."""

    def test_load_nonexistent_config(self, tmp_path: Path) -> None:
        """Test loading config when file doesn't exist returns defaults."""
        config_path = tmp_path / "config.yaml"

        config = load_config(config_path)

        assert config.default_model == "claude-sonnet-4-20250514"

    def test_load_valid_config(self, tmp_path: Path) -> None:
        """Test loading a valid config file."""
        config_path = tmp_path / "config.yaml"
        config_data = {
            "default_model": "gpt-4o",
            "models": {
                "gpt-4o": {"provider": "openai"},
            },
            "max_file_size_kb": 500,
        }
        config_path.write_text(yaml.dump(config_data))

        config = load_config(config_path)

        assert config.default_model == "gpt-4o"
        assert config.max_file_size_kb == 500

    def test_load_invalid_yaml(self, tmp_path: Path) -> None:
        """Test loading an invalid YAML file."""
        config_path = tmp_path / "config.yaml"
        config_path.write_text("invalid: yaml: content: [")

        with pytest.raises(ConfigError):
            load_config(config_path)


class TestSaveConfig:
    """Tests for saving configuration."""

    def test_save_config(self, tmp_path: Path) -> None:
        """Test saving a configuration."""
        config_path = tmp_path / "config.yaml"
        config = Config(default_model="gpt-4o")

        save_config(config, config_path)

        assert config_path.exists()
        loaded = yaml.safe_load(config_path.read_text())
        assert loaded["default_model"] == "gpt-4o"

    def test_save_creates_directory(self, tmp_path: Path) -> None:
        """Test that save_config creates parent directories."""
        config_path = tmp_path / "subdir" / "nested" / "config.yaml"
        config = Config()

        save_config(config, config_path)

        assert config_path.exists()


class TestGetModelConfig:
    """Tests for getting model configuration."""

    def test_get_configured_model(self) -> None:
        """Test getting a model from configuration."""
        config = Config()

        name, model_config = get_model_config(config, "claude-sonnet-4-20250514")

        assert name == "claude-sonnet-4-20250514"
        assert model_config.provider == "anthropic"

    def test_get_default_model(self) -> None:
        """Test getting the default model."""
        config = Config()

        name, model_config = get_model_config(config)

        assert name == config.default_model
        assert model_config.provider == "anthropic"

    def test_infer_anthropic_model(self) -> None:
        """Test inferring provider for Claude models."""
        config = Config()

        name, model_config = get_model_config(config, "claude-3-haiku")

        assert model_config.provider == "anthropic"

    def test_infer_openai_model(self) -> None:
        """Test inferring provider for OpenAI models."""
        config = Config()

        name, model_config = get_model_config(config, "gpt-4-turbo")

        assert model_config.provider == "openai"

    def test_infer_ollama_model(self) -> None:
        """Test inferring provider for Ollama models."""
        config = Config()

        name, model_config = get_model_config(config, "ollama/mistral")

        assert model_config.provider == "ollama"
        assert model_config.base_url == "http://localhost:11434"

    def test_unknown_model(self) -> None:
        """Test error for unknown model."""
        config = Config(models={})

        with pytest.raises(ConfigError, match="Unknown model"):
            get_model_config(config, "unknown-model")
