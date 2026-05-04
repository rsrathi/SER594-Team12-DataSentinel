from datetime import datetime, timezone
from io import BytesIO
from textwrap import wrap
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit_log import AuditLogResponse

router = APIRouter(prefix="/audit-log", tags=["Audit Log"])

EXPORT_HEADERS = [
    "Created At",
    "Dataset",
    "Dataset ID",
    "Question",
    "Summary",
    "SQL Generated",
    "Rows Returned",
    "Status",
    "Critique Triggered",
]


def _audit_query(db: Session, user_id: int):
    return (
        db.query(AuditLog)
        .options(joinedload(AuditLog.dataset))
        .filter(AuditLog.user_id == user_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    )


def _format_datetime(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _export_row(log: AuditLog) -> list:
    return [
        _format_datetime(log.created_at),
        log.dataset_filename or f"Dataset #{log.dataset_id}",
        log.dataset_id,
        log.question,
        log.summary or "",
        log.sql_generated,
        log.row_count_returned,
        log.status,
        "Yes" if log.critique_triggered else "No",
    ]


def _build_xlsx(logs: list[AuditLog]) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Audit Log"
    sheet.append(EXPORT_HEADERS)

    header_fill = PatternFill("solid", fgColor="E5E7EB")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="111827")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="top")

    for log in logs:
        sheet.append(_export_row(log))

    widths = [22, 24, 12, 42, 48, 64, 14, 18, 18]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def _escape_pdf_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _pdf_lines(logs: list[AuditLog]) -> list[str]:
    lines = [
        "DataSentinel Audit Log Report",
        f"Generated: {_format_datetime(datetime.now(timezone.utc))}",
        f"Records: {len(logs)}",
        "",
    ]

    for index, log in enumerate(logs, start=1):
        dataset_name = log.dataset_filename or f"Dataset #{log.dataset_id}"
        lines.extend(
            [
                f"{index}. {_format_datetime(log.created_at)} | {dataset_name} | {log.status}",
                f"Rows returned: {log.row_count_returned} | Critique triggered: {'Yes' if log.critique_triggered else 'No'}",
            ]
        )
        for label, value in (
            ("Question", log.question),
            ("Summary", log.summary or "No summary available."),
            ("SQL", log.sql_generated),
        ):
            text = str(value).replace("\r", "")
            wrapped_lines: list[str] = []
            for source_line in text.split("\n"):
                wrapped_lines.extend(wrap(source_line, width=94) or [""])
            for line_number, wrapped_line in enumerate(wrapped_lines):
                prefix = f"{label}: " if line_number == 0 else "  "
                lines.append(f"{prefix}{wrapped_line}")
        lines.append("")

    return lines


def _build_pdf(logs: list[AuditLog]) -> BytesIO:
    lines = _pdf_lines(logs)
    max_lines_per_page = 52
    pages = [lines[index:index + max_lines_per_page] for index in range(0, len(lines), max_lines_per_page)] or [[]]

    objects: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    }
    page_ids: list[int] = []

    for page_index, page_lines in enumerate(pages):
        page_id = 4 + page_index * 2
        content_id = page_id + 1
        page_ids.append(page_id)

        commands = ["BT", "/F1 10 Tf", "42 750 Td", "14 TL"]
        for line in page_lines:
            commands.append(f"({_escape_pdf_text(line)}) Tj")
            commands.append("T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1", "replace")

        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        objects[content_id] = b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream"

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    max_object_id = max(objects)
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0] * (max_object_id + 1)
    for object_id in range(1, max_object_id + 1):
        offsets[object_id] = len(pdf)
        pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
        pdf.extend(objects[object_id])
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {max_object_id + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for object_id in range(1, max_object_id + 1):
        pdf.extend(f"{offsets[object_id]:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {max_object_id + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n"
        .encode("ascii")
    )

    output = BytesIO(bytes(pdf))
    output.seek(0)
    return output


@router.get("", response_model=list[AuditLogResponse])
def get_audit_log(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    user: User = request.state.user
    offset = (page - 1) * page_size

    return (
        _audit_query(db, user.id)
        .offset(offset)
        .limit(page_size)
        .all()
    )


@router.get("/export")
def export_audit_log(
    request: Request,
    format: Literal["xlsx", "pdf"] = Query("xlsx"),
    db: Session = Depends(get_db),
):
    user: User = request.state.user
    logs = _audit_query(db, user.id).all()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")

    if format == "pdf":
        output = _build_pdf(logs)
        filename = f"audit-log-{timestamp}.pdf"
        media_type = "application/pdf"
    else:
        output = _build_xlsx(logs)
        filename = f"audit-log-{timestamp}.xlsx"
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return StreamingResponse(
        output,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
