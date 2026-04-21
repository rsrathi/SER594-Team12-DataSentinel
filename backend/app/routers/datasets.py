import json
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status

logger = logging.getLogger(__name__)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.dataset import DatasetResponse, QueryRequest, QueryResponse
from app.services.ingestion import extract_schema, load_dataframe, save_upload, schema_to_text
from app.services.llm import build_system_prompt, query_llm
from app.services.rag import index_dataset_schema, retrieve_context
from app.services.sql_runner import execute_sql

router = APIRouter(prefix="/datasets", tags=["Datasets"])

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_MB = 50


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    user: User = request.state.user

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    file_bytes = await file.read()
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large ({size_mb:.1f} MB). Max: {MAX_FILE_SIZE_MB} MB.",
        )

    file_path = save_upload(file_bytes, file.filename)

    try:
        df = load_dataframe(file_path)
        schema = extract_schema(df)
        row_count = len(df)
    except Exception as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Could not parse file: {e}")

    dataset = Dataset(
        user_id=user.id,
        filename=file.filename,
        file_path=str(file_path),
        schema_json=json.dumps(schema),
        row_count=row_count,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    try:
        index_dataset_schema(dataset.id, schema_to_text(file.filename, schema))
    except Exception as e:
        logger.warning("ChromaDB indexing failed for dataset %s: %s", dataset.id, e)

    return DatasetResponse(id=dataset.id, filename=dataset.filename, row_count=dataset.row_count, schema=schema)


@router.get("", response_model=list[DatasetResponse])
def list_datasets(request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    datasets = db.query(Dataset).filter(Dataset.user_id == user.id).all()
    return [
        DatasetResponse(id=d.id, filename=d.filename, row_count=d.row_count, schema=json.loads(d.schema_json))
        for d in datasets
    ]


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: int, request: Request, db: Session = Depends(get_db)):
    user: User = request.state.user
    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id,
        Dataset.user_id == user.id,
    ).first()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    file_path = Path(dataset.file_path)
    db.delete(dataset)
    db.commit()
    file_path.unlink(missing_ok=True)


@router.post("/query", response_model=QueryResponse)
def query_dataset(request: Request, payload: QueryRequest, db: Session = Depends(get_db)):
    user: User = request.state.user

    dataset = db.query(Dataset).filter(
        Dataset.id == payload.dataset_id,
        Dataset.user_id == user.id,
    ).first()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    schema = json.loads(dataset.schema_json)
    schema_text = schema_to_text(dataset.filename, schema)
    context_chunks = retrieve_context(dataset.id, payload.question, n_results=5)
    system_prompt = build_system_prompt(schema_text, context_chunks)

    try:
        llm_result = query_llm(system_prompt, payload.question)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"LLM error: {e}")

    try:
        rows = execute_sql(dataset.file_path, llm_result["sql"])
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"SQL execution error: {e}. Generated SQL: {llm_result['sql']}",
        )

    return QueryResponse(
        dataset_id=dataset.id,
        question=payload.question,
        sql=llm_result["sql"],
        summary=llm_result["summary"],
        rows=rows,
    )
