from datetime import datetime

from pydantic import BaseModel, ConfigDict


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
    row_count_returned: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
