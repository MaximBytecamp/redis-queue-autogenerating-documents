from pydantic import BaseModel


class SeedResultOut(BaseModel):
    categories: int
    products: int
    orders: int
    order_items: int
    message: str = "Seed data created successfully"
