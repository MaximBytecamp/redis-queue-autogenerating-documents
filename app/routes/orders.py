from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.order import Order, OrderItem

router = APIRouter(tags=["orders"])


class OrderPreview(BaseModel):
    id: int
    customer_name: str
    status: str
    created_at: str
    items_count: int

    class Config:
        from_attributes = True


@router.get("/orders/preview", response_model=list[OrderPreview])
def orders_preview(limit: int = 20, db: Session = Depends(get_db)):
    rows = (
        db.query(
            Order.id,
            Order.customer_name,
            Order.status,
            Order.created_at,
            func.count(OrderItem.id).label("items_count"),
        )
        .outerjoin(OrderItem, OrderItem.order_id == Order.id)
        .group_by(Order.id)
        .order_by(Order.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        OrderPreview(
            id=r.id,
            customer_name=r.customer_name,
            status=r.status.value if hasattr(r.status, "value") else str(r.status),
            created_at=r.created_at.isoformat(),
            items_count=r.items_count,
        )
        for r in rows
    ]
