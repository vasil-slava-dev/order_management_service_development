import logging
import traceback
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Middleware для обработки ошибок"""
    
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except HTTPException as http_exc:
            # Обрабатываем HTTP исключения
            logger.warning(f"HTTP Exception: {http_exc.detail} - {request.url}")
            raise http_exc
        except Exception as exc:
            # Логируем необработанные исключения
            logger.error(f"Unhandled exception: {exc}")
            logger.error(traceback.format_exc())
            
            # Возвращаем 500 ошибку с минимальной информацией
            return JSONResponse(
                status_code=HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "detail": "Internal server error",
                    "error_code": "INTERNAL_ERROR",
                    "request_id": request.headers.get("X-Request-ID", "unknown")
                }
            )

def create_error_response(
    status_code: int,
    message: str,
    error_code: str = None,
    details: dict = None
) -> JSONResponse:
    """Создание стандартизированного ответа с ошибкой"""
    content = {
        "error": {
            "code": error_code or f"HTTP_{status_code}",
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
    }
    
    if details:
        content["error"]["details"] = details
    
    return JSONResponse(status_code=status_code, content=content)

# Кастомные исключения
class BusinessException(Exception):
    """Бизнес-исключение"""
    def __init__(self, message: str, error_code: str = "BUSINESS_ERROR", status_code: int = 400):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(self.message)

class ValidationException(Exception):
    """Исключение валидации"""
    def __init__(self, message: str, errors: list = None):
        self.message = message
        self.errors = errors or []
        super().__init__(self.message)

class NotFoundException(Exception):
    """Исключение - не найдено"""
    def __init__(self, message: str = "Resource not found"):
        self.message = message
        super().__init__(self.message)