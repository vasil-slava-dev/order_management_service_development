import asyncio
import aio_pika
import json
from workers.tasks import process_order_task, send_notification_task
from core.config import settings


async def process_message(message: aio_pika.IncomingMessage):
    async with message.process():
        try:
            body = json.loads(message.body.decode())
            event_type = body.get("event_type")
            data = body.get("data")

            print(f"[RabbitMQ Consumer] Received event: {event_type}")

            if event_type == "order_created":
                # Запускаем фоновую задачу в Celery
                order_id = data.get("order_id")
                user_id = data.get("user_id")

                # Задача обработки заказа
                process_order_task.delay(order_id)

                # Задача отправки уведомления
                send_notification_task.delay(
                    user_id=user_id,
                    order_id=order_id,
                    notification_type="order_created"
                )

            elif event_type == "order_updated":
                order_id = data.get("order_id")
                status = data.get("status")

                print(
                    f"[RabbitMQ Consumer] Order {order_id} updated to {status}")

                # Можно запустить дополнительные задачи
                if status == "SHIPPED":
                    send_notification_task.delay(
                        user_id=data.get("updated_by"),
                        order_id=order_id,
                        notification_type="order_shipped"
                    )

        except Exception as e:
            print(f"[RabbitMQ Consumer] Error processing message: {e}")


async def main():
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)

    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)

        queue = await channel.declare_queue(
            settings.RABBITMQ_QUEUE,
            durable=True
        )

        print(
            f"[RabbitMQ Consumer] Started listening on queue: {settings.RABBITMQ_QUEUE}")

        await queue.consume(process_message)

        # Бесконечное ожидание сообщений
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
