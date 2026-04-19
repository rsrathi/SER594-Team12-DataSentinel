import json
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.dataset import Dataset, DatasetColumn
from app.models.user import User
from app.schemas.dataset import DatasetListItem, DatasetResponse
from app.services.embedding_service import embed_schema
from app.services.schema_extractor import extract_schema

router = APIRouter(prefix="/datasets", tags=["Datasets"])

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/data/uploads"))
ALLOWED_SUFFIXES = {".csv", ".xlsx", ".xls", ".xlsm"}


def _save_upload(file: UploadFile) -> tuple[str, str]:
    """
    Persist the uploaded file to disk.
    Returns (stored_filename, full_path).
    """
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(file.filename or "upload").suffix.lower()
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    dest = UPLOAD_DIR / stored_name
    contents = file.file.read()
    dest.write_bytes(contents)
    return stored_name, str(dest)


@router.post(
    "/upload",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a CSV or Excel dataset",
)
def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Accept a CSV or Excel file, extract its schema, save metadata to
    PostgreSQL, and embed the schema into ChromaDB.

    **Supported formats:** `.csv`, `.xlsx`, `.xls`, `.xlsm`
    """
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(ALLOWED_SUFFIXES)}",
        )

    stored_name, file_path = _save_upload(file)

    try:
        schema = extract_schema(file_path)
    except Exception as exc:
        Path(file_path).unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not parse file: {exc}",
        )

    dataset = Dataset(
        user_id=current_user.id,
        filename=stored_name,
        original_filename=file.filename or stored_name,
        file_path=file_path,
        row_count=schema["row_count"],
    )
    db.add(dataset)
    db.flush()

    for col in schema["columns"]:
        db.add(
            DatasetColumn(
                dataset_id=dataset.id,
                name=col["name"],
                inferred_type=col["inferred_type"],
                nullable=col["nullable"],
                null_count=col["null_count"],
                sample_values=json.dumps(col.get("sample_values") or []),
            )
        )

    db.commit()
    db.refresh(dataset)

    try:
        embed_schema(dataset.id, dataset.original_filename, schema)
    except Exception:
        pass

    for col_orm in dataset.columns:
        if col_orm.sample_values and isinstance(col_orm.sample_values, str):
            try:
                col_orm.sample_values = json.loads(col_orm.sample_values)
            except Exception:
                col_orm.sample_values = []

    return dataset


@router.get(
    "",
    response_model=list[DatasetListItem],
    summary="List all datasets for the current user",
)
def list_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all datasets uploaded by the authenticated user."""
    return (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .all()
    )


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get a dataset with its full column schema",
)
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a single dataset and all its inferred column metadata."""
    dataset = (
        db.query(Dataset)
        .filter(Dataset.id == dataset_id, Dataset.user_id == current_user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    for col_orm in dataset.columns:
        if col_orm.sample_values and isinstance(col_orm.sample_values, str):
            try:
                col_orm.sample_values = json.loads(col_orm.sample_values)
            except Exception:
                col_orm.sample_values = []

    return dataset
