"""Excel file parser for DocQA."""

from pathlib import Path


def parse_xlsx_file(filepath: Path, max_rows: int = 1000) -> str:
    """Parse an Excel file and extract data.

    Uses openpyxl for .xlsx files and pandas as fallback.

    Args:
        filepath: Path to the Excel file.
        max_rows: Maximum number of rows to read per sheet (default: 1000).

    Returns:
        Formatted text representation of the spreadsheet data.

    Raises:
        FileNotFoundError: If the file doesn't exist.
        ValueError: If the file cannot be parsed as Excel.
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    suffix = filepath.suffix.lower()

    if suffix == ".xlsx":
        return _parse_xlsx_openpyxl(filepath, max_rows)
    elif suffix in (".xls", ".xlsm"):
        return _parse_excel_pandas(filepath, max_rows)
    else:
        raise ValueError(f"Unsupported Excel format: {suffix}")


def _parse_xlsx_openpyxl(filepath: Path, max_rows: int) -> str:
    """Parse .xlsx file using openpyxl."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ImportError(
            "openpyxl is required for Excel parsing. Install it with: pip install openpyxl"
        )

    try:
        wb = load_workbook(filepath, read_only=True, data_only=True)
    except Exception as e:
        raise ValueError(f"Failed to open Excel file {filepath}: {e}") from e

    text_parts = []

    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        sheet_text = [f"=== Sheet: {sheet_name} ==="]

        rows_data = []
        for row_idx, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            if row_idx > max_rows:
                sheet_text.append(f"\n[Truncated at {max_rows} rows]")
                break

            # Convert None to empty string
            row_values = [str(cell) if cell is not None else "" for cell in row]

            # Skip completely empty rows
            if any(v.strip() for v in row_values):
                rows_data.append(row_values)

        # Format as table
        if rows_data:
            # Calculate column widths
            num_cols = max(len(row) for row in rows_data) if rows_data else 0
            col_widths = [0] * num_cols

            for row in rows_data:
                for col_idx, cell in enumerate(row):
                    if col_idx < num_cols:
                        col_widths[col_idx] = max(col_widths[col_idx], min(len(cell), 30))

            # Format rows
            for row_idx, row in enumerate(rows_data):
                formatted_cells = []
                for col_idx, cell in enumerate(row):
                    if col_idx < num_cols:
                        width = col_widths[col_idx]
                        formatted_cells.append(cell[:width].ljust(width))
                sheet_text.append(" | ".join(formatted_cells))

                # Add separator after header (first row)
                if row_idx == 0:
                    separator = "-+-".join("-" * w for w in col_widths)
                    sheet_text.append(separator)

        text_parts.append("\n".join(sheet_text))

    wb.close()

    if not text_parts:
        return "[No data found in spreadsheet]"

    return "\n\n".join(text_parts)


def _parse_excel_pandas(filepath: Path, max_rows: int) -> str:
    """Parse Excel file using pandas (fallback for .xls files)."""
    try:
        import pandas as pd
    except ImportError:
        raise ImportError(
            "pandas is required for parsing .xls files. Install it with: pip install pandas"
        )

    try:
        excel_file = pd.ExcelFile(filepath)
    except Exception as e:
        raise ValueError(f"Failed to open Excel file {filepath}: {e}") from e

    text_parts = []

    for sheet_name in excel_file.sheet_names:
        try:
            df = pd.read_excel(excel_file, sheet_name=sheet_name, nrows=max_rows)
            sheet_text = [f"=== Sheet: {sheet_name} ==="]

            if not df.empty:
                # Convert to string representation
                table_str = df.to_string(index=False, max_colwidth=30)
                sheet_text.append(table_str)

                if len(df) >= max_rows:
                    sheet_text.append(f"\n[Truncated at {max_rows} rows]")
            else:
                sheet_text.append("[Empty sheet]")

            text_parts.append("\n".join(sheet_text))
        except Exception as e:
            text_parts.append(f"=== Sheet: {sheet_name} ===\n[Error reading sheet: {e}]")

    excel_file.close()

    if not text_parts:
        return "[No data found in spreadsheet]"

    return "\n\n".join(text_parts)


def is_excel_file(filepath: Path) -> bool:
    """Check if a file is an Excel spreadsheet.

    Args:
        filepath: Path to check.

    Returns:
        True if the file has a supported Excel extension.
    """
    return filepath.suffix.lower() in (".xlsx", ".xls", ".xlsm")
