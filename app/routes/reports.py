import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.report import ReportStatus
from app.repositories.report_repository import ReportRepository
from app.schemas.report import (
    ReportCreatedOut,
    ReportTaskOut,
    SalesReportCreateRequest,
)
from app.services.file_service import FileService
from app.services.report_service import ReportService


router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/sales", response_model=ReportCreatedOut, status_code=status.HTTP_201_CREATED)
def create_sales_report(payload: SalesReportCreateRequest, db: Session = Depends(get_db)):
    service = ReportService(db)
    task = service.create_sales_report(payload.date_from, payload.date_to, payload.format)
    return ReportCreatedOut(id=task.id, status=task.status.value)


@router.get("", response_model=list[ReportTaskOut])
def list_reports(db: Session = Depends(get_db)):
    return ReportRepository(db).list_all()


@router.get("/{report_id}", response_model=ReportTaskOut)
def get_report(report_id: uuid.UUID, db: Session = Depends(get_db)):
    task = ReportRepository(db).get(report_id)
    if not task:
        raise HTTPException(status_code=404, detail="Report not found")
    return task


@router.get("/{report_id}/download")
def download_report(report_id: uuid.UUID, db: Session = Depends(get_db)):
    task = ReportRepository(db).get(report_id)
    if not task:
        raise HTTPException(status_code=404, detail="Report not found")
    if task.status != ReportStatus.done:
        raise HTTPException(status_code=409, detail=f"Report is not ready, status={task.status.value}")

    file_service = FileService()
    if not task.file_path or not file_service.exists(task.file_path):
        raise HTTPException(status_code=404, detail="Report file is missing")

    filename = f"{task.title}.xlsx".replace(" ", "_")
    return FileResponse(
        path=task.file_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )
