"""Сервис для работы с Redis кэшем."""

import asyncio
import json
from typing import TYPE_CHECKING, Any, ClassVar

import redis.asyncio as redis
from redis.exceptions import RedisError

from notifitest.exceptions import CacheError

if TYPE_CHECKING:
    from notifitest.config import Settings


class CacheService:
    """Сервис для управления кэшем Redis.

    Использует singleton pattern для Redis подключения на уровне класса
    с привязкой к event loop для корректной работы с hypothesis async тестами.
    """

    # Singleton подключение к Redis с привязкой к event loop
    _redis_instances: ClassVar[dict[int, redis.Redis]] = {}
    _locks: ClassVar[dict[int, asyncio.Lock]] = {}

    def __init__(self, settings: "Settings") -> None:
        """Инициализация сервиса кэша.

        Args:
            settings: Настройки приложения
        """
        self.settings = settings
        self._redis: redis.Redis | None = None
        self._loop_id: int | None = None

    async def connect(self) -> None:
        """Подключение к Redis.

        Использует singleton подключение per event loop.
        Это обеспечивает корректную работу с Hypothesis тестами,
        которые создают новые event loops.

        Raises:
            CacheError: Ошибка при подключении к Redis
        """
        try:
            loop = asyncio.get_running_loop()
            loop_id = id(loop)
            self._loop_id = loop_id

            # Получаем или создаем lock для этого loop
            if loop_id not in self._locks:
                self._locks[loop_id] = asyncio.Lock()

            async with self._locks[loop_id]:
                # Проверяем существующее подключение
                if loop_id in self._redis_instances:
                    self._redis = self._redis_instances[loop_id]
                    # Проверяем, что подключение живое
                    try:
                        await self._redis.ping()
                        return
                    except (RedisError, ConnectionError):
                        # Подключение мертво, пересоздаем
                        del self._redis_instances[loop_id]

                # Создаем новое подключение для этого loop
                self._redis = redis.from_url(
                    self.settings.redis_url, encoding="utf-8", decode_responses=True
                )
                await self._redis.ping()
                self._redis_instances[loop_id] = self._redis

        except RedisError as e:
            raise CacheError(
                message="Ошибка подключения к Redis", details={"error": str(e)}
            )

    async def disconnect(self) -> None:
        """Отключение от Redis.

        Закрывает singleton подключение для текущего event loop.

        Raises:
            CacheError: Ошибка при отключении от Redis
        """
        if self._loop_id and self._loop_id in self._redis_instances:
            try:
                await self._redis_instances[self._loop_id].aclose()
                del self._redis_instances[self._loop_id]
                if self._loop_id in self._locks:
                    del self._locks[self._loop_id]
            except RedisError as e:
                raise CacheError(
                    message="Ошибка отключения от Redis", details={"error": str(e)}
                )
        self._redis = None
        self._loop_id = None

    async def health_check(self) -> dict[str, Any]:
        """Проверка здоровья Redis.

        Returns:
            dict[str, Any]: Информация о состоянии Redis
        """
        try:
            if not self._redis:
                return {
                    "status": "unhealthy",
                    "cache": "disconnected",
                    "error": "Redis not initialized",
                }

            # Проверка подключения через ping
            await self._redis.ping()

            return {
                "status": "healthy",
                "cache": "connected",
                "details": "Redis connection is working",
            }
        except Exception as e:
            return {"status": "unhealthy", "cache": "disconnected", "error": str(e)}

    async def get(self, key: str) -> Any | None:
        """Получить значение из кэша.

        Args:
            key: Ключ для получения значения

        Returns:
            Any | None: Значение из кэша или None если ключ не найден

        Raises:
            CacheError: Ошибка при получении значения из кэша
        """
        if not self._redis:
            raise CacheError("Redis не подключен")

        try:
            value = await self._redis.get(key)
            if value is None:
                return None
            return json.loads(value)
        except RedisError as e:
            raise CacheError(
                message=f"Ошибка получения значения из кэша: {key}",
                details={"error": str(e)},
            )
        except json.JSONDecodeError as e:
            raise CacheError(
                message=f"Ошибка декодирования JSON из кэша: {key}",
                details={"error": str(e)},
            )

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Установить значение в кэш.

        Args:
            key: Ключ для сохранения значения
            value: Значение для сохранения
            ttl: Время жизни в секундах (опционально)
        """
        if not self._redis:
            raise CacheError("Redis не подключен")

        try:
            serialized_value = json.dumps(value, ensure_ascii=False, default=str)
            ttl = ttl or self.settings.cache_ttl_seconds
            await self._redis.setex(key, ttl, serialized_value)
        except RedisError as e:
            raise CacheError(
                message=f"Ошибка установки значения в кэш: {key}",
                details={"error": str(e)},
            )
        except (TypeError, ValueError) as e:
            raise CacheError(
                message=f"Ошибка сериализации значения для кэша: {key}",
                details={"error": str(e)},
            )

    async def delete(self, key: str) -> bool:
        """Удалить значение из кэша.

        Args:
            key: Ключ для удаления

        Returns:
            bool: True если ключ был удален, False если ключ не существовал

        Raises:
            CacheError: Ошибка при удалении значения из кэша
        """
        if not self._redis:
            raise CacheError("Redis не подключен")

        try:
            result = await self._redis.delete(key)
            return result > 0
        except RedisError as e:
            raise CacheError(
                message=f"Ошибка удаления значения из кэша: {key}",
                details={"error": str(e)},
            )

    async def exists(self, key: str) -> bool:
        """Проверить существование ключа в кэше.

        Args:
            key: Ключ для проверки

        Returns:
            bool: True если ключ существует, иначе False

        Raises:
            CacheError: Ошибка при проверке существования ключа
        """
        if not self._redis:
            raise CacheError("Redis не подключен")

        try:
            result = await self._redis.exists(key)
            return result > 0
        except RedisError as e:
            raise CacheError(
                message=f"Ошибка проверки существования ключа в кэше: {key}",
                details={"error": str(e)},
            )

    async def clear_pattern(self, pattern: str) -> int:
        """Очистить ключи по шаблону.

        Args:
            pattern: Шаблон для поиска ключей

        Returns:
            int: Количество удаленных ключей

        Raises:
            CacheError: Ошибка при очистке ключей по шаблону
        """
        if not self._redis:
            raise CacheError("Redis не подключен")

        try:
            keys = await self._redis.keys(pattern)
            if keys:
                return await self._redis.delete(*keys)
            return 0
        except RedisError as e:
            raise CacheError(
                message=f"Ошибка очистки ключей по шаблону: {pattern}",
                details={"error": str(e)},
            )

    def get_cache_key(self, prefix: str, *args: str | int) -> str:
        """Сгенерировать ключ для кэша.

        Args:
            prefix: Префикс ключа
            *args: Аргументы для составления ключа

        Returns:
            str: Сгенерированный ключ для кэша
        """
        if not args:
            return prefix
        return f"{prefix}:{':'.join(str(arg) for arg in args)}"
