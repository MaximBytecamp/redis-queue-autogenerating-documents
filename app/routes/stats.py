from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product, ProductCategory

router = APIRouter(tags=["stats"])


class DataStats(BaseModel):
    orders_total: int
    orders_completed: int
    orders_paid: int
    orders_cancelled: int
    orders_created: int
    products_total: int
    categories_total: int
    order_items_total: int
    date_min: Optional[str]
    date_max: Optional[str]


@router.get("/stats", response_model=DataStats)
def get_stats(db: Session = Depends(get_db)):
    orders_total = db.query(func.count(Order.id)).scalar() or 0

    status_counts = (
        db.query(Order.status, func.count(Order.id))
        .group_by(Order.status)
        .all()
    )
    by_status = {s.value if hasattr(s, "value") else str(s): c for s, c in status_counts}

    date_row = db.query(
        func.min(Order.created_at),
        func.max(Order.created_at),
    ).first()

    date_min = date_row[0].strftime("%Y-%m-%d") if date_row and date_row[0] else None
    date_max = date_row[1].strftime("%Y-%m-%d") if date_row and date_row[1] else None

    products_total = db.query(func.count(Product.id)).scalar() or 0
    categories_total = db.query(func.count(ProductCategory.id)).scalar() or 0
    order_items_total = db.query(func.count(OrderItem.id)).scalar() or 0

    return DataStats(
        orders_total=orders_total,
        orders_completed=by_status.get("completed", 0),
        orders_paid=by_status.get("paid", 0),
        orders_cancelled=by_status.get("cancelled", 0),
        orders_created=by_status.get("created", 0),
        products_total=products_total,
        categories_total=categories_total,
        order_items_total=order_items_total,
        date_min=date_min,
        date_max=date_max,
    )
