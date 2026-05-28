import logging
import time
import uuid
from datetime import date

from sqlalchemy.exc import OperationalError

from app.config import settings
from app.database import SessionLocal, engine, init_db
from app.models.report import ReportType
from app.repositories.order_repository import OrderRepository
from app.repositories.report_repository import ReportRepository
from app.services.file_service import FileService
from app.services.queue_service import QueueService
from app.services.sales_analytics_service import SalesAnalyticsService
from app.utils.report_generator import generate_sales_xlsx

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s worker — %(message)s")
logger = logging.getLogger("worker")


def _wait_for_db():
    from sqlalchemy import text
    for attempt in range(60):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError:
            time.sleep(1)
    raise RuntimeError("Database unavailable")


def _process_sales(task_id_str: str, params: dict) -> None:
    report_id = uuid.UUID(task_id_str)
    db = SessionLocal()
    try:
        reports = ReportRepository(db)
        task = reports.get(report_id)
        if not task:
            logger.warning("Report %s not found in DB, skipping", report_id)
            return

        reports.mark_processing(task)

        date_from = date.fromisoformat(params["date_from"])
        date_to = date.fromisoformat(params["date_to"])

        orders = OrderRepository(db).list_in_period(date_from, date_to)
        analytics = SalesAnalyticsService().build(
            title=task.title,
            date_from=date_from,
            date_to=date_to,
            orders=orders,
        )

        file_service = FileService()
        output_path = file_service.path_for_report(task.id)
        generate_sales_xlsx(analytics, output_path)

        reports.mark_done(task, output_path)
        logger.info("Report %s done (%d orders) → %s", task.id, len(orders), output_path)
    finally:
        db.close()


def _mark_failed(report_id_str: str, error: str) -> None:
    try:
        rid = uuid.UUID(report_id_str)
    except (ValueError, TypeError):
        return
    db = SessionLocal()
    try:
        reports = ReportRepository(db)
        task = reports.get(rid)
        if task:
            reports.mark_failed(task, error)
    finally:
        db.close()


def run():
    _wait_for_db()
    init_db()
    queue = QueueService()
    logger.info("Worker started, listening queue '%s'", settings.redis_queue_key)

    while True:
        try:
            message = queue.pop_blocking(timeout=settings.worker_block_timeout)
            if message is None:
                continue

            report_id = message.get("report_id")
            report_type = message.get("report_type")
            params = message.get("params") or {}
            attempt = int(message.get("attempt", 1))

            logger.info("Picked task report_id=%s type=%s attempt=%s", report_id, report_type, attempt)

            try:
                if report_type == ReportType.sales.value:
                    _process_sales(report_id, params)
                else:
                    raise ValueError(f"Unknown report_type: {report_type}")
            except Exception as exc:  # noqa: BLE001
                logger.exception("Task %s failed on attempt %s: %s", report_id, attempt, exc)
                if attempt < settings.max_attempts:
                    queue.enqueue(
                        report_id=uuid.UUID(report_id),
                        report_type=report_type,
                        params=params,
                        attempt=attempt + 1,
                    )
                    logger.info("Requeued report %s for attempt %s", report_id, attempt + 1)
                else:
                    _mark_failed(report_id, f"{type(exc).__name__}: {exc}")
                    logger.error("Report %s exhausted retries; marked failed", report_id)
        except KeyboardInterrupt:
            logger.info("Worker stopping")
            break
        except Exception as exc:  # noqa: BLE001
            logger.exception("Worker loop error: %s", exc)
            time.sleep(2)


if __name__ == "__main__":
    run()
