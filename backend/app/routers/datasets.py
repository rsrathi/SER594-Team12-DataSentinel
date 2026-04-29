import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.dataset import Dataset
from app.schemas.dataset import QueryRequest, QueryResponse
from app.services.llm import query_llm
from app.services.sql_runner import execute_sql

router = APIRouter(prefix="/datasets", tags=["Datasets"])


def _dataset_schema(dataset: Dataset) -> dict:
    columns = []
    for column in dataset.columns:
        sample_values = column.sample_values
        if isinstance(sample_values, str):
            try:
                sample_values = json.loads(sample_values)
            except Exception:
                sample_values = []

        columns.append(
            {
                "name": column.name,
                "inferred_type": column.inferred_type,
                "nullable": column.nullable,
                "null_count": column.null_count,
                "sample_values": sample_values or [],
            }
        )

    return {"row_count": dataset.row_count, "columns": columns}


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Generate SQL for a dataset question and execute it",
)
def query_dataset(
    request: Request,
    payload: QueryRequest,
    db: Session = Depends(get_db),
):
    user = request.state.user

    dataset = (
        db.query(Dataset)
        .filter(Dataset.id == payload.dataset_id, Dataset.user_id == user.id)
        .first()
    )
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")

    schema = _dataset_schema(dataset)

    try:
        llm_result = query_llm(schema, payload.question)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"LLM error: {exc}")

    try:
        rows = execute_sql(dataset.file_path, llm_result["sql"])
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"SQL execution error: {exc}. Generated SQL: {llm_result['sql']}",
        )

    return QueryResponse(
        dataset_id=dataset.id,
        question=payload.question,
        sql=llm_result["sql"],
        summary=llm_result["summary"],
        rows=rows,
        critique_triggered=llm_result.get("critique_triggered", False),
    )
