"""Anthropic Claude model provider using LiteLLM."""

import json
import os
from typing import Any

import litellm

from docqa.models.base import BaseModel, Message, ModelResponse, ToolCall


class AnthropicModel(BaseModel):
    """Anthropic Claude model provider."""

    def __init__(self, model_name: str, **kwargs: Any) -> None:
        """Initialize Anthropic model.

        Args:
            model_name: Name of the Claude model (e.g., claude-sonnet-4-20250514).
            **kwargs: Additional configuration.
        """
        super().__init__(model_name, **kwargs)

        # Verify API key is available
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise ValueError(
                "ANTHROPIC_API_KEY environment variable is required for Anthropic models"
            )

    def get_provider_name(self) -> str:
        """Get the provider name."""
        return "anthropic"

    def chat(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
    ) -> ModelResponse:
        """Send a chat completion request to Anthropic.

        Args:
            messages: List of messages in the conversation.
            tools: Optional list of tool definitions.

        Returns:
            ModelResponse with Claude's response.
        """
        # Convert messages to LiteLLM format
        litellm_messages = self._convert_messages(messages)

        # Prepare kwargs for completion
        kwargs: dict[str, Any] = {
            "model": self.model_name,
            "messages": litellm_messages,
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
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        return ModelResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason,
            usage=usage,
        )
