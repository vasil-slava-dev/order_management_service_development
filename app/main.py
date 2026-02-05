import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from core.database import engine, Base
from core.config import settings
from core.logging_config import setup_logging, log_request
from core.cors import setup_cors
from core.metrics import MetricsMiddleware, metrics_endpoint
from middleware.error_handler import ErrorHandlerMiddleware, create_error_response
from api import auth, orders

# Настройка логирования
logger = setup_logging(
    log_level=settings.LOG_LEVEL,
    log_file="logs/app.log"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Order Management Service...")

    # Создаем таблицы
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")

    # Подключаемся к RabbitMQ (если нужно)
    try:
        from core.rabbitmq import rabbitmq_client
        await rabbitmq_client.connect()
        logger.info("RabbitMQ connected successfully")
    except Exception as e:
        logger.warning(f"Failed to connect to RabbitMQ: {e}")

    yield

    # Shutdown
    logger.info("Shutting down Order Management Service...")

    try:
        from core.rabbitmq import rabbitmq_client
        await rabbitmq_client.close()
        logger.info("RabbitMQ disconnected")
    except Exception as e:
        logger.error(f"Error disconnecting from RabbitMQ: {e}")

# Создаем приложение
app = FastAPI(
    title="Order Management Service",
    description="Сервис управления заказами с JWT аутентификацией, очередями сообщений и кэшированием",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Настройка CORS
setup_cors(app)

# Добавляем middleware
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(MetricsMiddleware)

# Обработчики ошибок


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error: {exc.errors()}")
    return create_error_response(
        status_code=422,
        message="Validation error",
        error_code="VALIDATION_ERROR",
        details={"errors": exc.errors()}
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    logger.warning(f"HTTP exception: {exc.detail}")
    return create_error_response(
        status_code=exc.status_code,
        message=exc.detail,
        error_code=f"HTTP_{exc.status_code}"
    )

# Middleware для логирования запросов


@app.middleware("http")
async def log_requests_middleware(request: Request, call_next):
    # Получаем user_id из токена (если есть)
    user_id = None
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        try:
            from core.security import verify_token
            token = auth_header.replace("Bearer ", "")
            payload = verify_token(token)
            user_id = payload.get("sub")
        except:
            pass

    log_request(request, user_id)

    # Генерируем Request ID
    import uuid
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id

    return response

# Подключаем роутеры
app.include_router(auth.router)
app.include_router(orders.router)

# Эндпоинт для метрик Prometheus
app.add_route("/metrics", metrics_endpoint)


@app.get("/")
async def root(request: Request):
    return {
        "message": "Order Management Service API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health",
        "metrics": "/metrics",
        "request_id": getattr(request.state, "request_id", None)
    }


@app.get("/health")
async def health_check():
    from core.redis_client import redis_client
    from sqlalchemy import text

    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {}
    }

    # Проверка базы данных
    try:
        from core.database import SessionLocal
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        health_status["services"]["database"] = "healthy"
    except Exception as e:
        health_status["services"]["database"] = "unhealthy"
        health_status["status"] = "degraded"

    # Проверка Redis
    try:
        redis_client.redis_client.ping()
        health_status["services"]["redis"] = "healthy"
    except Exception as e:
        health_status["services"]["redis"] = "unhealthy"
        health_status["status"] = "degraded"

    # Проверка RabbitMQ
    try:
        from core.rabbitmq import rabbitmq_client
        if rabbitmq_client.connection and not rabbitmq_client.connection.is_closed:
            health_status["services"]["rabbitmq"] = "healthy"
        else:
            health_status["services"]["rabbitmq"] = "unhealthy"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["rabbitmq"] = "unhealthy"
        health_status["status"] = "degraded"

    return health_status


@app.get("/config")
async def get_config(current_user=Depends(get_current_user)):
    """Получение конфигурации (только для админов)"""
    if current_user.role != "ADMIN":
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Forbidden")

    return {
        "environment": settings.ENVIRONMENT,
        "database_url": mask_database_url(settings.DATABASE_URL),
        "redis_url": settings.REDIS_URL,
        "rabbitmq_url": settings.RABBITMQ_URL,
        "rate_limit": settings.RATE_LIMIT_PER_MINUTE,
        "cache_ttl": settings.CACHE_TTL
    }


def mask_database_url(url: str) -> str:
    """Маскирование URL базы данных"""
    from urllib.parse import urlparse
    parsed = urlparse(url)
    if parsed.password:
        return url.replace(parsed.password, "***")
    return url


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_config=None
    )
