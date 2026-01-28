"""Filesystem tools for DocQA agent."""

import fnmatch
import json
import os
from pathlib import Path
from typing import Any

from docqa.parsers import parse_file, is_supported_file, SUPPORTED_EXTENSIONS
from docqa.tools.registry import Tool


def list_directory(
    path: str = ".",
    recursive: bool = False,
    base_directory: str = ".",
    excluded_patterns: list[str] | None = None,
) -> str:
    """List files and subdirectories in a directory.

    Args:
        path: Relative path within the base directory.
        recursive: Whether to list recursively.
        base_directory: Base directory for file operations.
        excluded_patterns: Patterns to exclude.

    Returns:
        JSON string with directory listing.
    """
    if excluded_patterns is None:
        excluded_patterns = [
            "*.pyc",
            "__pycache__",
            ".git",
            "node_modules",
            ".DS_Store",
        ]

    base_path = Path(base_directory).resolve()
    target_path = (base_path / path).resolve()

    # Security check: ensure target is within base directory
    try:
        target_path.relative_to(base_path)
    except ValueError:
        return json.dumps({"error": "Access denied: path is outside base directory"})

    if not target_path.exists():
        return json.dumps({"error": f"Path does not exist: {path}"})

    if not target_path.is_dir():
        return json.dumps({"error": f"Path is not a directory: {path}"})

    def should_exclude(name: str) -> bool:
        for pattern in excluded_patterns:
            if fnmatch.fnmatch(name, pattern):
                return True
        return False

    def get_entry_info(entry_path: Path) -> dict[str, Any]:
        rel_path = entry_path.relative_to(base_path)
        info = {
            "name": entry_path.name,
            "path": str(rel_path),
            "type": "directory" if entry_path.is_dir() else "file",
        }
        if entry_path.is_file():
            info["size_bytes"] = entry_path.stat().st_size
            info["supported"] = is_supported_file(entry_path)
        return info

    entries = []

    if recursive:
        for root, dirs, files in os.walk(target_path):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if not should_exclude(d)]

            root_path = Path(root)
            for name in files:
                if not should_exclude(name):
                    entries.append(get_entry_info(root_path / name))
            for name in dirs:
                entries.append(get_entry_info(root_path / name))
    else:
        for entry in sorted(target_path.iterdir()):
            if not should_exclude(entry.name):
                entries.append(get_entry_info(entry))

    return json.dumps(
        {
            "path": path,
            "total_entries": len(entries),
            "entries": entries,
        },
        indent=2,
    )


def read_file(
    filepath: str,
    base_directory: str = ".",
    max_size_kb: int = 1000,
) -> str:
    """Read and parse the contents of a file.

    Args:
        filepath: Relative path to the file.
        base_directory: Base directory for file operations.
        max_size_kb: Maximum file size in KB.

    Returns:
        File contents as a string.
    """
    base_path = Path(base_directory).resolve()
    file_path = (base_path / filepath).resolve()

    # Security check
    try:
        file_path.relative_to(base_path)
    except ValueError:
        return f"Error: Access denied - path is outside base directory"

    if not file_path.exists():
        return f"Error: File not found: {filepath}"

    if not file_path.is_file():
        return f"Error: Not a file: {filepath}"

    # Check file size
    size_kb = file_path.stat().st_size / 1024
    if size_kb > max_size_kb:
        return f"Error: File too large ({size_kb:.1f} KB > {max_size_kb} KB limit)"

    try:
        content = parse_file(file_path)
        return f"=== {filepath} ===\n\n{content}"
    except ValueError as e:
        return f"Error: {e}"
    except Exception as e:
        return f"Error reading file {filepath}: {e}"


