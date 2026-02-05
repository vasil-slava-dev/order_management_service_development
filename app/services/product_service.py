from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
import logging

from models.models import Product
from schemas.products import ProductCreate, ProductUpdate
from services.base_service import BaseService

logger = logging.getLogger(__name__)


class ProductService(BaseService[Product, ProductCreate, ProductUpdate]):
    def __init__(self, db: Session):
        super().__init__(Product, db)

    def get_by_sku(self, sku: str) -> Optional[Product]:
        return self.db.query(Product).filter(Product.sku == sku).first()

    def search_products(
        self,
        search: Optional[str] = None,
        category: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock: Optional[bool] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Product], int]:
        query = self.db.query(Product)

        # Фильтры
        if search:
            query = query.filter(
                or_(
                    Product.name.ilike(f"%{search}%"),
                    Product.description.ilike(f"%{search}%"),
                    Product.sku.ilike(f"%{search}%")
                )
            )

        if category:
            query = query.filter(Product.category == category)

        if min_price:
            query = query.filter(Product.price >= min_price)

        if max_price:
            query = query.filter(Product.price <= max_price)

        if in_stock is not None:
            if in_stock:
                query = query.filter(Product.stock_quantity > 0)
            else:
                query = query.filter(Product.stock_quantity <= 0)

        if is_active is not None:
            query = query.filter(Product.is_active == is_active)

        # Сортировка
        sort_column = getattr(Product, sort_by, Product.created_at)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Пагинация
        total = query.count()
        products = query.offset(skip).limit(limit).all()

        return products, total

    def update_stock(
        self,
        product_id: int,
        quantity_change: int,
        action: str = "sale"  # "sale", "restock", "adjustment"
    ) -> Optional[Product]:
        product = self.get(product_id)
        if not product:
            return None

        new_quantity = product.stock_quantity + quantity_change

        if new_quantity < 0:
            raise ValueError(
                f"Insufficient stock. Current: {product.stock_quantity}, requested: {abs(quantity_change)}")

        product.stock_quantity = new_quantity

        # Если товар закончился, можно отключить
        if new_quantity == 0 and action == "sale":
            product.is_active = False

        self.db.commit()
        self.db.refresh(product)

        logger.info(
            f"Product {product_id} stock updated: {action}, change: {quantity_change}, new: {new_quantity}")

        return product

    def get_categories(self) -> List[str]:
        """Получение уникальных категорий товаров"""
        categories = (
            self.db.query(Product.category)
            .filter(Product.category.isnot(None))
            .distinct()
            .all()
        )

        return [cat[0] for cat in categories if cat[0]]

    def get_products_by_ids(self, product_ids: List[int]) -> List[Product]:
        """Получение товаров по списку ID"""
        return self.db.query(Product).filter(Product.id.in_(product_ids)).all()

    def validate_order_items(self, items: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        """Валидация товаров в заказе"""
        errors = []
        product_ids = [item['product_id'] for item in items]

        products = self.get_products_by_ids(product_ids)
        product_map = {p.id: p for p in products}

        for item in items:
            product_id = item['product_id']
            quantity = item['quantity']

            if product_id not in product_map:
                errors.append(f"Product {product_id} not found")
                continue

            product = product_map[product_id]

            if not product.is_active:
                errors.append(f"Product {product.name} is not active")

            if quantity > product.stock_quantity:
                errors.append(
                    f"Insufficient stock for {product.name}. Available: {product.stock_quantity}, requested: {quantity}")

        return len(errors) == 0, errors
