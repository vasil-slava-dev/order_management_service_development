from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List
import uuid

from core.database import get_db
from core.security import get_current_user
from core.redis_client import redis_client
from core.rabbitmq import rabbitmq_client
from schemas.orders import OrderCreate, OrderUpdate, OrderResponse, OrderListResponse
from services.order_service import OrderService
from models.models import User, OrderStatus
from fastapi_limiter.depends import RateLimiter

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RateLimiter(times=10, seconds=60))]
)
async def create_order(
    order_data: OrderCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order_service = OrderService(db, redis_client)

    try:
        # Создаем заказ
        order = order_service.create_order(
            user_id=current_user.id,
            items=order_data.items,
            total_price=order_data.total_price
        )

        # Публикуем событие в RabbitMQ
        await rabbitmq_client.publish_event(
            event_type="order_created",
            data={
                "order_id": str(order.id),
                "user_id": current_user.id,
                "total_price": order_data.total_price
            }
        )

        return order
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    rate_limiter: RateLimiter = Depends(RateLimiter(times=30, seconds=60))
):
    order_service = OrderService(db, redis_client)

    try:
        # Пытаемся получить из кэша
        cache_key = f"order:{order_id}"
        cached_order = redis_client.get(cache_key)

        if cached_order:
            return cached_order

        # Получаем из БД
        order = order_service.get_order(uuid.UUID(order_id))

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )

        # Проверяем права доступа
        if order.user_id != current_user.id and current_user.id != 1:  # 1 = admin
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )

        # Сохраняем в кэш
        order_data = OrderResponse.from_orm(order).dict()
        redis_client.set(cache_key, order_data)

        return order
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: str,
    update_data: OrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    order_service = OrderService(db, redis_client)

    try:
        # Обновляем заказ
        order = order_service.update_order_status(
            order_id=uuid.UUID(order_id),
            status=update_data.status,
            user_id=current_user.id
        )

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found"
            )

        # Обновляем кэш
        cache_key = f"order:{order_id}"
        order_data = OrderResponse.from_orm(order).dict()
        redis_client.set(cache_key, order_data)

        # Публикуем событие обновления
        await rabbitmq_client.publish_event(
            event_type="order_updated",
            data={
                "order_id": order_id,
                "status": update_data.status,
                "updated_by": current_user.id
            }
        )

        return order
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )


@router.get("/user/{user_id}", response_model=List[OrderListResponse])
async def get_user_orders(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Проверяем права доступа
    if user_id != current_user.id and current_user.id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    order_service = OrderService(db, redis_client)
    orders = order_service.get_user_orders(user_id)

    return orders
