import json
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dataset_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    sql_generated: Mapped[str] = mapped_column(Text, nullable=False)
    critique_triggered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sql_revised: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    critique_issues: Mapped[str] = mapped_column(Text, nullable=False, default="")
    row_count_returned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    anomaly_json: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    dataset = relationship("Dataset", lazy="joined")

    @property
    def status(self) -> str:
        if not self.critique_triggered:
            return "Completed"
        if self.sql_revised:
            return "Critique: SQL Revised"
        return "Critique: No Change"

    @property
    def dataset_filename(self) -> Optional[str]:
        return self.dataset.filename if self.dataset is not None else None

    @property
    def _anomaly_data(self) -> dict[str, Any]:
        if not self.anomaly_json:
            return {}
        try:
            return json.loads(self.anomaly_json)
        except (json.JSONDecodeError, TypeError):
            return {}

    @property
    def anomaly_count(self) -> int:
        return self._anomaly_data.get("anomaly_count", 0)

    @property
    def anomaly_summary(self) -> str:
        return self._anomaly_data.get("anomaly_summary", "")

    @property
    def flagged_columns(self) -> list[str]:
        return self._anomaly_data.get("flagged_columns", [])

    @property
    def anomaly_details(self) -> list[dict[str, Any]]:
        return self._anomaly_data.get("anomaly_details", [])

    def __repr__(self) -> str:
        return f"<AuditLog id={self.id} user_id={self.user_id} dataset_id={self.dataset_id}>"
