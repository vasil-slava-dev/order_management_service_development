#!/usr/bin/env python3
"""
Скрипт для заполнения базы данных тестовыми данными
"""
import json
from datetime import datetime, timedelta
import uuid
from core.security import get_password_hash
from models.models import User, Order, OrderStatus, Product, UserRole
from core.database import SessionLocal, engine, Base
from sqlalchemy.orm import Session
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def seed_data():
    """Заполнение базы данных тестовыми данными"""
    db = SessionLocal()

    try:
        print("🌱 Начинаем заполнение базы данных тестовыми данными...")

        # Очищаем таблицы
        db.query(Product).delete()
        db.query(Order).delete()
        db.query(User).delete()
        db.commit()

        # Создаем пользователей
        users = [
            User(
                email="admin@example.com",
                hashed_password=get_password_hash("Admin123!"),
                full_name="Администратор Системы",
                role=UserRole.ADMIN,
                is_active=True
            ),
            User(
                email="manager@example.com",
                hashed_password=get_password_hash("Manager123!"),
                full_name="Менеджер Отдела",
                role=UserRole.MANAGER,
                is_active=True
            ),
            User(
                email="customer1@example.com",
                hashed_password=get_password_hash("Customer123!"),
                full_name="Иван Петров",
                role=UserRole.CUSTOMER,
                is_active=True
            ),
            User(
                email="customer2@example.com",
                hashed_password=get_password_hash("Customer123!"),
                full_name="Мария Сидорова",
                role=UserRole.CUSTOMER,
                is_active=True
            )
        ]

        for user in users:
            db.add(user)
        db.commit()

        print(f"✅ Создано {len(users)} пользователей")

        # Создаем товары
        products = [
            Product(
                sku="NBK001",
                name="Ноутбук Dell XPS 13",
                description="13-дюймовый ноутбук с процессором Intel Core i7",
                price=129999.99,
                discount_price=119999.99,
                stock_quantity=10,
                category="electronics",
                image_url="https://example.com/images/laptop.jpg"
            ),
            Product(
                sku="PHN001",
                name="Смартфон iPhone 15 Pro",
                description="256 ГБ, титановый корпус",
                price=149999.99,
                stock_quantity=25,
                category="electronics",
                image_url="https://example.com/images/iphone.jpg"
            ),
            Product(
                sku="TSH001",
                name="Футболка хлопковая",
                description="100% хлопок, размер M",
                price=1999.99,
                discount_price=1499.99,
                stock_quantity=100,
                category="clothing",
                image_url="https://example.com/images/tshirt.jpg"
            ),
            Product(
                sku="BOK001",
                name="Книга 'Чистый код'",
                description="Роберт Мартин, 2019 год",
                price=2999.99,
                stock_quantity=50,
                category="books",
                image_url="https://example.com/images/book.jpg"
            ),
            Product(
                sku="HD001",
                name="Внешний жесткий диск 2TB",
                description="USB 3.0, переносной",
                price=7999.99,
                stock_quantity=30,
                category="electronics",
                image_url="https://example.com/images/hdd.jpg"
            )
        ]

        for product in products:
            db.add(product)
        db.commit()

        print(f"✅ Создано {len(products)} товаров")

        # Создаем заказы
        orders = []
        customer1 = users[2]  # Первый клиент
        customer2 = users[3]  # Второй клиент

        # Заказы для первого клиента
        for i in range(3):
            order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{i+1:03d}"
            order = Order(
                id=uuid.uuid4(),
                user_id=customer1.id,
                order_number=order_number,
                items=[
                    {
                        "product_id": products[0].id,
                        "sku": products[0].sku,
                        "name": products[0].name,
                        "quantity": 1,
                        "unit_price": float(products[0].price),
                        "discount_price": float(products[0].discount_price) if products[0].discount_price else None,
                        "total": float(products[0].discount_price or products[0].price)
                    },
                    {
                        "product_id": products[2].id,
                        "sku": products[2].sku,
                        "name": products[2].name,
                        "quantity": 2,
                        "unit_price": float(products[2].price),
                        "discount_price": float(products[2].discount_price) if products[2].discount_price else None,
                        "total": float(products[2].discount_price or products[2].price) * 2
                    }
                ],
                shipping_address={
                    "street": "ул. Примерная, д. 10",
                    "city": "Москва",
                    "postal_code": "123456",
                    "country": "Россия",
                    "phone": "+7 (999) 123-45-67"
                },
                shipping_method="express",
                payment_method="card",
                total_price=129999.99 + (1999.99 * 2),
                discount_amount=10000.00 + (500.00 * 2),
                final_price=119999.99 + (1499.99 * 2),
                status=OrderStatus.PROCESSING if i == 0 else OrderStatus.DELIVERED if i == 1 else OrderStatus.PENDING,
                shipping_cost=800.00,
                payment_status="paid" if i != 2 else "pending",
                created_at=datetime.now() - timedelta(days=7-i)
            )
            orders.append(order)

        # Заказы для второго клиента
        for i in range(2):
            order_number = f"ORD-{datetime.now().strftime('%Y%m%d')}-{i+4:03d}"
            order = Order(
                id=uuid.uuid4(),
                user_id=customer2.id,
                order_number=order_number,
                items=[
                    {
                        "product_id": products[1].id,
                        "sku": products[1].sku,
                        "name": products[1].name,
                        "quantity": 1,
                        "unit_price": float(products[1].price),
                        "total": float(products[1].price)
                    }
                ],
                shipping_address={
                    "street": "пр. Тестовый, д. 20",
                    "city": "Санкт-Петербург",
                    "postal_code": "654321",
                    "country": "Россия",
                    "phone": "+7 (911) 987-65-43"
                },
                shipping_method="standard",
                payment_method="paypal",
                total_price=149999.99,
                discount_amount=0,
                final_price=149999.99,
                status=OrderStatus.SHIPPED if i == 0 else OrderStatus.CANCELED,
                shipping_cost=300.00,
                payment_status="paid",
                created_at=datetime.now() - timedelta(days=3-i)
            )
            orders.append(order)

        for order in orders:
            db.add(order)
        db.commit()

        print(f"✅ Создано {len(orders)} заказов")

        print("🎉 Заполнение базы данных завершено успешно!")

        # Выводим информацию для тестирования
        print("\n📋 Информация для тестирования:")
        print("=" * 50)
        print("Администратор:")
        print(f"  Email: admin@example.com")
        print(f"  Пароль: Admin123!")
        print()
        print("Менеджер:")
        print(f"  Email: manager@example.com")
        print(f"  Пароль: Manager123!")
        print()
        print("Клиент 1:")
        print(f"  Email: customer1@example.com")
        print(f"  Пароль: Customer123!")
        print()
        print("Клиент 2:")
        print(f"  Email: customer2@example.com")
        print(f"  Пароль: Customer123!")

    except Exception as e:
        print(f"❌ Ошибка при заполнении базы данных: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
