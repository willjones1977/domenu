"""Tool registry for DocQA agent."""

from dataclasses import dataclass, field
from typing import Any, Callable
import json


@dataclass
class Tool:
    """A tool that can be called by the agent."""

    name: str
    description: str
    parameters: dict[str, Any]
    function: Callable[..., str]

    def to_openai_format(self) -> dict[str, Any]:
        """Convert tool to OpenAI function calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def execute(self, **kwargs: Any) -> str:
        """Execute the tool with given arguments.

        Args:
            **kwargs: Arguments to pass to the tool function.

        Returns:
            String result from the tool.
        """
        try:
            result = self.function(**kwargs)
            return str(result)
        except Exception as e:
            return f"Error executing tool {self.name}: {e}"


@dataclass
class ToolRegistry:
    """Registry for managing tools available to the agent."""

    tools: dict[str, Tool] = field(default_factory=dict)

    def register(self, tool: Tool) -> None:
        """Register a tool.

        Args:
            tool: Tool to register.
        """
        self.tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        """Get a tool by name.

        Args:
            name: Name of the tool.

        Returns:
            Tool if found, None otherwise.
        """
        return self.tools.get(name)

    def execute(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute a tool by name.

        Args:
            name: Name of the tool to execute.
            arguments: Arguments to pass to the tool.

        Returns:
            String result from the tool.
        """
        tool = self.get(name)
        if tool is None:
            return f"Error: Unknown tool '{name}'"

        return tool.execute(**arguments)

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """Get all tool definitions in OpenAI format.

        Returns:
            List of tool definitions.
        """
        return [tool.to_openai_format() for tool in self.tools.values()]

    def list_tools(self) -> list[str]:
        """List all registered tool names.

        Returns:
            List of tool names.
        """
        return list(self.tools.keys())


def create_default_registry(base_directory: str = ".") -> ToolRegistry:
    """Create a tool registry with default tools.

    Args:
        base_directory: Base directory for file operations.

    Returns:
        ToolRegistry with default tools registered.
    """
    from docqa.tools.filesystem import (
        create_list_directory_tool,
        create_read_file_tool,
        create_search_files_tool,
    )
    from docqa.tools.outputs import (
        create_write_markdown_tool,
        create_write_spreadsheet_tool,
    )

    registry = ToolRegistry()

    # Register filesystem tools
    registry.register(create_list_directory_tool(base_directory))
    registry.register(create_read_file_tool(base_directory))
    registry.register(create_search_files_tool(base_directory))

    # Register output tools
    registry.register(create_write_markdown_tool(base_directory))
    registry.register(create_write_spreadsheet_tool(base_directory))

    return registry
