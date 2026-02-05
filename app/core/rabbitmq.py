import aio_pika
import json
from typing import Any
from core.config import settings


class RabbitMQClient:
    def __init__(self):
        self.connection = None
        self.channel = None

    async def connect(self):
        self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        self.channel = await self.connection.channel()
        await self.channel.declare_queue(settings.RABBITMQ_QUEUE, durable=True)

    async def publish_event(self, event_type: str, data: dict):
        if not self.connection:
            await self.connect()

        message_body = json.dumps({
            "event_type": event_type,
            "data": data
        })

        await self.channel.default_exchange.publish(
            aio_pika.Message(
                body=message_body.encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            ),
            routing_key=settings.RABBITMQ_QUEUE
        )

    async def close(self):
        if self.connection:
            await self.connection.close()


rabbitmq_client = RabbitMQClient()
