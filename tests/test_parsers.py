"""Tests for file parsers."""

import json
import tempfile
from pathlib import Path

import pytest

from docqa.parsers import (
    parse_text_file,
    parse_file,
    is_supported_file,
    SUPPORTED_EXTENSIONS,
)
from docqa.parsers.text import is_text_file, TEXT_EXTENSIONS


class TestTextParser:
    """Tests for text file parser."""

    def test_parse_plain_text(self, tmp_path: Path) -> None:
        """Test parsing a plain text file."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("Hello, World!")

        result = parse_text_file(file_path)
        assert result == "Hello, World!"

    def test_parse_markdown(self, tmp_path: Path) -> None:
        """Test parsing a Markdown file."""
        file_path = tmp_path / "test.md"
        content = "# Heading\n\nSome text."
        file_path.write_text(content)

        result = parse_text_file(file_path)
        assert result == content

    def test_parse_json(self, tmp_path: Path) -> None:
        """Test parsing a JSON file."""
        file_path = tmp_path / "test.json"
        data = {"key": "value", "number": 42}
        file_path.write_text(json.dumps(data))

        result = parse_text_file(file_path)
        parsed = json.loads(result)
        assert parsed == data

    def test_parse_csv(self, tmp_path: Path) -> None:
        """Test parsing a CSV file."""
        file_path = tmp_path / "test.csv"
        content = "name,age\nAlice,30\nBob,25"
        file_path.write_text(content)

        result = parse_text_file(file_path)
        assert "name" in result
        assert "age" in result
        assert "Alice" in result
        assert "Bob" in result

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Test parsing a non-existent file."""
        file_path = tmp_path / "nonexistent.txt"

        with pytest.raises(FileNotFoundError):
            parse_text_file(file_path)

    def test_is_text_file(self, tmp_path: Path) -> None:
        """Test text file detection."""
        assert is_text_file(Path("test.txt"))
        assert is_text_file(Path("test.md"))
        assert is_text_file(Path("test.json"))
        assert is_text_file(Path("test.py"))
        assert not is_text_file(Path("test.pdf"))
        assert not is_text_file(Path("test.docx"))


class TestParseFile:
    """Tests for the unified parse_file function."""

    def test_parse_text_file(self, tmp_path: Path) -> None:
        """Test parsing a text file through parse_file."""
        file_path = tmp_path / "test.txt"
        file_path.write_text("Test content")

        result = parse_file(file_path)
        assert result == "Test content"

    def test_unsupported_file(self, tmp_path: Path) -> None:
        """Test parsing an unsupported file type."""
        file_path = tmp_path / "test.xyz"
        file_path.write_text("content")

        with pytest.raises(ValueError, match="Unsupported file type"):
            parse_file(file_path)

    def test_file_not_found(self, tmp_path: Path) -> None:
        """Test parsing a non-existent file."""
        with pytest.raises(FileNotFoundError):
            parse_file(Path("/nonexistent/file.txt"))


class TestSupportedExtensions:
    """Tests for supported file extension detection."""

    def test_text_extensions_included(self) -> None:
        """Test that text extensions are included."""
        assert ".txt" in SUPPORTED_EXTENSIONS
        assert ".md" in SUPPORTED_EXTENSIONS
        assert ".json" in SUPPORTED_EXTENSIONS
        assert ".csv" in SUPPORTED_EXTENSIONS

    def test_document_extensions_included(self) -> None:
        """Test that document extensions are included."""
        assert ".pdf" in SUPPORTED_EXTENSIONS
        assert ".docx" in SUPPORTED_EXTENSIONS
        assert ".xlsx" in SUPPORTED_EXTENSIONS

    def test_is_supported_file(self) -> None:
        """Test is_supported_file function."""
        assert is_supported_file(Path("test.txt"))
        assert is_supported_file(Path("test.pdf"))
        assert is_supported_file(Path("test.docx"))
        assert is_supported_file(Path("test.xlsx"))
        assert not is_supported_file(Path("test.exe"))
        assert not is_supported_file(Path("test.bin"))
