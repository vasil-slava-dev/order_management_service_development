from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from datetime import datetime, timedelta
import uuid
import logging
from decimal import Decimal

from models.models import Order, OrderStatus, OrderActivity, User
from schemas.orders import (
    OrderCreate, OrderUpdate, OrderStatusUpdate,
    OrderItemCreate, ShippingAddress
)
from services.base_service import BaseService
from models.utils import generate_order_number, calculate_order_totals, validate_order_status_transition

logger = logging.getLogger(__name__)


class OrderService(BaseService[Order, OrderCreate, OrderUpdate]):
    def __init__(self, db: Session, redis_client):
        super().__init__(Order, db)
        self.redis_client = redis_client

    def create_order(self, user_id: int, order_data: OrderCreate) -> Order:
        # Генерируем номер заказа
        order_number = generate_order_number(user_id)

        # Рассчитываем суммы
        items_data = [item.dict() for item in order_data.items]
        totals = calculate_order_totals(items_data)

        # Создаем заказ
        db_order = Order(
            id=uuid.uuid4(),
            user_id=user_id,
            order_number=order_number,
            items=[item.dict() for item in order_data.items],
            shipping_address=order_data.shipping_address.dict(),
            shipping_method=order_data.shipping_method,
            payment_method=order_data.payment_method,
            note=order_data.note,
            total_price=totals['total_price'],
            discount_amount=totals['discount_amount'],
            final_price=totals['final_price'],
            status=OrderStatus.PENDING,
            shipping_cost=0.0,  # Можно добавить логику расчета стоимости доставки
            payment_status="pending"
        )

        self.db.add(db_order)
        self.db.commit()
        self.db.refresh(db_order)

        # Создаем запись активности
        self.create_order_activity(
            order_id=db_order.id,
            user_id=user_id,
            activity_type="order_created",
            description=f"Заказ #{order_number} создан",
            metadata={
                "items_count": len(order_data.items),
                "total_price": totals['total_price'],
                "final_price": totals['final_price']
            }
        )

        logger.info(f"Order created: {db_order.id} for user {user_id}")

        return db_order

    def update_order_status(
        self,
        order_id: uuid.UUID,
        status_update: OrderStatusUpdate,
        user_id: Optional[int] = None
    ) -> Optional[Order]:
        order = self.get(order_id)
        if not order:
            return None

        # Валидируем переход статуса
        if not validate_order_status_transition(order.status.value, status_update.status.value):
            raise ValueError(
                f"Invalid status transition from {order.status} to {status_update.status}")

        old_status = order.status
        order.status = status_update.status

        # Обновляем соответствующие даты
        now = datetime.utcnow()
        if status_update.status == OrderStatus.PAID:
            order.paid_at = now
            order.payment_status = "paid"
        elif status_update.status == OrderStatus.SHIPPED:
            order.shipped_at = now
        elif status_update.status == OrderStatus.DELIVERED:
            order.delivered_at = now
        elif status_update.status == OrderStatus.CANCELED:
            order.canceled_at = now

        order.updated_at = now

        self.db.commit()
        self.db.refresh(order)

        # Создаем запись активности
        self.create_order_activity(
            order_id=order_id,
            user_id=user_id,
            activity_type="status_changed",
            description=f"Статус заказа изменен с {old_status} на {status_update.status}",
            metadata={
                "old_status": old_status.value,
                "new_status": status_update.status.value,
                "note": status_update.note
            }
        )

        # Обновляем кэш
        self.update_order_cache(order)

        logger.info(
            f"Order {order_id} status updated: {old_status} -> {status_update.status}")

        return order

    def get_user_orders(
        self,
        user_id: int,
        status: Optional[List[str]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Order], int]:
        query = self.db.query(Order).filter(Order.user_id == user_id)

        # Фильтры
        if status:
            query = query.filter(Order.status.in_(status))

        if date_from:
            query = query.filter(Order.created_at >= date_from)

        if date_to:
            query = query.filter(Order.created_at <= date_to)

        # Сортировка
        sort_column = getattr(Order, sort_by, Order.created_at)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Пагинация
        total = query.count()
        orders = query.offset(skip).limit(limit).all()

        return orders, total

    def search_orders(
        self,
        filters: Dict[str, Any],
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Tuple[List[Order], int]:
        query = self.db.query(Order)

        # Применяем фильтры
        if filters.get("order_number"):
            query = query.filter(Order.order_number.ilike(
                f"%{filters['order_number']}%"))

        if filters.get("user_id"):
            query = query.filter(Order.user_id == filters["user_id"])

        if filters.get("status"):
            query = query.filter(Order.status.in_(filters["status"]))

        if filters.get("min_price"):
            query = query.filter(Order.final_price >= filters["min_price"])

        if filters.get("max_price"):
            query = query.filter(Order.final_price <= filters["max_price"])

        if filters.get("date_from"):
            query = query.filter(Order.created_at >= filters["date_from"])

        if filters.get("date_to"):
            query = query.filter(Order.created_at <= filters["date_to"])

        # Сортировка
        sort_column = getattr(Order, sort_by, Order.created_at)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Пагинация
        total = query.count()
        orders = query.offset(skip).limit(limit).all()

        return orders, total

    def get_order_with_cache(self, order_id: uuid.UUID) -> Optional[Dict[str, Any]]:
        # Пытаемся получить из кэша
        cache_key = f"order:{order_id}"
        cached_order = self.redis_client.get(cache_key)

        if cached_order:
            logger.debug(f"Order {order_id} retrieved from cache")
            return cached_order

        # Получаем из БД
        order = self.get(order_id)
        if not order:
            return None

        # Сериализуем и сохраняем в кэш
        order_data = self.serialize_order(order)
        self.redis_client.set(cache_key, order_data, ttl=300)  # 5 минут

        return order_data

    def update_order_cache(self, order: Order):
        cache_key = f"order:{order.id}"
        order_data = self.serialize_order(order)
        self.redis_client.set(cache_key, order_data, ttl=300)

    def invalidate_order_cache(self, order_id: uuid.UUID):
        cache_key = f"order:{order_id}"
        self.redis_client.delete(cache_key)

    def create_order_activity(
        self,
        order_id: uuid.UUID,
        user_id: Optional[int],
        activity_type: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        activity = OrderActivity(
            order_id=order_id,
            user_id=user_id,
            activity_type=activity_type,
            description=description,
            metadata=metadata or {}
        )

        self.db.add(activity)
        self.db.commit()

    def get_order_activities(
        self,
        order_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[OrderActivity]:
        return (
            self.db.query(OrderActivity)
            .filter(OrderActivity.order_id == order_id)
            .order_by(OrderActivity.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def calculate_order_statistics(
        self,
        user_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        query = self.db.query(Order)

        if user_id:
            query = query.filter(Order.user_id == user_id)

        if date_from:
            query = query.filter(Order.created_at >= date_from)

        if date_to:
            query = query.filter(Order.created_at <= date_to)

        # Общая статистика
        total_orders = query.count()

        # Статистика по статусам
        status_counts = {}
        for status in OrderStatus:
            count = query.filter(Order.status == status).count()
            status_counts[status.value] = count

        # Выручка
        revenue_query = query.filter(Order.status.in_(
            [OrderStatus.PAID, OrderStatus.DELIVERED]))
        total_revenue = sum(order.final_price for order in revenue_query.all())

        # Средний чек
        completed_orders = query.filter(
            Order.status == OrderStatus.DELIVERED).count()
        average_order_value = total_revenue / \
            completed_orders if completed_orders > 0 else 0

        # Статистика по дням (последние 30 дней)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        daily_stats = {}

        daily_query = (
            self.db.query(
                Order.created_at.cast('date').label('date'),
                self.db.func.count(Order.id).label('count'),
                self.db.func.sum(Order.final_price).label('revenue')
            )
            .filter(Order.created_at >= thirty_days_ago)
            .group_by(Order.created_at.cast('date'))
            .order_by('date')
            .all()
        )

        for stat in daily_query:
            daily_stats[stat.date.strftime('%Y-%m-%d')] = {
                'count': stat.count,
                'revenue': float(stat.revenue) if stat.revenue else 0.0
            }

        return {
            'total_orders': total_orders,
            'total_revenue': float(total_revenue),
            'average_order_value': float(average_order_value),
            'status_counts': status_counts,
            'daily_stats': daily_stats,
            'pending_orders': status_counts.get('PENDING', 0),
            'completed_orders': status_counts.get('DELIVERED', 0)
        }

    def serialize_order(self, order: Order) -> Dict[str, Any]:
        """Сериализация заказа для кэша"""
        return {
            'id': str(order.id),
            'order_number': order.order_number,
            'user_id': order.user_id,
            'items': order.items,
            'items_count': len(order.items),
            'total_price': float(order.total_price),
            'discount_amount': float(order.discount_amount),
            'final_price': float(order.final_price),
            'status': order.status.value,
            'shipping_address': order.shipping_address,
            'shipping_method': order.shipping_method,
            'shipping_cost': float(order.shipping_cost),
            'payment_method': order.payment_method,
            'payment_status': order.payment_status,
            'created_at': order.created_at.isoformat(),
            'updated_at': order.updated_at.isoformat(),
            'paid_at': order.paid_at.isoformat() if order.paid_at else None,
            'shipped_at': order.shipped_at.isoformat() if order.shipped_at else None,
            'delivered_at': order.delivered_at.isoformat() if order.delivered_at else None
        }
