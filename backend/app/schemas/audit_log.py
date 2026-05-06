from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AnomalyDetailItem(BaseModel):
    type: str
    column: str | None = None
    message: str
    affected_rows: int
    example_values: list[Any] = Field(default_factory=list)


class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    dataset_id: int
    dataset_filename: str | None = None
    question: str
    sql_generated: str
    summary: str
    status: str
    critique_triggered: bool
    sql_revised: bool
    critique_issues: str
    row_count_returned: int
    created_at: datetime
    anomaly_count: int = 0
    anomaly_summary: str = ""
    flagged_columns: list[str] = Field(default_factory=list)
    anomaly_details: list[AnomalyDetailItem] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
