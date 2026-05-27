from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Sequence

from app.models.order import Order, OrderStatus


PAID_STATUSES = {OrderStatus.paid, OrderStatus.completed}


@dataclass
class DailyRow:
    day: date
    orders_count: int = 0
    items_count: int = 0
    revenue: Decimal = Decimal("0")

    @property
    def avg_check(self) -> Decimal:
        return (self.revenue / self.orders_count) if self.orders_count else Decimal("0")


@dataclass
class CategoryRow:
    name: str
    orders: set = field(default_factory=set)
    items_count: int = 0
    revenue: Decimal = Decimal("0")


@dataclass
class ProductRow:
    name: str
    category: str
    quantity: int = 0
    revenue: Decimal = Decimal("0")


@dataclass
class OrderDetailRow:
    order_id: int
    order_date: date
    customer: str
    status: str
    product: str
    category: str
    quantity: int
    unit_price: Decimal
    total: Decimal


@dataclass
class SalesAnalytics:
    title: str
    date_from: date
    date_to: date
    total_orders: int
    paid_orders: int
    cancelled_orders: int
    total_revenue: Decimal
    avg_check: Decimal
    items_sold: int
    top_category: str
    top_product: str
    daily: list[DailyRow]
    categories: list[CategoryRow]
    products: list[ProductRow]
    order_details: list[OrderDetailRow]


class SalesAnalyticsService:
    def build(self, title: str, date_from: date, date_to: date, orders: Sequence[Order]) -> SalesAnalytics:
        total_orders = len(orders)
        paid_orders = sum(1 for o in orders if o.status in PAID_STATUSES)
        cancelled_orders = sum(1 for o in orders if o.status == OrderStatus.cancelled)

        total_revenue = Decimal("0")
        items_sold = 0

        daily_map: dict[date, DailyRow] = {}
        category_map: dict[str, CategoryRow] = {}
        product_map: dict[int, ProductRow] = {}
        order_details: list[OrderDetailRow] = []

        for order in orders:
            day = order.created_at.date()
            daily = daily_map.setdefault(day, DailyRow(day=day))
            daily.orders_count += 1

            order_revenue = Decimal("0")
            counts_in_revenue = order.status in PAID_STATUSES

            for item in order.items:
                product = item.product
                category_name = product.category.name if product.category else "—"
                line_total = Decimal(item.price_at_moment) * item.quantity

                daily.items_count += item.quantity
                items_sold += item.quantity

                cat = category_map.setdefault(category_name, CategoryRow(name=category_name))
                cat.orders.add(order.id)
                cat.items_count += item.quantity

                prod = product_map.setdefault(
                    product.id,
                    ProductRow(name=product.name, category=category_name),
                )
                prod.quantity += item.quantity

                if counts_in_revenue:
                    order_revenue += line_total
                    cat.revenue += line_total
                    prod.revenue += line_total

                order_details.append(OrderDetailRow(
                    order_id=order.id,
                    order_date=day,
                    customer=order.customer_name,
                    status=order.status.value if hasattr(order.status, "value") else str(order.status),
                    product=product.name,
                    category=category_name,
                    quantity=item.quantity,
                    unit_price=Decimal(item.price_at_moment),
                    total=line_total,
                ))

            daily.revenue += order_revenue
            total_revenue += order_revenue

        avg_check = (total_revenue / paid_orders) if paid_orders else Decimal("0")

        categories = sorted(category_map.values(), key=lambda c: c.revenue, reverse=True)
        products = sorted(product_map.values(), key=lambda p: p.quantity, reverse=True)
        daily_rows = sorted(daily_map.values(), key=lambda d: d.day)

        top_category = categories[0].name if categories and categories[0].revenue > 0 else "—"
        top_product = products[0].name if products and products[0].quantity > 0 else "—"

        return SalesAnalytics(
            title=title,
            date_from=date_from,
            date_to=date_to,
            total_orders=total_orders,
            paid_orders=paid_orders,
            cancelled_orders=cancelled_orders,
            total_revenue=total_revenue,
            avg_check=avg_check,
            items_sold=items_sold,
            top_category=top_category,
            top_product=top_product,
            daily=daily_rows,
            categories=categories,
            products=products,
            order_details=order_details,
        )
