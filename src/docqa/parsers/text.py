"""Text file parser for DocQA."""

import csv
import json
from io import StringIO
from pathlib import Path

import yaml


def parse_text_file(filepath: Path, encoding: str = "utf-8") -> str:
    """Parse a plain text file.

    Supports: .txt, .md, .json, .yaml, .yml, .csv, .log, .xml, .html, .htm

    Args:
        filepath: Path to the text file.
        encoding: File encoding (default: utf-8).

    Returns:
        The file contents as a string.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        UnicodeDecodeError: If the file can't be decoded.
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        content = filepath.read_text(encoding=encoding)
    except UnicodeDecodeError:
        # Try with latin-1 as fallback
        content = filepath.read_text(encoding="latin-1")

    # Add formatting based on file type
    suffix = filepath.suffix.lower()

    if suffix == ".json":
        content = _format_json(content)
    elif suffix in (".yaml", ".yml"):
        content = _format_yaml(content)
    elif suffix == ".csv":
        content = _format_csv(content)

    return content


def _format_json(content: str) -> str:
    """Format JSON content for better readability."""
    try:
        data = json.loads(content)
        return json.dumps(data, indent=2)
    except json.JSONDecodeError:
        return content


def _format_yaml(content: str) -> str:
    """Validate and return YAML content."""
    try:
        yaml.safe_load(content)
        return content
    except yaml.YAMLError:
        return content


def _format_csv(content: str) -> str:
    """Format CSV content as a readable table."""
    try:
        reader = csv.reader(StringIO(content))
        rows = list(reader)

        if not rows:
            return content

        # Calculate column widths
        col_widths = []
        for col_idx in range(len(rows[0])):
            max_width = max(len(str(row[col_idx])) if col_idx < len(row) else 0 for row in rows)
            col_widths.append(min(max_width, 50))  # Cap at 50 chars

        # Format as table
        lines = []
        for row_idx, row in enumerate(rows):
            formatted_row = []
            for col_idx, cell in enumerate(row):
                if col_idx < len(col_widths):
                    formatted_row.append(str(cell)[: col_widths[col_idx]].ljust(col_widths[col_idx]))
            lines.append(" | ".join(formatted_row))

            # Add separator after header
            if row_idx == 0:
                separator = "-+-".join("-" * w for w in col_widths)
                lines.append(separator)

        return "\n".join(lines)
    except csv.Error:
        return content


# Supported text file extensions
TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".json",
    ".yaml",
    ".yml",
    ".csv",
    ".log",
    ".xml",
    ".html",
    ".htm",
    ".rst",
    ".ini",
    ".cfg",
    ".conf",
    ".toml",
    ".env",
    ".sh",
    ".bash",
    ".zsh",
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".go",
    ".rs",
    ".rb",
    ".php",
    ".sql",
    ".r",
    ".R",
}


def is_text_file(filepath: Path) -> bool:
    """Check if a file is a supported text file.

    Args:
        filepath: Path to check.

    Returns:
        True if the file has a supported text extension.
    """
    return filepath.suffix.lower() in TEXT_EXTENSIONS
