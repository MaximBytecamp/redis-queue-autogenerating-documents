import json
import uuid
from typing import Optional

from app.config import settings
from app.redis_client import redis_client


class QueueService:
    def __init__(self, queue_key: str = settings.redis_queue_key):
        self.queue_key = queue_key
        self.client = redis_client

    def enqueue(self, report_id: uuid.UUID, report_type: str, params: dict, attempt: int = 1) -> None:
        payload = {
            "report_id": str(report_id),
            "report_type": report_type,
            "params": params,
            "attempt": attempt,
        }
        self.client.rpush(self.queue_key, json.dumps(payload))

    def pop_blocking(self, timeout: int = 5) -> Optional[dict]:
        result = self.client.blpop(self.queue_key, timeout=timeout)
        if result is None:
            return None
        _, raw = result
        return json.loads(raw)
