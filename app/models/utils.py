import json
from datetime import datetime
from uuid import UUID
from decimal import Decimal
from typing import Any, Dict


class JSONEncoder(json.JSONEncoder):
    """Кастомный JSON энкодер для сериализации моделей"""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, UUID):
            return str(obj)
        if isinstance(obj, Decimal):
            return float(obj)
        if hasattr(obj, '__dict__'):
            return obj.__dict__
        return super().default(obj)


def generate_order_number(user_id: int) -> str:
    """Генерация уникального номера заказа"""
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    return f"ORD-{timestamp}-{user_id:06d}"


def calculate_order_totals(items: list) -> Dict[str, float]:
    """Расчет итоговых сумм заказа"""
    total_price = sum(item['unit_price'] * item['quantity'] for item in items)
    discount_amount = sum(
        (item['unit_price'] - (item.get('discount_price')
         or item['unit_price'])) * item['quantity']
        for item in items
    )
    final_price = total_price - discount_amount

    return {
        'total_price': total_price,
        'discount_amount': discount_amount,
        'final_price': final_price
    }


def validate_order_status_transition(current_status: str, new_status: str) -> bool:
    """Валидация перехода статусов заказа"""
    valid_transitions = {
        'PENDING': ['PROCESSING', 'CANCELED'],
        'PROCESSING': ['PAID', 'CANCELED'],
        'PAID': ['SHIPPED', 'REFUNDED'],
        'SHIPPED': ['DELIVERED'],
        'DELIVERED': [],  # Финальный статус
        'CANCELED': [],   # Финальный статус
        'REFUNDED': []    # Финальный статус
    }

    return new_status in valid_transitions.get(current_status, [])
