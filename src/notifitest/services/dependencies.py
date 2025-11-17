"""FastAPI dependencies для services."""

from typing import Annotated

from fastapi import Depends

from notifitest.config import get_settings
from notifitest.db_services.cache import CacheService
from notifitest.db_services.dependencies import get_cache_service
from notifitest.services.auth import AuthService
from notifitest.services.notification import NotificationService


def get_auth_service() -> AuthService:
    """Получить экземпляр AuthService с внедрением зависимостей.

    Returns:
        AuthService: Экземпляр сервиса аутентификации
    """
    settings = get_settings()
    return AuthService(settings=settings)


def get_notification_service(
    cache_service: Annotated[CacheService, Depends(get_cache_service)],
) -> NotificationService:
    """Получить экземпляр NotificationService с зависимостями.

    Args:
        cache_service: Сервис для работы с кэшем

    Returns:
        NotificationService: Экземпляр сервиса уведомлений
    """
    return NotificationService(cache_service=cache_service)
