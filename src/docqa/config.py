"""Configuration handling for DocQA."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ModelConfig:
    """Configuration for a specific model."""

    provider: str
    base_url: str | None = None
    api_key_env: str | None = None


@dataclass
class Config:
    """DocQA configuration."""

    default_model: str = "claude-sonnet-4-20250514"
    models: dict[str, ModelConfig] = field(default_factory=dict)
    output_dir: str = "./docqa-outputs"
    max_file_size_kb: int = 1000
    excluded_patterns: list[str] = field(default_factory=list)
    max_iterations: int = 10

    def __post_init__(self) -> None:
        """Set default values after initialization."""
        if not self.models:
            self.models = {
                "claude-sonnet-4-20250514": ModelConfig(provider="anthropic"),
                "claude-opus-4-20250514": ModelConfig(provider="anthropic"),
                "gpt-4o": ModelConfig(provider="openai"),
                "gpt-4o-mini": ModelConfig(provider="openai"),
                "llama3": ModelConfig(provider="ollama", base_url="http://localhost:11434"),
                "llama3.2": ModelConfig(provider="ollama", base_url="http://localhost:11434"),
                "mistral": ModelConfig(provider="ollama", base_url="http://localhost:11434"),
            }
        if not self.excluded_patterns:
            self.excluded_patterns = [
                "*.pyc",
                "__pycache__",
                ".git",
                "node_modules",
                ".DS_Store",
                "*.egg-info",
                ".venv",
                "venv",
            ]


def get_default_config_path() -> Path:
    """Get the default configuration file path."""
    return Path.home() / ".config" / "docqa" / "config.yaml"


def load_config(config_path: Path | None = None) -> Config:
    """Load configuration from a YAML file.

    Args:
        config_path: Path to the configuration file. If None, uses default path.

    Returns:
        Config object with loaded or default settings.
    """
    if config_path is None:
        config_path = get_default_config_path()

    if not config_path.exists():
        return Config()

    try:
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}
    except (yaml.YAMLError, OSError) as e:
        raise ConfigError(f"Failed to load config from {config_path}: {e}") from e

    return _parse_config(data)


def _parse_config(data: dict[str, Any]) -> Config:
    """Parse configuration data into a Config object."""
    models = {}
    if "models" in data:
        for name, model_data in data["models"].items():
            if isinstance(model_data, dict):
                models[name] = ModelConfig(
                    provider=model_data.get("provider", "anthropic"),
                    base_url=model_data.get("base_url"),
                    api_key_env=model_data.get("api_key_env"),
                )

    return Config(
        default_model=data.get("default_model", "claude-sonnet-4-20250514"),
        models=models if models else None,  # type: ignore
        output_dir=data.get("output_dir", "./docqa-outputs"),
        max_file_size_kb=data.get("max_file_size_kb", 1000),
        excluded_patterns=data.get("excluded_patterns", []),
        max_iterations=data.get("max_iterations", 10),
    )


def save_config(config: Config, config_path: Path | None = None) -> None:
    """Save configuration to a YAML file.

    Args:
        config: Configuration to save.
        config_path: Path to save to. If None, uses default path.
    """
    if config_path is None:
        config_path = get_default_config_path()

    config_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "default_model": config.default_model,
        "models": {
            name: {
                "provider": model.provider,
                **({"base_url": model.base_url} if model.base_url else {}),
                **({"api_key_env": model.api_key_env} if model.api_key_env else {}),
            }
            for name, model in config.models.items()
        },
        "output_dir": config.output_dir,
        "max_file_size_kb": config.max_file_size_kb,
        "excluded_patterns": config.excluded_patterns,
        "max_iterations": config.max_iterations,
    }

    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


class ConfigError(Exception):
    """Configuration error."""

    pass


def get_model_config(config: Config, model_name: str | None = None) -> tuple[str, ModelConfig]:
    """Get model configuration by name.

    Args:
        config: The application configuration.
        model_name: Model name to look up. If None, uses default model.

    Returns:
        Tuple of (model_name, ModelConfig).

    Raises:
        ConfigError: If the model is not found in configuration.
    """
    if model_name is None:
        model_name = config.default_model

    # Check if model is in config
    if model_name in config.models:
        return model_name, config.models[model_name]

    # Try to infer provider from model name
    if model_name.startswith("claude"):
        return model_name, ModelConfig(provider="anthropic")
    elif model_name.startswith("gpt") or model_name.startswith("o1"):
        return model_name, ModelConfig(provider="openai")
    elif "/" in model_name:
        # Format: provider/model (e.g., ollama/llama3)
        provider, _ = model_name.split("/", 1)
        if provider == "ollama":
            return model_name, ModelConfig(provider="ollama", base_url="http://localhost:11434")
        return model_name, ModelConfig(provider=provider)

    raise ConfigError(
        f"Unknown model '{model_name}'. Add it to your config file or use a recognized model name."
    )
