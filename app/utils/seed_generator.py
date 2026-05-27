import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product, ProductCategory


CATEGORIES = [
    ("Электроника", [
        ("Смартфон Aurora 12", "29990"),
        ("Ноутбук Nimbus Pro 14", "89990"),
        ("Наушники EchoBuds", "5990"),
        ("Планшет Lumio Tab", "34990"),
        ("Умные часы PulseOne", "12990"),
        ("Монитор Vivid 27", "24990"),
    ]),
    ("Дом и кухня", [
        ("Кофемашина BrewMaster", "39990"),
        ("Чайник электрический Tessa", "2990"),
        ("Блендер MixPro", "4990"),
        ("Тостер CrispOne", "3490"),
        ("Микроволновка WaveX", "8990"),
        ("Робот-пылесос CleanBot", "27990"),
    ]),
    ("Книги", [
        ("Чистый код", "1490"),
        ("Кодеры за работой", "1290"),
        ("Алгоритмы. Построение и анализ", "2990"),
        ("Гибкая разработка ПО", "1190"),
        ("Совершенный код", "1990"),
        ("DDD. Структуризация сложных систем", "2490"),
    ]),
    ("Спорт", [
        ("Гантели разборные 20кг", "4990"),
        ("Коврик для йоги Asana", "1490"),
        ("Велосипед городской Urbano", "29990"),
        ("Кроссовки беговые Stride", "6990"),
        ("Фитнес-резинки Flex", "990"),
        ("Скакалка Pro Skip", "590"),
    ]),
    ("Одежда", [
        ("Футболка хлопковая Basic", "990"),
        ("Джинсы прямые Denim Co", "3490"),
        ("Куртка демисезонная Aero", "8990"),
        ("Кроссовки Street Pulse", "5990"),
        ("Худи оверсайз Cozy", "3990"),
        ("Шапка вязаная Wool One", "1290"),
    ]),
]

CUSTOMERS = [
    "Иван Иванов", "Анна Смирнова", "Пётр Петров", "Мария Кузнецова",
    "Алексей Соколов", "Ольга Попова", "Дмитрий Лебедев", "Екатерина Орлова",
    "Никита Морозов", "Светлана Васильева", "Артём Новиков", "Юлия Фёдорова",
    "Сергей Михайлов", "Наталья Семёнова", "Владимир Зайцев",
]

STATUS_DISTRIBUTION = [
    (OrderStatus.completed, 0.45),
    (OrderStatus.paid, 0.25),
    (OrderStatus.created, 0.15),
    (OrderStatus.cancelled, 0.15),
]


def _weighted_status() -> OrderStatus:
    r = random.random()
    cumulative = 0.0
    for status, weight in STATUS_DISTRIBUTION:
        cumulative += weight
        if r <= cumulative:
            return status
    return OrderStatus.created


def reset_demo_data(db: Session) -> None:
    db.query(OrderItem).delete()
    db.query(Order).delete()
    db.query(Product).delete()
    db.query(ProductCategory).delete()
    db.commit()


def seed_demo_data(db: Session, orders_count: int = 30) -> dict:
    # Создаём категории и товары только если их ещё нет
    existing_categories = {c.name: c for c in db.query(ProductCategory).all()}
    existing_products = {p.name: p for p in db.query(Product).all()}

    categories: list[ProductCategory] = []
    products: list[Product] = []

    for cat_name, items in CATEGORIES:
        if cat_name in existing_categories:
            category = existing_categories[cat_name]
        else:
            category = ProductCategory(name=cat_name)
            db.add(category)
            db.flush()
        categories.append(category)

        for product_name, price in items:
            if product_name in existing_products:
                products.append(existing_products[product_name])
            else:
                product = Product(
                    name=product_name,
                    category_id=category.id,
                    price=Decimal(price),
                )
                db.add(product)
                db.flush()
                products.append(product)

    db.flush()

    today = datetime.utcnow()
    earliest = today - timedelta(days=90)
    span_days = (today - earliest).days

    total_items = 0
    for _ in range(orders_count):
        order_dt = earliest + timedelta(
            days=random.randint(0, span_days),
            hours=random.randint(8, 22),
            minutes=random.randint(0, 59),
        )
        order = Order(
            customer_name=random.choice(CUSTOMERS),
            status=_weighted_status(),
            created_at=order_dt,
        )
        db.add(order)
        db.flush()

        items_count = random.randint(1, 5)
        chosen = random.sample(products, k=items_count)
        for product in chosen:
            qty = random.randint(1, 4)
            item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=qty,
                price_at_moment=product.price,
            )
            db.add(item)
            total_items += 1

    db.commit()

    return {
        "categories": len(categories),
        "products": len(products),
        "orders": orders_count,
        "order_items": total_items,
    }
