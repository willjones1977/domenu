"""Ollama model provider using LiteLLM."""

import json
from typing import Any

import litellm

from docqa.models.base import BaseModel, Message, ModelResponse, ToolCall


class OllamaModel(BaseModel):
    """Ollama local model provider."""

    def __init__(
        self,
        model_name: str,
        base_url: str = "http://localhost:11434",
        **kwargs: Any,
    ) -> None:
        """Initialize Ollama model.

        Args:
            model_name: Name of the Ollama model (e.g., llama3, mistral).
            base_url: URL of the Ollama server.
            **kwargs: Additional configuration.
        """
        super().__init__(model_name, **kwargs)
        self.base_url = base_url

        # Strip provider prefix if present (e.g., "ollama/llama3" -> "llama3")
        if "/" in model_name:
            _, self.local_model_name = model_name.split("/", 1)
        else:
            self.local_model_name = model_name

    def get_provider_name(self) -> str:
        """Get the provider name."""
        return "ollama"

    def chat(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        """Send a chat completion request to Ollama.

        Args:
            messages: List of messages in the conversation.
            tools: Optional list of tool definitions.

        Returns:
            ModelResponse with Ollama's response.
        """
        # Convert messages to LiteLLM format
        litellm_messages = self._convert_messages(messages)

        # Prepare kwargs for completion
        kwargs: dict[str, Any] = {
            "model": f"ollama/{self.local_model_name}",
            "messages": litellm_messages,
            "api_base": self.base_url,
        }

        if tools:
            kwargs["tools"] = self.format_tools(tools)

        # Call LiteLLM
        response = litellm.completion(**kwargs)

        return self._parse_response(response)

    def _convert_messages(self, messages: list[Message]) -> list[dict[str, Any]]:
        """Convert messages to LiteLLM format."""
        result = []

        for msg in messages:
            if msg.role == "system":
                result.append({"role": "system", "content": msg.content or ""})
            elif msg.role == "user":
                result.append({"role": "user", "content": msg.content or ""})
            elif msg.role == "assistant":
                assistant_msg: dict[str, Any] = {"role": "assistant"}
                if msg.content:
                    assistant_msg["content"] = msg.content
                if msg.tool_calls:
                    assistant_msg["tool_calls"] = [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.name,
                                "arguments": json.dumps(tc.arguments),
                            },
                        }
                        for tc in msg.tool_calls
                    ]
                result.append(assistant_msg)
            elif msg.role == "tool":
                result.append(
                    {
                        "role": "tool",
                        "tool_call_id": msg.tool_call_id,
                        "content": msg.content or "",
                    }
                )

        return result

    def _parse_response(self, response: Any) -> ModelResponse:
        """Parse LiteLLM response into ModelResponse."""
        choice = response.choices[0]
        message = choice.message

        # Extract content
        content = message.content if hasattr(message, "content") else None

        # Extract tool calls
        tool_calls = []
        if hasattr(message, "tool_calls") and message.tool_calls:
            for tc in message.tool_calls:
                try:
                    arguments = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    arguments = {}

                tool_calls.append(
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=arguments,
                    )
                )

        # Extract usage
        usage = {}
        if hasattr(response, "usage"):
            usage = {
                "prompt_tokens": getattr(response.usage, "prompt_tokens", 0),
                "completion_tokens": getattr(response.usage, "completion_tokens", 0),
                "total_tokens": getattr(response.usage, "total_tokens", 0),
            }

        return ModelResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason,
            usage=usage,
        )
