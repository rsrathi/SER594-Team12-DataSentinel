from pydantic import BaseModel


class DatasetResponse(BaseModel):
    id: int
    filename: str
    row_count: int
    schema: list[dict]
from datetime import datetime

from pydantic import BaseModel


class ColumnSchema(BaseModel):
    name: str
    inferred_type: str
    nullable: str
    null_count: int | None = None
    sample_values: list[str] | None = None

    model_config = {"from_attributes": True}


class DatasetResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    row_count: int | None
    created_at: datetime
    columns: list[ColumnSchema] = []

    model_config = {"from_attributes": True}


class QueryRequest(BaseModel):
    dataset_id: int
    question: str


class QueryResponse(BaseModel):
    dataset_id: int
    question: str
    sql: str
    summary: str
    rows: list[dict]
class DatasetListItem(BaseModel):
    id: int
    filename: str
    original_filename: str
    row_count: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
