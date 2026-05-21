import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Enum, JSON, Text
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class ReportStatus(str, enum.Enum):
    queued = "queued"
    processing = "processing"
    done = "done"
    failed = "failed"


class ReportType(str, enum.Enum):
    sales = "sales"


class ReportTask(Base):
    __tablename__ = "report_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    report_type = Column(Enum(ReportType), nullable=False, default=ReportType.sales)
    status = Column(Enum(ReportStatus), nullable=False, default=ReportStatus.queued, index=True)
    params = Column(JSON, nullable=False, default=dict)
    file_path = Column(String(512), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now())
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
