import redis
import json
from typing import Optional, Any
from core.config import settings


class RedisClient:
    def __init__(self):
        self.redis_client = redis.Redis.from_url(settings.REDIS_URL)

    def get(self, key: str) -> Optional[Any]:
        data = self.redis_client.get(key)
        if data:
            return json.loads(data)
        return None

    def set(self, key: str, value: Any, ttl: int = None):
        if ttl is None:
            ttl = settings.CACHE_TTL

        self.redis_client.setex(
            key,
            ttl,
            # default=str для обработки datetime
            json.dumps(value, default=str)
        )

    def delete(self, key: str):
        self.redis_client.delete(key)


redis_client = RedisClient()
