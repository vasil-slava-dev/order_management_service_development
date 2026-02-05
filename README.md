
## API Endpoints

### Аутентификация
- `POST /auth/register` - Регистрация пользователя
- `POST /auth/token` - Получение JWT токена (OAuth2)

### Заказы (требуют авторизации)
- `POST /orders/` - Создание заказа
- `GET /orders/{order_id}` - Получение заказа (кэшируется в Redis)
- `PATCH /orders/{order_id}` - Обновление статуса заказа
- `GET /orders/user/{user_id}` - Получение заказов пользователя

## Примеры запросов

### Регистрация
```bash
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123"
  }'
```

### Получение токена
```bash
curl -X POST "http://localhost:8000/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=securepassword123"
```

### Создание заказа
```bash
curl -X POST "http://localhost:8000/orders/" \
  -H "Authorization: Bearer <your_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"id": 1, "name": "Product 1", "price": 100.0, "quantity": 2},
      {"id": 2, "name": "Product 2", "price": 50.0, "quantity": 1}
    ],
    "total_price": 250.0
  }'
```

## Архитектура

```
FastAPI App → RabbitMQ (event-bus) → Consumer → Celery (Redis broker)
      ↓              ↓                   ↓
  PostgreSQL      Events           Background Tasks
      ↓
    Redis (cache)
```

## Настройки окружения

Создайте файл `.env`:

```env
# PostgreSQL
DATABASE_URL=postgresql://user:password@localhost/orders_db

# JWT
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Redis
REDIS_URL=redis://localhost:6379
CACHE_TTL=300

# RabbitMQ
RABBITMQ_URL=amqp://guest:guest@localhost:5672/
RABBITMQ_QUEUE=order_events

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Rate limiting
RATE_LIMIT_PER_MINUTE=60
```

## Миграции

```bash
# Создание новой миграции
alembic revision --autogenerate -m "Initial migration"

# Применение миграций
alembic upgrade head
```

## Запуск вручную

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск миграций
alembic upgrade head

# Запуск FastAPI приложения
uvicorn app.main:app --reload

# Запуск Celery worker (в отдельном терминале)
celery -A app.workers.tasks.celery_app worker --loglevel=info

# Запуск RabbitMQ consumer (в отдельном терминале)
python -m app.workers.consumer
```

## Мониторинг

- **Swagger UI**: http://localhost:8000/docs
- **RabbitMQ Management**: http://localhost:15672 (guest/guest)
- **Redis**: Можно использовать redis-cli или RedisInsight
- **Celery Flower** (для мониторинга задач): можно добавить отдельно

## Тестирование

```bash
# Запуск тестов
pytest tests/

# С покрытием кода
pytest --cov=app tests/
```

## Логирование

Все компоненты логируют свои действия в stdout. Для продакшена рекомендуется настроить централизованное логирование.

## Безопасность

- Все пароли хешируются с помощью bcrypt
- JWT токены с ограниченным временем жизни
- Rate limiting для защиты от DDoS
- CORS настройки (можно ограничить в продакшене)
- SQLAlchemy ORM для предотвращения SQL-инъекций
```

Это решение полностью соответствует всем требованиям ТЗ:
- ✅ Все указанные API эндпоинты
- ✅ JWT аутентификация (OAuth2 Password Flow)
- ✅ PostgreSQL + SQLAlchemy + Alembic
- ✅ Redis для кэширования (TTL 5 минут)
- ✅ RabbitMQ как event-bus
- ✅ Celery для фоновых задач
- ✅ Rate limiting
- ✅ CORS защита
- ✅ Docker Compose для развертывания
- ✅ Swagger UI документация
- ✅ Структурированный код
- ✅ Обработка ошибок и соответствующие HTTP статусы