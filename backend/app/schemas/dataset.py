from pydantic import BaseModel


class DatasetResponse(BaseModel):
    id: int
    filename: str
    row_count: int
    schema: list[dict]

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
