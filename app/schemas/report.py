import uuid
from datetime import date, datetime
from typing import Optional, Literal, Any

from pydantic import BaseModel, Field, field_validator, model_validator


class SalesReportCreateRequest(BaseModel):
    date_from: date
    date_to: date
    format: Literal["xlsx"] = "xlsx"

    @model_validator(mode="after")
    def check_dates(self):
        if self.date_from > self.date_to:
            raise ValueError("date_from must be <= date_to")
        return self


class ReportTaskOut(BaseModel):
    id: uuid.UUID
    title: str
    report_type: str
    status: str
    params: dict[str, Any] = Field(default_factory=dict)
    file_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ReportCreatedOut(BaseModel):
    id: uuid.UUID
    status: str
