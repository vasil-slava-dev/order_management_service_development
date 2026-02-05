import logging
import sys
from logging.handlers import RotatingFileHandler
import json
from datetime import datetime
from typing import Any, Dict


class JSONFormatter(logging.Formatter):
    """Форматтер для логов в формате JSON"""

    def format(self, record: logging.LogRecord) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }

        # Добавляем дополнительные поля
        if hasattr(record, 'extra'):
            log_data.update(record.extra)

        # Добавляем информацию об исключении
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False)


def setup_logging(
    log_level: str = "INFO",
    log_file: str = "app.log",
    max_file_size: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5
):
    """Настройка логирования"""

    # Создаем логгер
    logger = logging.getLogger()
    logger.setLevel(getattr(logging, log_level.upper()))

    # Удаляем существующие обработчики
    logger.handlers.clear()

    # Форматтер для консоли
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Обработчик для консоли
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(console_formatter)
    console_handler.setLevel(logging.INFO)

    # Форматтер для файла (JSON)
    file_formatter = JSONFormatter()

    # Обработчик для файла с ротацией
    file_handler = RotatingFileHandler(
        filename=log_file,
        maxBytes=max_file_size,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)

    # Добавляем обработчики
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    # Настраиваем логирование для внешних библиотек
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("aio_pika").setLevel(logging.WARNING)

    return logger


def log_request(request, user_id: int = None):
    """Логирование HTTP запроса"""
    extra = {
        "method": request.method,
        "url": str(request.url),
        "client_ip": request.client.host if request.client else "unknown",
        "user_agent": request.headers.get("user-agent"),
        "user_id": user_id
    }

    logger = logging.getLogger("http.request")
    logger.info(f"{request.method} {request.url.path}", extra={"extra": extra})


def log_order_event(order_id: str, event_type: str, user_id: int, details: dict = None):
    """Логирование события заказа"""
    extra = {
        "order_id": order_id,
        "event_type": event_type,
        "user_id": user_id,
        "details": details or {}
    }

    logger = logging.getLogger("order.events")
    logger.info(f"Order event: {event_type}", extra={"extra": extra})