def search_files(
    query: str,
    path: str = ".",
    base_directory: str = ".",
    search_content: bool = True,
    excluded_patterns: list[str] | None = None,
) -> str:
    """Search for files by name or content.

    Args:
        query: Search query (filename pattern or content substring).
        path: Relative path to search within.
        base_directory: Base directory for file operations.
        search_content: Whether to search file contents (True) or just names (False).
        excluded_patterns: Patterns to exclude.

    Returns:
        JSON string with search results.
    """
    if excluded_patterns is None:
        excluded_patterns = [
            "*.pyc",
            "__pycache__",
            ".git",
            "node_modules",
            ".DS_Store",
        ]

    base_path = Path(base_directory).resolve()
    search_path = (base_path / path).resolve()

    # Security check
    try:
        search_path.relative_to(base_path)
    except ValueError:
        return json.dumps({"error": "Access denied: path is outside base directory"})

    if not search_path.exists():
        return json.dumps({"error": f"Path does not exist: {path}"})

    def should_exclude(name: str) -> bool:
        for pattern in excluded_patterns:
            if fnmatch.fnmatch(name, pattern):
                return True
        return False

    results = []
    query_lower = query.lower()
    max_results = 50
    max_content_size = 500 * 1024  # 500KB for content search

    for root, dirs, files in os.walk(search_path):
        dirs[:] = [d for d in dirs if not should_exclude(d)]

        for filename in files:
            if should_exclude(filename):
                continue

            file_path = Path(root) / filename
            rel_path = file_path.relative_to(base_path)

            # Check filename match
            if query_lower in filename.lower():
                results.append({
                    "path": str(rel_path),
                    "match_type": "filename",
                    "name": filename,
                })
                if len(results) >= max_results:
                    break
                continue

            # Check content match for supported files
            if search_content and is_supported_file(file_path):
                try:
                    if file_path.stat().st_size > max_content_size:
                        continue

                    content = parse_file(file_path)
                    if query_lower in content.lower():
                        # Find context around match
                        idx = content.lower().find(query_lower)
                        start = max(0, idx - 50)
                        end = min(len(content), idx + len(query) + 50)
                        context = content[start:end]
                        if start > 0:
                            context = "..." + context
                        if end < len(content):
                            context = context + "..."

                        results.append({
                            "path": str(rel_path),
                            "match_type": "content",
                            "name": filename,
                            "context": context,
                        })
                except Exception:
                    pass  # Skip files that can't be read

            if len(results) >= max_results:
                break

        if len(results) >= max_results:
            break

    return json.dumps(
        {
            "query": query,
            "total_results": len(results),
            "truncated": len(results) >= max_results,
            "results": results,
        },
        indent=2,
    )


def create_list_directory_tool(base_directory: str) -> Tool:
    """Create a list_directory tool bound to a base directory.

    Args:
        base_directory: Base directory for file operations.

    Returns:
        Tool instance.
    """
    def bound_list_directory(path: str = ".", recursive: bool = False) -> str:
        return list_directory(
            path=path,
            recursive=recursive,
            base_directory=base_directory,
        )

    return Tool(
        name="list_directory",
        description="List files and subdirectories in a directory. Use this to explore the file structure.",
        parameters={
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Relative path to the directory (default: current directory)",
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Whether to list recursively (default: false)",
                },
            },
            "required": [],
        },
        function=bound_list_directory,
    )


def create_read_file_tool(base_directory: str, max_size_kb: int = 1000) -> Tool:
    """Create a read_file tool bound to a base directory.

    Args:
        base_directory: Base directory for file operations.
        max_size_kb: Maximum file size in KB.

    Returns:
        Tool instance.
    """
    def bound_read_file(filepath: str) -> str:
        return read_file(
            filepath=filepath,
            base_directory=base_directory,
            max_size_kb=max_size_kb,
        )

    return Tool(
        name="read_file",
        description="Read and parse the contents of a file. Supports text, PDF, Word, and Excel files.",
        parameters={
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "Relative path to the file to read",
                },
            },
            "required": ["filepath"],
        },
        function=bound_read_file,
    )


def create_search_files_tool(base_directory: str) -> Tool:
    """Create a search_files tool bound to a base directory.

    Args:
        base_directory: Base directory for file operations.

    Returns:
        Tool instance.
    """
    def bound_search_files(
        query: str,
        path: str = ".",
        search_content: bool = True,
    ) -> str:
        return search_files(
            query=query,
            path=path,
            base_directory=base_directory,
            search_content=search_content,
        )

    return Tool(
        name="search_files",
        description="Search for files by name or content. Returns matching files with context.",
        parameters={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query (filename pattern or content to find)",
                },
                "path": {
                    "type": "string",
                    "description": "Relative path to search within (default: current directory)",
                },
                "search_content": {
                    "type": "boolean",
                    "description": "Whether to search file contents (default: true)",
                },
            },
            "required": ["query"],
        },
        function=bound_search_files,
    )
