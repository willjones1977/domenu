"""Base model interface for DocQA."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    """Represents a tool call requested by the model."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelResponse:
    """Response from a model."""

    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str | None = None
    usage: dict[str, int] = field(default_factory=dict)

    @property
    def has_tool_calls(self) -> bool:
        """Check if the response contains tool calls."""
        return len(self.tool_calls) > 0


@dataclass
class Message:
    """A message in the conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str | None = None
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None
    name: str | None = None  # For tool messages


class BaseModel(ABC):
    """Abstract base class for AI model providers."""

    def __init__(self, model_name: str, **kwargs: Any) -> None:
        """Initialize the model.

        Args:
            model_name: Name of the model to use.
            **kwargs: Additional provider-specific configuration.
        """
        self.model_name = model_name
        self.kwargs = kwargs

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        """Send a chat completion request.

        Args:
            messages: List of messages in the conversation.
            tools: Optional list of tool definitions.

        Returns:
            ModelResponse with the model's response.
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Get the name of the provider."""
        pass

    def format_tools(self, tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Format tools for the specific provider.

        Default implementation returns tools as-is.
        Override in subclasses if provider needs different format.

        Args:
            tools: List of tool definitions in standard format.

        Returns:
            Tools formatted for the provider.
        """
        return tools


def create_tool_definition(
    name: str,
    description: str,
    parameters: dict[str, Any],
) -> dict[str, Any]:
    """Create a tool definition in standard format.

    Args:
        name: Name of the tool.
        description: Description of what the tool does.
        parameters: JSON Schema for the tool's parameters.

    Returns:
        Tool definition dictionary.
    """
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": parameters,
        },
    }
