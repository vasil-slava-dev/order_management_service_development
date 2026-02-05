from prometheus_client import Counter, Histogram, Gauge, generate_latest, REGISTRY
from fastapi import Response
import time
from typing import Callable

# Счетчики
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

ACTIVE_USERS = Gauge(
    'active_users',
    'Number of active users'
)

ORDERS_CREATED = Counter(
    'orders_created_total',
    'Total orders created',
    ['status']
)

API_ERRORS = Counter(
    'api_errors_total',
    'Total API errors',
    ['error_type', 'endpoint']
)

# Метрики базы данных
DB_QUERY_DURATION = Histogram(
    'db_query_duration_seconds',
    'Database query duration in seconds',
    ['operation']
)

CACHE_HITS = Counter(
    'cache_hits_total',
    'Total cache hits'
)

CACHE_MISSES = Counter(
    'cache_misses_total',
    'Total cache misses'
)


class MetricsMiddleware:
    """Middleware для сбора метрик"""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)

        start_time = time.time()
        method = scope['method']
        path = self._get_path_label(scope['path'])

        async def send_wrapper(message):
            if message['type'] == 'http.response.start':
                status = message['status']
                # Инкрементируем счетчик запросов
                REQUEST_COUNT.labels(
                    method=method, endpoint=path, status=status).inc()

                # Измеряем длительность запроса
                duration = time.time() - start_time
                REQUEST_DURATION.labels(
                    method=method, endpoint=path).observe(duration)

            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as e:
            API_ERRORS.labels(error_type=type(e).__name__, endpoint=path).inc()
            raise

    def _get_path_label(self, path: str) -> str:
        """Преобразование пути в метку для метрик"""
        # Группируем динамические пути
        if '/orders/' in path and len(path.split('/')) > 2:
            return '/orders/{id}'
        elif '/users/' in path and len(path.split('/')) > 2:
            return '/users/{id}'
        return path


async def metrics_endpoint(request):
    """Эндпоинт для получения метрик Prometheus"""
    return Response(
        content=generate_latest(REGISTRY),
        media_type='text/plain'
    )


def track_db_query(operation: str):
    """Декоратор для отслеживания запросов к БД"""
    def decorator(func: Callable):
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                DB_QUERY_DURATION.labels(operation=operation).observe(duration)
        return wrapper
    return decorator


def increment_cache_hit():
    """Увеличение счетчика попаданий в кэш"""
    CACHE_HITS.inc()


def increment_cache_miss():
    """Увеличение счетчика промахов кэша"""
    CACHE_MISSES.inc()


def set_active_users(count: int):
    """Установка количества активных пользователей"""
    ACTIVE_USERS.set(count)


def increment_order_created(status: str):
    """Увеличение счетчика созданных заказов"""
    ORDERS_CREATED.labels(status=status).inc()
