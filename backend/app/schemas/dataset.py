from pydantic import BaseModel, ConfigDict, Field


class DatasetResponse(BaseModel):
    id: int
    filename: str
    row_count: int
    schema: list[dict]


class QueryRequest(BaseModel):
    dataset_id: int
    question: str


class AnomalyDetail(BaseModel):
    type: str
    column: str | None = None
    message: str
    affected_rows: int


class QueryResponse(BaseModel):
    dataset_id: int
    question: str
    sql: str
    summary: str
    rows: list[dict]
    anomaly_count: int = 0
    flagged_columns: list[str] = Field(default_factory=list)
    anomaly_summary: str = ""
    anomaly_details: list[AnomalyDetail] = Field(default_factory=list)


class ExpectedSchemaColumn(BaseModel):
    """One column in the user's expected dataset contract."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, description="Exact column header as it should appear in the file.")
    dtype: str | None = Field(
        default=None,
        description='Optional pandas-style type (e.g. "int64", "float64", "object"); compared loosely to the ingest dtype.',
    )
    nullable: bool | None = Field(
        default=None,
        description="If set, compared to ingest nullability (inferred whether any sampled values were null).",
    )


class SchemaValidateRequest(BaseModel):
    expected_schema: list[ExpectedSchemaColumn] = Field(
        ...,
        min_length=1,
        description="Ordered list of expected columns — name set must match uploaded headers for alignment.",
    )


class DtypeMismatchItem(BaseModel):
    column_name: str
    expected_dtype: str
    uploaded_dtype: str
    expected_normalized: str
    uploaded_normalized: str


class NullableMismatchItem(BaseModel):
    column_name: str
    expected_nullable: bool
    uploaded_nullable: bool


class SchemaValidateResponse(BaseModel):
    aligned: bool
    dataset_id: int
    dataset_filename: str
    expected_column_count: int
    uploaded_column_count: int
    duplicate_expected_names: list[str]
    missing_columns: list[str]
    extra_columns: list[str]
    dtype_mismatches: list[DtypeMismatchItem]
    nullable_mismatches: list[NullableMismatchItem]
    messages: list[str]
