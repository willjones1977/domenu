"""Agent loop logic for DocQA."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Generator

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from docqa.config import Config, get_model_config, ModelConfig
from docqa.models.base import BaseModel, Message, ModelResponse
from docqa.models.anthropic import AnthropicModel
from docqa.models.openai import OpenAIModel
from docqa.models.ollama import OllamaModel
from docqa.tools.registry import ToolRegistry, create_default_registry


SYSTEM_PROMPT = """You are DocQA, an intelligent document assistant that helps users understand and analyze files in a directory.

Your capabilities:
1. List and explore directory contents
2. Read and analyze various file formats (text, PDF, Word, Excel, CSV)
3. Search for files by name or content
4. Create Markdown reports summarizing your findings
5. Create Excel spreadsheets with structured data

When answering questions:
- First explore the directory to understand what files are available
- Read relevant files to gather information
- Provide clear, accurate answers based on the file contents
- If asked to create a report or spreadsheet, use the appropriate tool
- Always cite which files your information comes from

Be thorough but efficient - read files that are likely relevant to the user's question.
If you cannot find the information requested, say so clearly."""


@dataclass
class AgentState:
    """State of the agent during execution."""

    messages: list[Message] = field(default_factory=list)
    iteration: int = 0
    finished: bool = False
    final_response: str | None = None


class Agent:
    """DocQA agent that processes queries using an LLM and tools."""

    def __init__(
        self,
        model: BaseModel,
        tool_registry: ToolRegistry,
        max_iterations: int = 10,
        console: Console | None = None,
        verbose: bool = False,
    ) -> None:
        """Initialize the agent.

        Args:
            model: The AI model to use.
            tool_registry: Registry of available tools.
            max_iterations: Maximum number of agent loop iterations.
            console: Rich console for output.
            verbose: Whether to show detailed logging.
        """
        self.model = model
        self.tool_registry = tool_registry
        self.max_iterations = max_iterations
        self.console = console or Console()
        self.verbose = verbose

    def run(self, query: str) -> str:
        """Run the agent with a query.

        Args:
            query: The user's question or request.

        Returns:
            The agent's final response.
        """
        state = AgentState()

        # Add system message
        state.messages.append(Message(role="system", content=SYSTEM_PROMPT))

        # Add user query
        state.messages.append(Message(role="user", content=query))

        # Get tool definitions
        tools = self.tool_registry.get_tool_definitions()

        # Agent loop
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task("Thinking...", total=None)

            while not state.finished and state.iteration < self.max_iterations:
                state.iteration += 1

                if self.verbose:
                    self.console.print(f"[dim]Iteration {state.iteration}[/dim]")

                # Get model response
                progress.update(task, description=f"Thinking... (step {state.iteration})")

                try:
                    response = self.model.chat(state.messages, tools=tools)
                except Exception as e:
                    self.console.print(f"[red]Error calling model: {e}[/red]")
                    return f"Error: Failed to get response from model: {e}"

                # Process response
                if response.has_tool_calls:
                    # Add assistant message with tool calls
                    state.messages.append(
                        Message(
                            role="assistant",
                            content=response.content,
                            tool_calls=response.tool_calls,
                        )
                    )

                    # Execute each tool call
                    for tool_call in response.tool_calls:
                        progress.update(
                            task,
                            description=f"Running {tool_call.name}...",
                        )

                        if self.verbose:
                            self.console.print(
                                f"[dim]Tool: {tool_call.name}({tool_call.arguments})[/dim]"
                            )

                        # Execute tool
                        result = self.tool_registry.execute(
                            tool_call.name,
                            tool_call.arguments,
                        )

                        if self.verbose:
                            result_preview = result[:200] + "..." if len(result) > 200 else result
                            self.console.print(f"[dim]Result: {result_preview}[/dim]")

                        # Add tool result to messages
                        state.messages.append(
                            Message(
                                role="tool",
                                content=result,
                                tool_call_id=tool_call.id,
                                name=tool_call.name,
                            )
                        )
                else:
                    # Final response
                    state.finished = True
                    state.final_response = response.content or ""

                    # Add final assistant message
                    state.messages.append(
                        Message(role="assistant", content=response.content)
                    )

            # Check if we hit max iterations
            if not state.finished:
                state.final_response = (
                    "I wasn't able to complete the task within the allowed number of steps. "
                    "Here's what I found so far:\n\n"
                    + (state.messages[-1].content or "No response generated.")
                )

        return state.final_response or "No response generated."

    def run_interactive(self) -> Generator[str, str | None, None]:
        """Run the agent in interactive mode.

        Yields responses and accepts follow-up queries.

        Yields:
            Agent responses.

        Sends:
            User queries (or None to exit).
        """
        state = AgentState()
        state.messages.append(Message(role="system", content=SYSTEM_PROMPT))

        self.console.print(
            Panel(
                "Welcome to DocQA interactive mode!\n"
                "Ask questions about files in the current directory.\n"
                "Type 'exit' or 'quit' to leave.",
                title="DocQA",
                border_style="blue",
            )
        )

        while True:
            # Get user input
            query = yield state.final_response

            if query is None or query.lower() in ("exit", "quit", "q"):
                self.console.print("[dim]Goodbye![/dim]")
                break

            if not query.strip():
                continue

            # Add user message
            state.messages.append(Message(role="user", content=query))
            state.finished = False
            state.iteration = 0

            # Run agent loop for this query
            tools = self.tool_registry.get_tool_definitions()

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=self.console,
                transient=True,
            ) as progress:
                task = progress.add_task("Thinking...", total=None)

                while not state.finished and state.iteration < self.max_iterations:
                    state.iteration += 1

                    progress.update(task, description=f"Thinking... (step {state.iteration})")

                    try:
                        response = self.model.chat(state.messages, tools=tools)
                    except Exception as e:
                        state.final_response = f"Error: {e}"
                        break

                    if response.has_tool_calls:
                        state.messages.append(
                            Message(
                                role="assistant",
                                content=response.content,
                                tool_calls=response.tool_calls,
                            )
                        )

                        for tool_call in response.tool_calls:
                            progress.update(task, description=f"Running {tool_call.name}...")

                            result = self.tool_registry.execute(
                                tool_call.name,
                                tool_call.arguments,
                            )

                            state.messages.append(
                                Message(
                                    role="tool",
                                    content=result,
                                    tool_call_id=tool_call.id,
                                    name=tool_call.name,
                                )
                            )
                    else:
                        state.finished = True
                        state.final_response = response.content or ""
                        state.messages.append(
                            Message(role="assistant", content=response.content)
                        )


def create_model(model_name: str, model_config: ModelConfig) -> BaseModel:
    """Create a model instance based on configuration.

    Args:
        model_name: Name of the model.
        model_config: Model configuration.

    Returns:
        BaseModel instance.

    Raises:
        ValueError: If the provider is not supported.
    """
    provider = model_config.provider.lower()

    if provider == "anthropic":
        return AnthropicModel(model_name)
    elif provider == "openai":
        return OpenAIModel(model_name)
    elif provider == "ollama":
        return OllamaModel(
            model_name,
            base_url=model_config.base_url or "http://localhost:11434",
        )
    else:
        raise ValueError(f"Unsupported provider: {provider}")


def create_agent(
    config: Config,
    model_name: str | None = None,
    directory: str = ".",
    verbose: bool = False,
    console: Console | None = None,
) -> Agent:
    """Create an agent with the specified configuration.

    Args:
        config: Application configuration.
        model_name: Model to use (overrides config default).
        directory: Base directory for file operations.
        verbose: Whether to show verbose output.
        console: Rich console for output.

    Returns:
        Configured Agent instance.
    """
    # Get model configuration
    resolved_name, model_config = get_model_config(config, model_name)

    # Create model
    model = create_model(resolved_name, model_config)

    # Create tool registry
    tool_registry = create_default_registry(directory)

    # Create and return agent
    return Agent(
        model=model,
        tool_registry=tool_registry,
        max_iterations=config.max_iterations,
        console=console,
        verbose=verbose,
    )
