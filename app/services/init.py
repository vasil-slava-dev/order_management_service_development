from sqlalchemy.orm import Session

from .user_service import UserService
from .order_service import OrderService
from .product_service import ProductService
from .notification_service import NotificationService
from .event_service import event_service


class ServiceFactory:
    def __init__(self, db: Session, redis_client):
        self.db = db
        self.redis_client = redis_client

    @property
    def user_service(self) -> UserService:
        return UserService(self.db)

    @property
    def order_service(self) -> OrderService:
        return OrderService(self.db, self.redis_client)

    @property
    def product_service(self) -> ProductService:
        return ProductService(self.db)

    @property
    def notification_service(self) -> NotificationService:
        return NotificationService()

    @property
    def event_service(self):
        return event_service

# Создаем функцию для получения фабрики


def get_service_factory(db: Session, redis_client):
    return ServiceFactory(db, redis_client)
