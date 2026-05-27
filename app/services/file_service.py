import os
import uuid

from app.config import settings


class FileService:
    def __init__(self, base_dir: str = settings.reports_dir):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def path_for_report(self, report_id: uuid.UUID, ext: str = "xlsx") -> str:
        return os.path.join(self.base_dir, f"report_{report_id}.{ext}")

    def exists(self, path: str) -> bool:
        return bool(path) and os.path.isfile(path)
