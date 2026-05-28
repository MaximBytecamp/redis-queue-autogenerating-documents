import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.database import engine, init_db
from app.routes import reports, seed, stats, orders

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger("app")


def wait_for_db(max_attempts: int = 30, delay: float = 1.0) -> None:
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database is ready")
            return
        except OperationalError:
            logger.info("Database is not ready yet (attempt %s/%s)", attempt, max_attempts)
            time.sleep(delay)
    raise RuntimeError("Database is not reachable")


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_db()
    init_db()
    logger.info("Application started")
    yield


app = FastAPI(title="Sales Reports Service", version="1.0.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    return FileResponse("/app/static/index.html")


app.include_router(reports.router)
app.include_router(seed.router)
app.include_router(stats.router)
app.include_router(orders.router)
app.mount("/static", StaticFiles(directory="/app/static"), name="static")
