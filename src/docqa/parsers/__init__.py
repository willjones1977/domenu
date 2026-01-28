"""File parsers for DocQA."""

from docqa.parsers.text import parse_text_file
from docqa.parsers.pdf import parse_pdf_file
from docqa.parsers.docx import parse_docx_file
from docqa.parsers.xlsx import parse_xlsx_file
from docqa.parsers.base import get_parser, parse_file, SUPPORTED_EXTENSIONS

__all__ = [
    "parse_text_file",
    "parse_pdf_file",
    "parse_docx_file",
    "parse_xlsx_file",
    "get_parser",
    "parse_file",
    "SUPPORTED_EXTENSIONS",
]
