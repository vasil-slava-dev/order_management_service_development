from pydantic import BaseModel
from typing import Dict, Any, Optional
from datetime import datetime
from uuid import UUID


class OrderEvent(BaseModel):
    """Событие заказа для RabbitMQ/Kafka"""
    event_type: str  # order_created, order_updated, order_canceled
    order_id: UUID
    user_id: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: Dict[str, Any]

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class NotificationEvent(BaseModel):
    """Событие для отправки уведомлений"""
    notification_type: str  # email, sms, push
    recipient: str
    subject: str
    template: str
    data: Dict[str, Any]
    priority: int = 1  # 1-5, где 5 - наивысший


class AuditEvent(BaseModel):
    """Событие для аудита"""
    action: str
    user_id: Optional[int]
    entity_type: str
    entity_id: str
    details: Dict[str, Any]
    ip_address: Optional[str]
    user_agent: Optional[str]
