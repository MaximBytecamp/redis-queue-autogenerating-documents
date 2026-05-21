from datetime import datetime, date, time
from typing import Sequence

from sqlalchemy.orm import Session, joinedload

from app.models.order import Order


class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_in_period(self, date_from: date, date_to: date) -> Sequence[Order]:
        start = datetime.combine(date_from, time.min)
        end = datetime.combine(date_to, time.max)
        return (
            self.db.query(Order)
            .options(joinedload(Order.items))
            .filter(Order.created_at >= start, Order.created_at <= end)
            .order_by(Order.created_at.asc())
            .all()
        )
    
    