"""PDF file parser for DocQA."""

from pathlib import Path


def parse_pdf_file(filepath: Path) -> str:
    """Parse a PDF file and extract text content.

    Uses PyMuPDF (fitz) for PDF parsing.

    Args:
        filepath: Path to the PDF file.

    Returns:
        Extracted text content from all pages.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        ValueError: If the file cannot be parsed as PDF.
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError(
            "PyMuPDF is required for PDF parsing. Install it with: pip install pymupdf"
        )

    try:
        doc = fitz.open(filepath)
    except Exception as e:
        raise ValueError(f"Failed to open PDF file {filepath}: {e}") from e

    text_parts = []

    for page_num, page in enumerate(doc, start=1):
        try:
            text = page.get_text()
            if text.strip():
                text_parts.append(f"--- Page {page_num} ---\n{text}")
        except Exception as e:
            text_parts.append(f"--- Page {page_num} ---\n[Error extracting text: {e}]")

    doc.close()

    if not text_parts:
        return "[No text content found in PDF]"

    return "\n\n".join(text_parts)


def is_pdf_file(filepath: Path) -> bool:
    """Check if a file is a PDF.

    Args:
        filepath: Path to check.

    Returns:
        True if the file has a .pdf extension.
    """
    return filepath.suffix.lower() == ".pdf"
