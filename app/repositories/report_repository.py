import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.report import ReportTask, ReportStatus, ReportType


class ReportRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, title: str, report_type: ReportType, params: dict) -> ReportTask:
        task = ReportTask(
            title=title,
            report_type=report_type,
            status=ReportStatus.queued,
            params=params,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get(self, report_id: uuid.UUID) -> Optional[ReportTask]:
        return self.db.query(ReportTask).filter(ReportTask.id == report_id).first()

    def list_all(self) -> list[ReportTask]:
        return self.db.query(ReportTask).order_by(ReportTask.created_at.desc()).all()

    def mark_processing(self, task: ReportTask) -> ReportTask:
        task.status = ReportStatus.processing
        task.started_at = datetime.now()
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_done(self, task: ReportTask, file_path: str) -> ReportTask:
        task.status = ReportStatus.done
        task.file_path = file_path
        task.finished_at = datetime.now()
        task.error_message = None
        self.db.commit()
        self.db.refresh(task)
        return task

    def mark_failed(self, task: ReportTask, error: str) -> ReportTask:
        task.status = ReportStatus.failed
        task.error_message = error
        task.finished_at = datetime.now()
        self.db.commit()
        self.db.refresh(task)
        return task
