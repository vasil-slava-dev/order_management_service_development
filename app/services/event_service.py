import asyncio
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import aio_pika

from schemas.events import OrderEvent, NotificationEvent, AuditEvent
from core.rabbitmq import rabbitmq_client
from services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class EventService:
    def __init__(self):
        self.notification_service = NotificationService()
        self.connection = None
        self.channel = None

    async def connect(self):
        """Подключение к RabbitMQ"""
        if not rabbitmq_client.connection:
            await rabbitmq_client.connect()

        self.connection = rabbitmq_client.connection
        self.channel = rabbitmq_client.channel

    async def publish_order_event(self, event: OrderEvent):
        """Публикация события заказа"""
        try:
            await rabbitmq_client.publish_event(
                event_type=event.event_type,
                data=event.dict()
            )
            logger.info(
                f"Order event published: {event.event_type} for order {event.order_id}")
        except Exception as e:
            logger.error(f"Failed to publish order event: {e}")

    async def publish_notification_event(self, event: NotificationEvent):
        """Публикация события уведомления"""
        try:
            await rabbitmq_client.publish_event(
                event_type="notification",
                data=event.dict()
            )
        except Exception as e:
            logger.error(f"Failed to publish notification event: {e}")

    async def publish_audit_event(self, event: AuditEvent):
        """Публикация события аудита"""
        try:
            await rabbitmq_client.publish_event(
                event_type="audit",
                data=event.dict()
            )
        except Exception as e:
            logger.error(f"Failed to publish audit event: {e}")

    async def process_order_created_event(self, order_data: Dict[str, Any]):
        """Обработка события создания заказа"""
        try:
            # Создаем событие
            event = OrderEvent(
                event_type="order_created",
                order_id=order_data["id"],
                user_id=order_data["user_id"],
                data={
                    "order_number": order_data["order_number"],
                    "total_price": order_data["total_price"],
                    "items_count": len(order_data["items"]),
                    "created_at": datetime.utcnow().isoformat()
                }
            )

            # Публикуем событие
            await self.publish_order_event(event)

            # Отправляем уведомление
            notification = NotificationEvent(
                notification_type="email",
                recipient=order_data.get("user_email", ""),
                subject=f"Подтверждение заказа #{order_data['order_number']}",
                template="order_created",
                data=order_data
            )

            await self.notification_service.send_notification(notification)

            logger.info(
                f"Order created event processed: {order_data['order_number']}")

        except Exception as e:
            logger.error(f"Failed to process order created event: {e}")

    async def process_order_updated_event(self, order_data: Dict[str, Any]):
        """Обработка события обновления заказа"""
        try:
            event = OrderEvent(
                event_type="order_updated",
                order_id=order_data["id"],
                user_id=order_data["user_id"],
                data={
                    "order_number": order_data["order_number"],
                    "old_status": order_data.get("old_status"),
                    "new_status": order_data.get("status"),
                    "updated_at": datetime.utcnow().isoformat()
                }
            )

            await self.publish_order_event(event)

            # Если статус изменился на отправлен, отправляем уведомление
            if order_data.get("status") == "SHIPPED":
                notification = NotificationEvent(
                    notification_type="email",
                    recipient=order_data.get("user_email", ""),
                    subject=f"Ваш заказ #{order_data['order_number']} отправлен",
                    template="order_shipped",
                    data=order_data
                )

                await self.notification_service.send_notification(notification)

            logger.info(
                f"Order updated event processed: {order_data['order_number']}")

        except Exception as e:
            logger.error(f"Failed to process order updated event: {e}")


# Создаем глобальный экземпляр
event_service = EventService()
