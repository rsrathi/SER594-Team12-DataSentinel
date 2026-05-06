import json
import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.dataset import Dataset
from app.models.user import User
from app.schemas.dataset import (
    DatasetResponse,
    DtypeMismatchItem,
    NullableMismatchItem,
    QueryRequest,
    QueryResponse,
    SchemaValidateRequest,
    SchemaValidateResponse,
)
from app.services.ingestion import extract_schema, load_dataframe, save_upload, schema_to_text
from app.services.schema_alignment import compare_expected_to_uploaded
from app.services.anomaly_detection import analyze_rows
from app.services.llm import build_system_prompt, critique_sql, query_llm
from app.services.rag import index_dataset_schema, retrieve_context
from app.services.sql_runner import execute_sql, normalize_sql_for_duckdb, quote_identifier, quote_literal

router = APIRouter(prefix="/datasets", tags=["Datasets"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
MAX_FILE_SIZE_MB = 50


def _is_null_count_question(question: str) -> bool:
    normalized = question.strip().lower()
    return "null" in normalized and (
        "per column" in normalized
        or "each column" in normalized
        or "all column" in normalized
        or "every column" in normalized
    )


def _build_null_count_query(schema: list[dict]) -> str:
    selects = []
    for column in schema:
        name = column["name"]
        selects.append(
            "SELECT "
            f"{quote_literal(name)} AS column_name, "
            f"SUM(CASE WHEN {quote_identifier(name)} IS NULL THEN 1 ELSE 0 END) AS null_count "
            "FROM df"
        )
    return "\nUNION ALL\n".join(selects)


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
        original_filename=file.filename,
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


@router.post("/{dataset_id}/schema/validate", response_model=SchemaValidateResponse)
def validate_expected_schema(
    dataset_id: int,
    request: Request,
    body: SchemaValidateRequest,
    db: Session = Depends(get_db),
):
    """
    Compare the dataset's inferred upload schema to a caller-provided expected schema.
    Returns missing/extra columns, dtype and nullable mismatches, and plain-language messages.
    """
    user: User = request.state.user
    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id,
        Dataset.user_id == user.id,
    ).first()
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    uploaded = json.loads(dataset.schema_json)
    result = compare_expected_to_uploaded(body.expected_schema, uploaded)

    expected_distinct = len({c.name.strip() for c in body.expected_schema})

    return SchemaValidateResponse(
        aligned=result.aligned,
        dataset_id=dataset.id,
        dataset_filename=dataset.filename,
        expected_column_count=expected_distinct,
        uploaded_column_count=len(uploaded),
        duplicate_expected_names=result.duplicate_expected_names,
        missing_columns=result.missing_columns,
        extra_columns=result.extra_columns,
        dtype_mismatches=[
            DtypeMismatchItem(
                column_name=m.column_name,
                expected_dtype=m.expected_dtype,
                uploaded_dtype=m.uploaded_dtype,
                expected_normalized=m.expected_normalized,
                uploaded_normalized=m.uploaded_normalized,
            )
            for m in result.dtype_mismatches
        ],
        nullable_mismatches=[
            NullableMismatchItem(
                column_name=n.column_name,
                expected_nullable=n.expected_nullable,
                uploaded_nullable=n.uploaded_nullable,
            )
            for n in result.nullable_mismatches
        ],
        messages=result.messages,
    )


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
    critique_triggered = False
    sql_revised = False
    critique_issues_str = ""

    if _is_null_count_question(payload.question):
        sql = _build_null_count_query(schema)
        summary = "This query returns the number of null values found in each column."
    else:
        schema_text = schema_to_text(dataset.filename, schema)
        context_chunks = retrieve_context(dataset.id, payload.question, n_results=5)
        system_prompt = build_system_prompt(schema_text, context_chunks)

        try:
            llm_result = query_llm(system_prompt, payload.question)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"LLM error: {e}")

        schema_columns = [column["name"] for column in schema]
        sql = normalize_sql_for_duckdb(llm_result["sql"], schema_columns)
        summary = llm_result["summary"]

        # Self-critique: second-pass AI validation of the generated SQL
        try:
            critique = critique_sql(sql, schema_text)
            critique_triggered = True
            critique_issues_str = "; ".join(critique.issues) if critique.issues else ""
            if critique.was_revised:
                sql = normalize_sql_for_duckdb(critique.revised_sql, schema_columns)
                sql_revised = True
        except Exception as e:
            logger.warning("SQL critique step failed (non-blocking): %s", e)

    try:
        rows = execute_sql(dataset.file_path, sql)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"SQL execution error: {e}. Generated SQL: {sql}",
        )

    anomaly_report = analyze_rows(rows)

    audit_log = AuditLog(
        user_id=user.id,
        dataset_id=dataset.id,
        question=payload.question,
        sql_generated=sql,
        summary=summary,
        critique_triggered=critique_triggered,
        sql_revised=sql_revised,
        critique_issues=critique_issues_str,
        row_count_returned=len(rows),
        anomaly_json=json.dumps(anomaly_report),
    )
    db.add(audit_log)
    db.commit()

    return QueryResponse(
        dataset_id=dataset.id,
        question=payload.question,
        sql=sql,
        summary=summary,
        rows=rows,
        anomaly_count=anomaly_report["anomaly_count"],
        flagged_columns=anomaly_report["flagged_columns"],
        anomaly_summary=anomaly_report["anomaly_summary"],
        anomaly_details=anomaly_report["anomaly_details"],
    )
