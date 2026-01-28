"""Tests for agent logic."""

from unittest.mock import MagicMock, patch
from pathlib import Path

import pytest

from docqa.agent import Agent, create_model, create_agent
from docqa.config import Config, ModelConfig
from docqa.models.base import BaseModel, Message, ModelResponse, ToolCall
from docqa.tools.registry import Tool, ToolRegistry


class MockModel(BaseModel):
    """Mock model for testing."""

    def __init__(self, responses: list[ModelResponse]) -> None:
        """Initialize with a list of responses to return."""
        super().__init__("mock-model")
        self.responses = responses
        self.call_count = 0
        self.messages_received: list[list[Message]] = []

    def get_provider_name(self) -> str:
        return "mock"

    def chat(self, messages: list[Message], tools=None) -> ModelResponse:
        self.messages_received.append(messages)
        response = self.responses[self.call_count]
        self.call_count += 1
        return response


class TestAgent:
    """Tests for Agent class."""

    def test_simple_response(self) -> None:
        """Test agent with a simple response (no tool calls)."""
        mock_model = MockModel([
            ModelResponse(content="Hello! I can help you with that.")
        ])
        registry = ToolRegistry()

        agent = Agent(model=mock_model, tool_registry=registry, verbose=False)
        result = agent.run("Hello")

        assert result == "Hello! I can help you with that."
        assert mock_model.call_count == 1

    def test_tool_call_and_response(self) -> None:
        """Test agent that makes a tool call then responds."""
        mock_model = MockModel([
            ModelResponse(
                content=None,
                tool_calls=[
                    ToolCall(id="call_1", name="test_tool", arguments={"x": 5})
                ]
            ),
            ModelResponse(content="The result is 10.")
        ])

        def test_func(x: int) -> str:
            return str(x * 2)

        registry = ToolRegistry()
        registry.register(Tool(
            name="test_tool",
            description="Test tool",
            parameters={"type": "object"},
            function=test_func,
        ))

        agent = Agent(model=mock_model, tool_registry=registry, verbose=False)
        result = agent.run("What is 5 doubled?")

        assert result == "The result is 10."
        assert mock_model.call_count == 2

    def test_max_iterations_limit(self) -> None:
        """Test that agent stops after max iterations."""
        # Create responses that always request tool calls
        responses = [
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id=f"call_{i}", name="loop_tool", arguments={})]
            )
            for i in range(15)
        ]
        mock_model = MockModel(responses)

        registry = ToolRegistry()
        registry.register(Tool(
            name="loop_tool",
            description="Test tool",
            parameters={"type": "object"},
            function=lambda: "result",
        ))

        agent = Agent(model=mock_model, tool_registry=registry, max_iterations=3, verbose=False)
        result = agent.run("Test")

        assert mock_model.call_count == 3
        assert "wasn't able to complete" in result.lower()


class TestCreateModel:
    """Tests for model creation."""

    def test_create_anthropic_model(self) -> None:
        """Test creating an Anthropic model."""
        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            model = create_model("claude-sonnet-4-20250514", ModelConfig(provider="anthropic"))

            assert model.model_name == "claude-sonnet-4-20250514"
            assert model.get_provider_name() == "anthropic"

    def test_create_openai_model(self) -> None:
        """Test creating an OpenAI model."""
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
            model = create_model("gpt-4o", ModelConfig(provider="openai"))

            assert model.model_name == "gpt-4o"
            assert model.get_provider_name() == "openai"

    def test_create_ollama_model(self) -> None:
        """Test creating an Ollama model."""
        model = create_model(
            "llama3",
            ModelConfig(provider="ollama", base_url="http://localhost:11434")
        )

        assert model.model_name == "llama3"
        assert model.get_provider_name() == "ollama"

    def test_unsupported_provider(self) -> None:
        """Test error for unsupported provider."""
        with pytest.raises(ValueError, match="Unsupported provider"):
            create_model("model", ModelConfig(provider="unsupported"))


class TestCreateAgent:
    """Tests for agent creation."""

    def test_create_agent_with_anthropic(self, tmp_path: Path) -> None:
        """Test creating an agent with Anthropic model."""
        config = Config()

        with patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}):
            agent = create_agent(
                config=config,
                model_name="claude-sonnet-4-20250514",
                directory=str(tmp_path),
                verbose=False,
            )

            assert agent.model.model_name == "claude-sonnet-4-20250514"
            assert agent.tool_registry.get("list_directory") is not None

    def test_create_agent_with_ollama(self, tmp_path: Path) -> None:
        """Test creating an agent with Ollama model."""
        config = Config()

        agent = create_agent(
            config=config,
            model_name="ollama/llama3",
            directory=str(tmp_path),
            verbose=False,
        )

        assert "llama3" in agent.model.model_name
        assert agent.model.get_provider_name() == "ollama"
