"""Output generation tools for DocQA agent."""

import json
from pathlib import Path
from typing import Any

from docqa.tools.registry import Tool


def write_markdown(
    content: str,
    filename: str,
    base_directory: str = ".",
    output_dir: str | None = None,
) -> str:
    """Create a Markdown report file.

    Args:
        content: Markdown content to write.
        filename: Name of the output file.
        base_directory: Base directory for operations.
        output_dir: Optional output subdirectory.

    Returns:
        Status message.
    """
    base_path = Path(base_directory).resolve()

    # Determine output path
    if output_dir:
        output_path = base_path / output_dir
    else:
        output_path = base_path

    # Ensure .md extension
    if not filename.endswith(".md"):
        filename = filename + ".md"

    file_path = output_path / filename

    # Security check
    try:
        file_path.resolve().relative_to(base_path)
    except ValueError:
        return f"Error: Cannot write outside base directory"

    try:
        # Create output directory if needed
        output_path.mkdir(parents=True, exist_ok=True)

        # Write the file
        file_path.write_text(content, encoding="utf-8")

        return f"Successfully created Markdown report: {file_path.relative_to(base_path)}"
    except Exception as e:
        return f"Error writing Markdown file: {e}"


def write_spreadsheet(
    data: list[list[Any]] | list[dict[str, Any]],
    filename: str,
    sheet_name: str = "Sheet1",
    base_directory: str = ".",
    output_dir: str | None = None,
) -> str:
    """Create an Excel spreadsheet file.

    Args:
        data: Data to write. Can be:
            - List of lists (rows of values)
            - List of dicts (each dict is a row, keys become headers)
        filename: Name of the output file.
        sheet_name: Name of the worksheet.
        base_directory: Base directory for operations.
        output_dir: Optional output subdirectory.

    Returns:
        Status message.
    """
    try:
        from openpyxl import Workbook
        from openpyxl.utils import get_column_letter
    except ImportError:
        return "Error: openpyxl is required for spreadsheet generation"

    base_path = Path(base_directory).resolve()

    # Determine output path
    if output_dir:
        output_path = base_path / output_dir
    else:
        output_path = base_path

    # Ensure .xlsx extension
    if not filename.endswith(".xlsx"):
        filename = filename + ".xlsx"

    file_path = output_path / filename

    # Security check
    try:
        file_path.resolve().relative_to(base_path)
    except ValueError:
        return f"Error: Cannot write outside base directory"

    try:
        # Create output directory if needed
        output_path.mkdir(parents=True, exist_ok=True)

        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name

        # Handle different data formats
        if not data:
            ws.cell(row=1, column=1, value="No data")
        elif isinstance(data[0], dict):
            # List of dicts - extract headers from keys
            headers = list(data[0].keys())
            for col_idx, header in enumerate(headers, start=1):
                ws.cell(row=1, column=col_idx, value=header)

            for row_idx, row_data in enumerate(data, start=2):
                for col_idx, header in enumerate(headers, start=1):
                    value = row_data.get(header, "")
                    ws.cell(row=row_idx, column=col_idx, value=value)

            # Auto-adjust column widths
            for col_idx, header in enumerate(headers, start=1):
                col_letter = get_column_letter(col_idx)
                max_width = len(str(header))
                for row_data in data:
                    cell_value = str(row_data.get(header, ""))
                    max_width = max(max_width, len(cell_value))
                ws.column_dimensions[col_letter].width = min(max_width + 2, 50)
        else:
            # List of lists
            for row_idx, row_data in enumerate(data, start=1):
                if isinstance(row_data, (list, tuple)):
                    for col_idx, value in enumerate(row_data, start=1):
                        ws.cell(row=row_idx, column=col_idx, value=value)
                else:
                    ws.cell(row=row_idx, column=1, value=row_data)

            # Auto-adjust column widths based on first row
            if data and isinstance(data[0], (list, tuple)):
                for col_idx in range(1, len(data[0]) + 1):
                    col_letter = get_column_letter(col_idx)
                    max_width = 10
                    for row_data in data:
                        if col_idx <= len(row_data):
                            max_width = max(max_width, len(str(row_data[col_idx - 1])))
                    ws.column_dimensions[col_letter].width = min(max_width + 2, 50)

        # Save workbook
        wb.save(file_path)

        row_count = len(data) if data else 0
        return f"Successfully created spreadsheet: {file_path.relative_to(base_path)} ({row_count} rows)"
    except Exception as e:
        return f"Error writing spreadsheet: {e}"


def create_write_markdown_tool(
    base_directory: str,
    output_dir: str | None = None,
) -> Tool:
    """Create a write_markdown tool bound to a base directory.

    Args:
        base_directory: Base directory for operations.
        output_dir: Optional default output subdirectory.

    Returns:
        Tool instance.
    """
    def bound_write_markdown(content: str, filename: str) -> str:
        return write_markdown(
            content=content,
            filename=filename,
            base_directory=base_directory,
            output_dir=output_dir,
        )

    return Tool(
        name="write_markdown",
        description="Create a Markdown report file with the specified content.",
        parameters={
            "type": "object",
            "properties": {
                "content": {
                    "type": "string",
                    "description": "The Markdown content to write to the file",
                },
                "filename": {
                    "type": "string",
                    "description": "Name of the output file (will add .md extension if missing)",
                },
            },
            "required": ["content", "filename"],
        },
        function=bound_write_markdown,
    )


def create_write_spreadsheet_tool(
    base_directory: str,
    output_dir: str | None = None,
) -> Tool:
    """Create a write_spreadsheet tool bound to a base directory.

    Args:
        base_directory: Base directory for operations.
        output_dir: Optional default output subdirectory.

    Returns:
        Tool instance.
    """
    def bound_write_spreadsheet(
        data: list[list[Any]] | list[dict[str, Any]] | str,
        filename: str,
        sheet_name: str = "Sheet1",
    ) -> str:
        # Handle JSON string input
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                return "Error: Invalid JSON data format"

        return write_spreadsheet(
            data=data,
            filename=filename,
            sheet_name=sheet_name,
            base_directory=base_directory,
            output_dir=output_dir,
        )

    return Tool(
        name="write_spreadsheet",
        description="Create an Excel spreadsheet (.xlsx) with the specified data. Data can be a list of lists (rows) or a list of dictionaries (each dict is a row, keys become headers).",
        parameters={
            "type": "object",
            "properties": {
                "data": {
                    "type": "array",
                    "description": "Data to write: either a list of lists (rows) or a list of objects (keys become column headers)",
                    "items": {
                        "oneOf": [
                            {"type": "array"},
                            {"type": "object"},
                        ]
                    },
                },
                "filename": {
                    "type": "string",
                    "description": "Name of the output file (will add .xlsx extension if missing)",
                },
                "sheet_name": {
                    "type": "string",
                    "description": "Name of the worksheet (default: Sheet1)",
                },
            },
            "required": ["data", "filename"],
        },
        function=bound_write_spreadsheet,
    )
