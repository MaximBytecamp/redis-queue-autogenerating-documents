from datetime import date

from sqlalchemy.orm import Session

from app.models.report import ReportTask, ReportType
from app.repositories.report_repository import ReportRepository
from app.services.queue_service import QueueService


class ReportService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ReportRepository(db)
        self.queue = QueueService()

    def create_sales_report(self, date_from: date, date_to: date, fmt: str) -> ReportTask:
        params = {
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "format": fmt,
        }
        title = f"Sales report {date_from.isoformat()} — {date_to.isoformat()}"
        task = self.repo.create(title=title, report_type=ReportType.sales, params=params)
        self.queue.enqueue(
            report_id=task.id,
            report_type=ReportType.sales.value,
            params=params,
            attempt=1,
        )
        return task
