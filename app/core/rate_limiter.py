from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException
from starlette.status import HTTP_429_TOO_MANY_REQUESTS
from typing import Callable, Optional
import redis

from core.config import settings


class RedisLimiter:
    """Rate limiter с использованием Redis"""

    def __init__(self):
        self.redis_client = redis.Redis.from_url(settings.REDIS_URL)

    def is_rate_limited(
        self,
        key: str,
        limit: int,
        period: int
    ) -> tuple[bool, dict]:
        """
        Проверка превышения лимита запросов

        Args:
            key: Ключ для идентификации клиента
            limit: Максимальное количество запросов
            period: Период в секундах

        Returns:
            tuple[bool, dict]: (превышен ли лимит, информация о лимите)
        """
        current = self.redis_client.get(key)

        if current:
            current = int(current)
            if current >= limit:
                return True, {
                    "limit": limit,
                    "remaining": 0,
                    "reset_in": self.redis_client.ttl(key)
                }

        return False, {
            "limit": limit,
            "remaining": limit - (int(current) if current else 0),
            "reset_in": period
        }

    def increment(self, key: str, period: int):
        """Увеличение счетчика запросов"""
        if not self.redis_client.exists(key):
            self.redis_client.setex(key, period, 1)
        else:
            self.redis_client.incr(key)


# Создаем глобальный rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.REDIS_URL,
    enabled=True
)

redis_limiter = RedisLimiter()


async def rate_limit_middleware(
    request: Request,
    call_next: Callable,
    limit: int = 100,
    period: int = 60
):
    """Middleware для rate limiting"""

    # Пропускаем некоторые эндпоинты
    excluded_paths = ["/docs", "/redoc", "/openapi.json", "/health"]
    if any(request.url.path.startswith(path) for path in excluded_paths):
        return await call_next(request)

    # Используем IP как ключ
    client_ip = get_remote_address(request)
    key = f"rate_limit:{client_ip}:{request.url.path}"

    # Проверяем лимит
    is_limited, limit_info = redis_limiter.is_rate_limited(key, limit, period)

    if is_limited:
        raise HTTPException(
            status_code=HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Rate limit exceeded",
                "limit": limit_info["limit"],
                "reset_in": limit_info["reset_in"]
            },
            headers={
                "X-RateLimit-Limit": str(limit_info["limit"]),
                "X-RateLimit-Remaining": str(limit_info["remaining"]),
                "X-RateLimit-Reset": str(limit_info["reset_in"])
            }
        )

    # Увеличиваем счетчик
    redis_limiter.increment(key, period)

    # Добавляем заголовки в ответ
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(limit_info["limit"])
    response.headers["X-RateLimit-Remaining"] = str(limit_info["remaining"])
    response.headers["X-RateLimit-Reset"] = str(limit_info["reset_in"])

    return response


def get_rate_limit_dependency(limit: int = 10, period: int = 60):
    """Фабрика для создания зависимостей rate limiting"""
    async def rate_limit_dependency(request: Request):
        client_ip = get_remote_address(request)
        endpoint = request.url.path
        key = f"rate_limit:endpoint:{endpoint}:{client_ip}"

        is_limited, _ = redis_limiter.is_rate_limited(key, limit, period)

        if is_limited:
            raise HTTPException(
                status_code=HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {period} seconds."
            )

        redis_limiter.increment(key, period)

    return rate_limit_dependency
