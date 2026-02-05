import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import List, Dict, Any

from sqlalchemy import (
    Column, Integer, String, DateTime,
    Float, JSON, Enum, ForeignKey, Boolean
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class OrderStatus(PyEnum):
    """Статусы заказа"""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELED = "CANCELED"
    REFUNDED = "REFUNDED"


class UserRole(PyEnum):
    """Роли пользователей"""
    CUSTOMER = "CUSTOMER"
    MANAGER = "MANAGER"
    ADMIN = "ADMIN"


class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(Enum(UserRole), default=UserRole.CUSTOMER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)

    # Связи
    orders = relationship("Order", back_populates="user")


class Order(Base):
    """Модель заказа"""
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Integer, ForeignKey("users.id"),
                     nullable=False, index=True)
    order_number = Column(String(50), unique=True, index=True)

    # Информация о заказе
    items = Column(JSON, nullable=False)  # Список товаров
    total_price = Column(Float, nullable=False)
    discount_amount = Column(Float, default=0.0)
    final_price = Column(Float, nullable=False)

    # Статус заказа
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING, index=True)

    # Информация о доставке
    shipping_address = Column(JSON)  # Адрес доставки
    shipping_method = Column(String(100))
    shipping_cost = Column(Float, default=0.0)

    # Информация об оплате
    payment_method = Column(String(100))
    payment_status = Column(String(50), default="pending")
    transaction_id = Column(String(100))

    # Даты
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)
    paid_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    canceled_at = Column(DateTime, nullable=True)

    # Связи
    user = relationship("User", back_populates="orders")
    activities = relationship(
        "OrderActivity", back_populates="order", cascade="all, delete-orphan")


class OrderActivity(Base):
    """Модель активности по заказу (логирование изменений)"""
    __tablename__ = "order_activities"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(UUID(as_uuid=True), ForeignKey(
        "orders.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # order_created, status_changed и т.д.
    activity_type = Column(String(100), nullable=False)
    description = Column(String(500))
    metadata = Column(JSON)  # Дополнительные данные

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Связи
    order = relationship("Order", back_populates="activities")
    user = relationship("User")


class Product(Base):
    """Модель товара (опционально, для расширения)"""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(100), unique=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(1000))
    price = Column(Float, nullable=False)
    discount_price = Column(Float, nullable=True)
    stock_quantity = Column(Integer, default=0)
    category = Column(String(100))
    image_url = Column(String(500))
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)


class AuditLog(Base):
    """Модель для аудита действий пользователей"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    # create, update, delete, login
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100))  # order, user, product
    entity_id = Column(String(100))  # ID сущности
    details = Column(JSON)
    ip_address = Column(String(50))
    user_agent = Column(String(500))

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Связь
    user = relationship("User")
