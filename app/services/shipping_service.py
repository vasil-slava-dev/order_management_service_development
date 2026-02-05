import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ShippingService:
    """Сервис для расчета и обработки доставки"""

    def __init__(self):
        self.shipping_methods = {
            "standard": {
                "name": "Стандартная доставка",
                "cost": 300.0,
                "days": 5,
                "available": True
            },
            "express": {
                "name": "Экспресс доставка",
                "cost": 800.0,
                "days": 2,
                "available": True
            },
            "pickup": {
                "name": "Самовывоз",
                "cost": 0.0,
                "days": 1,
                "available": True
            }
        }

    def calculate_shipping_cost(
        self,
        shipping_method: str,
        weight: float = 0,
        distance: float = 0,
        items_value: float = 0
    ) -> Dict[str, Any]:
        """Расчет стоимости доставки"""
        method = self.shipping_methods.get(shipping_method)

        if not method:
            raise ValueError(f"Unknown shipping method: {shipping_method}")

        if not method["available"]:
            raise ValueError(
                f"Shipping method {shipping_method} is not available")

        # Базовая стоимость
        base_cost = method["cost"]

        # Дополнительные расчеты (можно расширить)
        if weight > 10:  # Если вес больше 10 кг
            base_cost += (weight - 10) * 50  # +50 руб за каждый кг сверх 10

        if distance > 50:  # Если расстояние больше 50 км
            base_cost += (distance - 50) * 10  # +10 руб за каждый км сверх 50

        # Расчет даты доставки
        delivery_date = datetime.now() + timedelta(days=method["days"])

        return {
            "method": shipping_method,
            "method_name": method["name"],
            "cost": base_cost,
            "delivery_days": method["days"],
            "estimated_delivery_date": delivery_date.strftime("%Y-%m-%d"),
            "weight_surcharge": max(0, weight - 10) * 50 if weight > 10 else 0,
            "distance_surcharge": max(0, distance - 50) * 10 if distance > 50 else 0
        }

    def validate_address(self, address: Dict[str, Any]) -> tuple[bool, List[str]]:
        """Валидация адреса доставки"""
        errors = []

        required_fields = ["street", "city", "postal_code", "country"]

        for field in required_fields:
            if not address.get(field):
                errors.append(f"Missing required field: {field}")

        # Валидация почтового индекса (для России)
        postal_code = address.get("postal_code", "")
        if postal_code and not postal_code.isdigit() or len(postal_code) != 6:
            errors.append("Invalid postal code. Must be 6 digits")

        # Валидация телефона
        phone = address.get("phone", "")
        if phone and not self._validate_phone(phone):
            errors.append("Invalid phone number format")

        return len(errors) == 0, errors

    def get_tracking_info(self, tracking_number: str) -> Dict[str, Any]:
        """Получение информации об отслеживании"""
        # Имитация получения информации от службы доставки
        statuses = [
            {"status": "order_created", "timestamp": datetime.now() -
             timedelta(days=3)},
            {"status": "package_prepared", "timestamp": datetime.now() -
             timedelta(days=2)},
            {"status": "shipped", "timestamp": datetime.now() - timedelta(days=1)},
            {"status": "in_transit", "timestamp": datetime.now()}
        ]

        return {
            "tracking_number": tracking_number,
            "carrier": "CDEK",
            "service": "express",
            "status": "in_transit",
            "status_history": [
                {
                    "status": s["status"],
                    "timestamp": s["timestamp"].isoformat(),
                    "location": "Москва" if i < 2 else "В пути" if i == 2 else "Санкт-Петербург"
                }
                for i, s in enumerate(statuses)
            ],
            "estimated_delivery": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            "current_location": "В пути между городами"
        }

    def _validate_phone(self, phone: str) -> bool:
        """Валидация номера телефона"""
        import re
        # Простая валидация российских номеров
        pattern = r'^(\+7|7|8)?[\s\-]?\(?[489][0-9]{2}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$'
        return re.match(pattern, phone) is not None

    def get_available_methods(self, address: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Получение доступных методов доставки для адреса"""
        available_methods = []

        for method_id, method_info in self.shipping_methods.items():
            if method_info["available"]:
                # Проверка доступности для региона
                city = address.get("city", "").lower()

                # Если это удаленный регион, некоторые методы могут быть недоступны
                if method_id == "express" and city in ["норильск", "анадырь", "южно-сахалинск"]:
                    continue

                available_methods.append({
                    "id": method_id,
                    "name": method_info["name"],
                    "cost": method_info["cost"],
                    "delivery_days": method_info["days"],
                    "description": f"Доставка за {method_info['days']} рабочих дня"
                })

        return available_methods


# Создаем глобальный экземпляр
shipping_service = ShippingService()
