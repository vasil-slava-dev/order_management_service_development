from typing import List
from fastapi.middleware.cors import CORSMiddleware


def setup_cors(app, origins: List[str] = None):
    """Настройка CORS middleware"""

    if origins is None:
        # По умолчанию разрешаем локальные адреса
        origins = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Requested-With",
            "X-API-Key",
            "X-Organization-Id",
            "X-Request-ID"
        ],
        expose_headers=[
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset",
            "X-Request-ID"
        ],
        max_age=600,  # 10 minutes for preflight requests
    )
