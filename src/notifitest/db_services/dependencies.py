"""FastAPI dependencies для db_services."""

from collections.abc import AsyncGenerator

from notifitest.config import get_settings
from notifitest.db_services.cache import CacheService
from notifitest.db_services.database import DatabaseService


def get_database_service() -> DatabaseService:
    """Получить экземпляр DatabaseService с внедрением зависимостей.

    Создает легковесный сервис-обертку. Фактическое подключение к БД
    управляется через Tortoise ORM connections и создается один раз в lifespan.

    Returns:
        DatabaseService: Экземпляр сервиса базы данных
    """
    settings = get_settings()
    return DatabaseService(settings=settings)


async def get_cache_service() -> AsyncGenerator[CacheService, None]:
    """Получить экземпляр CacheService с внедрением зависимостей.

    Создает сервис и подключается к Redis. Фактическое подключение
    управляется как singleton per event loop внутри CacheService.

    Yields:
        CacheService: Экземпляр сервиса кэша с активным подключением
    """
    settings = get_settings()
    cache_service = CacheService(settings=settings)
    await cache_service.connect()
    try:
        yield cache_service
    finally:
        # Не отключаемся здесь, так как используем singleton подключение
        pass
