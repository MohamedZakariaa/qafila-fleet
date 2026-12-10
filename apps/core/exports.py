"""Tenant-safe Excel (.xlsx) export builder with formula-injection protection."""

from io import BytesIO
from typing import Any

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_cell(value: Any) -> Any:
    """Prevent spreadsheet formula injection while preserving numbers and dates."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def build_xlsx_response(
    *,
    filename: str,
    sheets: list[tuple[str, list[str], list[list[Any]]]],
    rtl: bool = True,
) -> HttpResponse:
    """
    Build an HttpResponse containing an .xlsx workbook.

    `sheets` is a list of `(sheet_title, headers, rows)` tuples.
    """
    wb = Workbook()
    # Remove default sheet once we populate our named sheets
    default_ws = wb.active

    for idx, (title, headers, rows) in enumerate(sheets):
        ws = default_ws if idx == 0 else wb.create_sheet()
        ws.title = title[:31]
        if rtl:
            ws.views.sheetView[0].rightToLeft = True

        ws.append([_sanitize_cell(h) for h in headers])
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for row in rows:
            ws.append([_sanitize_cell(v) for v in row])

        for col_idx, col_cells in enumerate(ws.columns, start=1):
            max_len = max((len(str(c.value or "")) for c in col_cells), default=10)
            col_letter = ws.cell(row=1, column=col_idx).column_letter
            ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 45)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
