from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.embedding_service import embed_document

router = APIRouter(prefix="/docs", tags=["Documentation"])

ALLOWED_DOC_SUFFIXES = {".txt", ".md", ".rst"}
MAX_DOC_BYTES = 5 * 1024 * 1024


class DocUploadResponse(BaseModel):
    source: str
    chunks_embedded: int
    message: str


@router.post(
    "/upload",
    response_model=DocUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a documentation file into ChromaDB",
)
async def upload_documentation(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """
    Upload a plain-text or Markdown documentation file.

    The file is chunked and embedded into ChromaDB's **documentation**
    collection so the AI can retrieve relevant context when answering
    questions about your data.

    **Supported formats:** `.txt`, `.md`, `.rst`  
    **Max size:** 5 MB
    """
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_DOC_SUFFIXES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(ALLOWED_DOC_SUFFIXES)}",
        )

    raw = await file.read()
    if len(raw) > MAX_DOC_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 5 MB limit.",
        )

    try:
        content = raw.decode("utf-8", errors="replace")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not decode file as UTF-8: {exc}",
        )

    source_name = file.filename or "unknown"

    try:
        chunks_embedded = embed_document(content, source_name, current_user.id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Embedding failed: {exc}",
        )

    return DocUploadResponse(
        source=source_name,
        chunks_embedded=chunks_embedded,
        message=f"Successfully embedded '{source_name}' into {chunks_embedded} chunk(s).",
    )
