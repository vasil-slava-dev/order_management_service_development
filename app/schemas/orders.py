from pydantic import BaseModel, validator, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum


class OrderItemBase(BaseModel):
    product_id: int
    sku: str
    name: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)
    discount_price: Optional[float] = None
    image_url: Optional[str] = None


class OrderItemCreate(OrderItemBase):
    pass


class OrderItemResponse(OrderItemBase):
    total_price: float

    @validator('total_price', pre=True, always=True)
    def calculate_total(cls, v, values):
        if 'quantity' in values and 'unit_price' in values:
            price = values.get('discount_price') or values['unit_price']
            return price * values['quantity']
        return v


class ShippingAddress(BaseModel):
    street: str
    city: str
    state: Optional[str] = None
    postal_code: str
    country: str = "Россия"
    apartment: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None


class OrderStatusEnum(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELED = "CANCELED"
    REFUNDED = "REFUNDED"


class OrderBase(BaseModel):
    items: List[OrderItemCreate]
    shipping_address: ShippingAddress
    shipping_method: Optional[str] = "standard"
    payment_method: str = "card"
    note: Optional[str] = None


class OrderCreate(OrderBase):
    @validator('items')
    def validate_items(cls, v):
        if not v:
            raise ValueError('Order must contain at least one item')
        return v


class OrderUpdate(BaseModel):
    status: Optional[OrderStatusEnum] = None
    shipping_method: Optional[str] = None
    payment_status: Optional[str] = None
    transaction_id: Optional[str] = None
    note: Optional[str] = None


class OrderResponse(BaseModel):
    id: UUID
    order_number: str
    user_id: int

    # Информация о товарах
    items: List[OrderItemResponse]
    items_count: int
    total_price: float
    discount_amount: float
    final_price: float

    # Доставка
    shipping_address: Dict[str, Any]
    shipping_method: str
    shipping_cost: float

    # Статус
    status: OrderStatusEnum
    payment_method: str
    payment_status: str

    # Даты
    created_at: datetime
    updated_at: datetime
    paid_at: Optional[datetime]
    shipped_at: Optional[datetime]
    delivered_at: Optional[datetime]

    class Config:
        from_attributes = True


class OrderListResponse(BaseModel):
    id: UUID
    order_number: str
    user_id: int
    status: OrderStatusEnum
    final_price: float
    items_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: OrderStatusEnum
    note: Optional[str] = None


class OrderStatistics(BaseModel):
    total_orders: int
    total_revenue: float
    pending_orders: int
    processing_orders: int
    average_order_value: float

    orders_by_status: Dict[str, int]
    orders_by_day: Dict[str, int]
    revenue_by_month: Dict[str, float]


class OrderActivityResponse(BaseModel):
    id: int
    order_id: UUID
    user_id: Optional[int]
    activity_type: str
    description: str
    metadata: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True
