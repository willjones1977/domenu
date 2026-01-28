"""Tests for tools."""

import json
from pathlib import Path

import pytest

from docqa.tools.registry import Tool, ToolRegistry, create_default_registry
from docqa.tools.filesystem import (
    list_directory,
    read_file,
    search_files,
    create_list_directory_tool,
    create_read_file_tool,
    create_search_files_tool,
)
from docqa.tools.outputs import (
    write_markdown,
    write_spreadsheet,
    create_write_markdown_tool,
    create_write_spreadsheet_tool,
)


class TestToolRegistry:
    """Tests for tool registry."""

    def test_register_and_get_tool(self) -> None:
        """Test registering and retrieving a tool."""
        registry = ToolRegistry()

        def sample_func(x: int) -> str:
            return str(x * 2)

        tool = Tool(
            name="double",
            description="Doubles a number",
            parameters={"type": "object", "properties": {"x": {"type": "integer"}}},
            function=sample_func,
        )

        registry.register(tool)
        retrieved = registry.get("double")

        assert retrieved is not None
        assert retrieved.name == "double"

    def test_execute_tool(self) -> None:
        """Test executing a registered tool."""
        registry = ToolRegistry()

        def add_func(a: int, b: int) -> str:
            return str(a + b)

        tool = Tool(
            name="add",
            description="Adds two numbers",
            parameters={
                "type": "object",
                "properties": {
                    "a": {"type": "integer"},
                    "b": {"type": "integer"},
                },
            },
            function=add_func,
        )

        registry.register(tool)
        result = registry.execute("add", {"a": 3, "b": 5})

        assert result == "8"

    def test_execute_unknown_tool(self) -> None:
        """Test executing an unknown tool."""
        registry = ToolRegistry()
        result = registry.execute("unknown", {})

        assert "Error" in result
        assert "unknown" in result.lower()

    def test_get_tool_definitions(self) -> None:
        """Test getting tool definitions."""
        registry = ToolRegistry()

        tool = Tool(
            name="test",
            description="Test tool",
            parameters={"type": "object"},
            function=lambda: "test",
        )

        registry.register(tool)
        definitions = registry.get_tool_definitions()

        assert len(definitions) == 1
        assert definitions[0]["type"] == "function"
        assert definitions[0]["function"]["name"] == "test"


class TestListDirectory:
    """Tests for list_directory tool."""

    def test_list_current_directory(self, tmp_path: Path) -> None:
        """Test listing files in a directory."""
        # Create test files
        (tmp_path / "file1.txt").write_text("content")
        (tmp_path / "file2.md").write_text("content")
        (tmp_path / "subdir").mkdir()

        result = list_directory(path=".", base_directory=str(tmp_path))
        data = json.loads(result)

        assert data["total_entries"] == 3
        names = [e["name"] for e in data["entries"]]
        assert "file1.txt" in names
        assert "file2.md" in names
        assert "subdir" in names

    def test_list_recursive(self, tmp_path: Path) -> None:
        """Test recursive directory listing."""
        (tmp_path / "file1.txt").write_text("content")
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (subdir / "file2.txt").write_text("content")

        result = list_directory(path=".", recursive=True, base_directory=str(tmp_path))
        data = json.loads(result)

        paths = [e["path"] for e in data["entries"]]
        assert any("file1.txt" in p for p in paths)
        assert any("file2.txt" in p for p in paths)

    def test_excluded_patterns(self, tmp_path: Path) -> None:
        """Test that excluded patterns are filtered."""
        (tmp_path / "file.txt").write_text("content")
        (tmp_path / "file.pyc").write_text("content")
        (tmp_path / "__pycache__").mkdir()

        result = list_directory(
            path=".",
            base_directory=str(tmp_path),
            excluded_patterns=["*.pyc", "__pycache__"],
        )
        data = json.loads(result)

        names = [e["name"] for e in data["entries"]]
        assert "file.txt" in names
        assert "file.pyc" not in names
        assert "__pycache__" not in names

    def test_security_check(self, tmp_path: Path) -> None:
        """Test that paths outside base directory are rejected."""
        result = list_directory(path="../..", base_directory=str(tmp_path))
        data = json.loads(result)

        assert "error" in data
        assert "outside" in data["error"].lower()


