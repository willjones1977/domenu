"""Word document parser for DocQA."""

from pathlib import Path


def parse_docx_file(filepath: Path) -> str:
    """Parse a Word document and extract text content.

    Uses python-docx for document parsing.

    Args:
        filepath: Path to the Word document.

    Returns:
        Extracted text content from the document.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        ValueError: If the file cannot be parsed as DOCX.
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is required for Word document parsing. "
            "Install it with: pip install python-docx"
        )

    try:
        doc = Document(filepath)
    except Exception as e:
        raise ValueError(f"Failed to open Word document {filepath}: {e}") from e

    text_parts = []

    # Extract paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            # Include heading style information if available
            if para.style and para.style.name.startswith("Heading"):
                level = para.style.name.replace("Heading ", "")
                try:
                    level_num = int(level)
                    prefix = "#" * level_num + " "
                except ValueError:
                    prefix = "## "
                text_parts.append(f"{prefix}{para.text}")
            else:
                text_parts.append(para.text)

    # Extract tables
    for table_idx, table in enumerate(doc.tables, start=1):
        table_text = [f"\n[Table {table_idx}]"]
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells]
            table_text.append(" | ".join(row_cells))
        text_parts.append("\n".join(table_text))

    if not text_parts:
        return "[No text content found in document]"

    return "\n\n".join(text_parts)


def is_docx_file(filepath: Path) -> bool:
    """Check if a file is a Word document.

    Args:
        filepath: Path to check.

    Returns:
        True if the file has a .docx or .doc extension.
    """
    return filepath.suffix.lower() in (".docx", ".doc")
