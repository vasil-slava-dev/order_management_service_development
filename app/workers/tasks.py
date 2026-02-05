from celery import Celery
import time
from core.config import settings

# Создаем Celery app
celery_app = Celery(
    "order_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)


@celery_app.task(name="process_order_task")
def process_order_task(order_id: str):
    """Фоновая задача обработки заказа"""
    print(f"[Celery] Starting processing of order {order_id}")

    # Имитация обработки заказа
    time.sleep(2)

    print(f"[Celery] Order {order_id} processed successfully")

    # Здесь может быть реальная логика:
    # - Отправка email
    # - Обновление инвентаря
    # - Интеграция с платежной системой

    return {"status": "success", "order_id": order_id}


@celery_app.task(name="send_notification_task")
def send_notification_task(user_id: int, order_id: str, notification_type: str):
    """Задача отправки уведомления"""
    print(
        f"[Celery] Sending {notification_type} notification for order {order_id} to user {user_id}")
    time.sleep(1)
    return {"status": "sent", "user_id": user_id, "order_id": order_id}
