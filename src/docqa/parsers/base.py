"""Base parser functionality and parser registry."""

from pathlib import Path
from typing import Callable

from docqa.parsers.text import parse_text_file, is_text_file, TEXT_EXTENSIONS
from docqa.parsers.pdf import parse_pdf_file, is_pdf_file
from docqa.parsers.docx import parse_docx_file, is_docx_file
from docqa.parsers.xlsx import parse_xlsx_file, is_excel_file


# All supported file extensions
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".xlsm"}


def get_parser(filepath: Path) -> Callable[[Path], str] | None:
    """Get the appropriate parser for a file.

    Args:
        filepath: Path to the file.

    Returns:
        Parser function if file type is supported, None otherwise.
    """
    filepath = Path(filepath)

    if is_pdf_file(filepath):
        return parse_pdf_file
    elif is_docx_file(filepath):
        return parse_docx_file
    elif is_excel_file(filepath):
        return parse_xlsx_file
    elif is_text_file(filepath):
        return parse_text_file
    else:
        return None


def parse_file(filepath: Path) -> str:
    """Parse a file and return its text content.

    Automatically selects the appropriate parser based on file extension.

    Args:
        filepath: Path to the file.

    Returns:
        Text content of the file.

    Raises:
        ValueError: If the file type is not supported.
        FileNotFoundError: If the file doesn't exist.
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    parser = get_parser(filepath)

    if parser is None:
        raise ValueError(f"Unsupported file type: {filepath.suffix}")

    return parser(filepath)


def is_supported_file(filepath: Path) -> bool:
    """Check if a file type is supported.

    Args:
        filepath: Path to check.

    Returns:
        True if the file type is supported.
    """
    return filepath.suffix.lower() in SUPPORTED_EXTENSIONS


def get_file_info(filepath: Path) -> dict:
    """Get information about a file.

    Args:
        filepath: Path to the file.

    Returns:
        Dictionary with file information.
    """
    filepath = Path(filepath)

    info = {
        "path": str(filepath),
        "name": filepath.name,
        "extension": filepath.suffix.lower(),
        "supported": is_supported_file(filepath),
    }

    if filepath.exists():
        stat = filepath.stat()
        info["size_bytes"] = stat.st_size
        info["size_kb"] = round(stat.st_size / 1024, 2)
        info["exists"] = True
    else:
        info["exists"] = False

    return info
