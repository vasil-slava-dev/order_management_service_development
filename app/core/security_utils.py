import secrets
import string
from datetime import datetime, timedelta
from typing import Optional
import hashlib
import base64


def generate_secure_token(length: int = 32) -> str:
    """Генерация безопасного токена"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_api_key() -> str:
    """Генерация API ключа"""
    token = generate_secure_token(32)
    return f"sk_{token}"


def generate_order_hash(order_id: str, user_id: int) -> str:
    """Генерация хэша для заказа"""
    data = f"{order_id}:{user_id}:{datetime.utcnow().timestamp()}"
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def generate_password_reset_token() -> str:
    """Генерация токена для сброса пароля"""
    token = generate_secure_token(32)
    # Добавляем timestamp для валидации срока действия
    timestamp = int(datetime.utcnow().timestamp())
    encoded = base64.urlsafe_b64encode(
        f"{token}:{timestamp}".encode()).decode()
    return f"reset_{encoded}"


def validate_password_reset_token(token: str, max_age_hours: int = 24) -> tuple[bool, Optional[str]]:
    """Валидация токена сброса пароля"""
    if not token.startswith("reset_"):
        return False, None

    try:
        encoded = token[6:]  # Убираем префикс "reset_"
        decoded = base64.urlsafe_b64decode(encoded).decode()
        token_part, timestamp_str = decoded.split(":")
        timestamp = int(timestamp_str)

        # Проверяем срок действия
        token_time = datetime.fromtimestamp(timestamp)
        if datetime.utcnow() - token_time > timedelta(hours=max_age_hours):
            return False, None

        return True, token_part
    except:
        return False, None


def generate_verification_code(length: int = 6) -> str:
    """Генерация кода подтверждения"""
    return ''.join(secrets.choice(string.digits) for _ in range(length))


def sanitize_input(text: str) -> str:
    """Очистка пользовательского ввода"""
    import html
    # Экранирование HTML тегов
    sanitized = html.escape(text)
    # Удаление лишних пробелов
    sanitized = ' '.join(sanitized.split())
    return sanitized


def mask_sensitive_data(data: str, visible_chars: int = 4) -> str:
    """Маскирование чувствительных данных"""
    if len(data) <= visible_chars:
        return "*" * len(data)

    visible = data[-visible_chars:]
    masked = "*" * (len(data) - visible_chars)
    return masked + visible