class TestReadFile:
    """Tests for read_file tool."""

    def test_read_text_file(self, tmp_path: Path) -> None:
        """Test reading a text file."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("Hello, World!")

        result = read_file("test.txt", base_directory=str(tmp_path))

        assert "Hello, World!" in result
        assert "test.txt" in result

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Test reading a non-existent file."""
        result = read_file("nonexistent.txt", base_directory=str(tmp_path))

        assert "Error" in result
        assert "not found" in result.lower()

    def test_file_too_large(self, tmp_path: Path) -> None:
        """Test reading a file that exceeds size limit."""
        file_path = tmp_path / "large.txt"
        file_path.write_text("x" * 2000000)  # ~2MB

        result = read_file("large.txt", base_directory=str(tmp_path), max_size_kb=100)

        assert "Error" in result
        assert "too large" in result.lower()

    def test_security_check(self, tmp_path: Path) -> None:
        """Test that paths outside base directory are rejected."""
        result = read_file("../../etc/passwd", base_directory=str(tmp_path))

        assert "Error" in result
        assert "outside" in result.lower() or "denied" in result.lower()


class TestSearchFiles:
    """Tests for search_files tool."""

    def test_search_by_filename(self, tmp_path: Path) -> None:
        """Test searching for files by name."""
        (tmp_path / "report.txt").write_text("content")
        (tmp_path / "data.csv").write_text("content")

        result = search_files("report", base_directory=str(tmp_path), search_content=False)
        data = json.loads(result)

        assert data["total_results"] == 1
        assert data["results"][0]["name"] == "report.txt"
        assert data["results"][0]["match_type"] == "filename"

    def test_search_by_content(self, tmp_path: Path) -> None:
        """Test searching for files by content."""
        (tmp_path / "file1.txt").write_text("The quick brown fox")
        (tmp_path / "file2.txt").write_text("jumped over the lazy dog")

        result = search_files("quick brown", base_directory=str(tmp_path))
        data = json.loads(result)

        assert data["total_results"] == 1
        assert "file1.txt" in data["results"][0]["path"]
        assert data["results"][0]["match_type"] == "content"


class TestWriteMarkdown:
    """Tests for write_markdown tool."""

    def test_write_markdown_file(self, tmp_path: Path) -> None:
        """Test writing a Markdown file."""
        content = "# Report\n\nThis is a test report."

        result = write_markdown(content, "report.md", base_directory=str(tmp_path))

        assert "Successfully" in result
        output_file = tmp_path / "report.md"
        assert output_file.exists()
        assert output_file.read_text() == content

    def test_auto_add_extension(self, tmp_path: Path) -> None:
        """Test that .md extension is added automatically."""
        write_markdown("content", "report", base_directory=str(tmp_path))

        assert (tmp_path / "report.md").exists()


class TestWriteSpreadsheet:
    """Tests for write_spreadsheet tool."""

    def test_write_list_of_lists(self, tmp_path: Path) -> None:
        """Test writing spreadsheet from list of lists."""
        data = [
            ["Name", "Age"],
            ["Alice", 30],
            ["Bob", 25],
        ]

        result = write_spreadsheet(data, "data.xlsx", base_directory=str(tmp_path))

        assert "Successfully" in result
        assert (tmp_path / "data.xlsx").exists()

    def test_write_list_of_dicts(self, tmp_path: Path) -> None:
        """Test writing spreadsheet from list of dicts."""
        data = [
            {"Name": "Alice", "Age": 30},
            {"Name": "Bob", "Age": 25},
        ]

        result = write_spreadsheet(data, "data.xlsx", base_directory=str(tmp_path))

        assert "Successfully" in result
        assert (tmp_path / "data.xlsx").exists()


class TestDefaultRegistry:
    """Tests for default registry creation."""

    def test_create_default_registry(self, tmp_path: Path) -> None:
        """Test creating a registry with default tools."""
        registry = create_default_registry(str(tmp_path))

        assert registry.get("list_directory") is not None
        assert registry.get("read_file") is not None
        assert registry.get("search_files") is not None
        assert registry.get("write_markdown") is not None
        assert registry.get("write_spreadsheet") is not None

    def test_tool_definitions_format(self, tmp_path: Path) -> None:
        """Test that tool definitions are in correct format."""
        registry = create_default_registry(str(tmp_path))
        definitions = registry.get_tool_definitions()

        for definition in definitions:
            assert definition["type"] == "function"
            assert "function" in definition
            assert "name" in definition["function"]
            assert "description" in definition["function"]
            assert "parameters" in definition["function"]
