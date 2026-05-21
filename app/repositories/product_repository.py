from sqlalchemy.orm import Session, joinedload

from app.models.product import Product, ProductCategory


class ProductRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self) -> list[Product]:
        return self.db.query(Product).options(joinedload(Product.category)).all()

    def list_categories(self) -> list[ProductCategory]:
        return self.db.query(ProductCategory).all()
