"""Сервис для работы с уведомлениями."""

import logging
from typing import Any

from tortoise.exceptions import IntegrityError

from notifitest.db_services.cache import CacheService
from notifitest.exceptions import (
    CacheError,
    DatabaseError,
    NotificationAccessError,
    NotificationNotFoundError,
)
from notifitest.models import Notification, NotificationType, User


class NotificationService:
    """Сервис для управления уведомлениями."""

    def __init__(self, cache_service: CacheService) -> None:
        """Инициализация сервиса уведомлений.

        Args:
            cache_service: Сервис для работы с кэшем
        """
        self.cache_service = cache_service
        self.cache_prefix = "notification"
        self.logger = logging.getLogger(__name__)

    async def create_notification(
        self, user: User, notification_type: NotificationType, text: str
    ) -> Notification:
        """Создать новое уведомление.

        Args:
            user: Пользователь, для которого создается уведомление
            notification_type: Тип уведомления
            text: Текст уведомления

        Returns:
            Созданное уведомление

        Raises:
            DatabaseError: Ошибка при создании уведомления в базе данных
        """
        try:
            notification = await Notification.create(
                user=user, type=notification_type, text=text
            )

            # Очистка кэша уведомлений пользователя
            await self.clear_user_notifications_cache(user.id)

            return notification
        except IntegrityError as e:
            raise DatabaseError(
                message="Ошибка создания уведомления", details={"error": str(e)}
            )

    async def get_user_notifications(
        self, user: User, limit: int = 10, offset: int = 0
    ) -> dict[str, Any]:
        """Получить уведомления пользователя с пагинацией.

        Args:
            user: Пользователь, чьи уведомления нужно получить
            limit: Лимит уведомлений на странице
            offset: Смещение от начала

        Returns:
            Словарь с уведомлениями и мета-информацией о пагинации

        Raises:
            DatabaseError: Ошибка при получении уведомлений из базы данных
        """
        # Проверка кэша
        cache_key = self.cache_service.get_cache_key(
            self.cache_prefix, "user", user.id, "list", limit, offset
        )

        try:
            cached_result = await self.cache_service.get(cache_key)
            if cached_result:
                return cached_result
        except CacheError as e:
            # Логируем ошибку кэша и продолжаем без кэша
            self.logger.warning(f"Ошибка кэша при получении уведомлений: {e}")

        try:
            # Получение уведомлений из базы данных
            notifications_query = Notification.filter(user=user).order_by("-created_at")
            total = await notifications_query.count()
            notifications = (
                await notifications_query.offset(offset)
                .limit(limit)
                .prefetch_related("user")
            )

            # Формирование ответа
            notifications_data = []
            for notification in notifications:
                notifications_data.append(
                    {
                        "id": notification.id,
                        "type": notification.type,
                        "text": notification.text,
                        "created_at": notification.created_at.isoformat(),
                        "user_info": {
                            "id": notification.user.id,
                            "username": notification.user.username,
                            "avatar_url": notification.user.avatar_url,
                        },
                    }
                )

            result = {
                "notifications": notifications_data,
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_next": offset + limit < total,
                "has_prev": offset > 0,
            }

            # Сохранение в кэш
            try:
                await self.cache_service.set(cache_key, result)
            except CacheError as e:
                # Логируем ошибку кэша и продолжаем без кэша
                self.logger.warning(f"Ошибка кэша при сохранении уведомлений: {e}")

            return result

        except Exception as e:
            raise DatabaseError(
                message="Ошибка получения уведомлений", details={"error": str(e)}
            )

    async def get_notification_by_id(
        self, notification_id: int, user: User
    ) -> Notification:
        """Получить уведомление по ID с проверкой доступа.

        Args:
            notification_id: ID уведомления
            user: Пользователь, запрашивающий уведомление

        Returns:
            Notification: Объект уведомления

        Raises:
            NotificationNotFoundError: Уведомление не найдено
            NotificationAccessError: Нет доступа к чужому уведомлению
            DatabaseError: Ошибка при работе с базой данных
        """
        try:
            notification = await Notification.get_or_none(
                id=notification_id
            ).prefetch_related("user")

            if not notification:
                raise NotificationNotFoundError(notification_id)

            # Проверка доступа: пользователь может получать только свои уведомления
            if notification.user_id != user.id:
                raise NotificationAccessError(notification_id, user.id)

            return notification

        except NotificationNotFoundError:
            raise
        except NotificationAccessError:
            raise
        except Exception as e:
            raise DatabaseError(
                message="Ошибка получения уведомления", details={"error": str(e)}
            )

    async def delete_notification(self, notification_id: int, user: User) -> bool:
        """Удалить уведомление с проверкой доступа.

        Args:
            notification_id: ID уведомления для удаления
            user: Пользователь, удаляющий уведомление

        Returns:
            bool: True если уведомление успешно удалено

        Raises:
            NotificationNotFoundError: Уведомление не найдено
            NotificationAccessError: Нет доступа к чужому уведомлению
            DatabaseError: Ошибка при работе с базой данных
        """
        try:
            # Проверка существования и прав доступа
            notification = await self.get_notification_by_id(notification_id, user)

            await notification.delete()

            # Очистка кэша уведомлений пользователя
            await self.clear_user_notifications_cache(user.id)

            return True

        except (NotificationNotFoundError, NotificationAccessError):
            raise
        except Exception as e:
            raise DatabaseError(
                message="Ошибка удаления уведомления", details={"error": str(e)}
            )

    async def delete_all_user_notifications(self, user: User) -> int:
        """Удалить все уведомления пользователя.

        Args:
            user: Пользователь, чьи уведомления удаляются

        Returns:
            int: Количество удаленных уведомлений

        Raises:
            DatabaseError: Ошибка при работе с базой данных
        """
        try:
            count = await Notification.filter(user=user).delete()

            # Очистка кэша уведомлений пользователя
            await self.clear_user_notifications_cache(user.id)

            return count

        except Exception as e:
            raise DatabaseError(
                message="Ошибка удаления уведомлений пользователя",
                details={"error": str(e)},
            )

    async def get_notification_stats(self, user: User) -> dict[str, int]:
        """Получить статистику уведомлений пользователя.

        Args:
            user: Пользователь, для которого получается статистика

        Returns:
            dict[str, int]: Словарь со статистикой по типам уведомлений

        Raises:
            DatabaseError: Ошибка при работе с базой данных
        """
        # Проверка кэша
        cache_key = self.cache_service.get_cache_key(
            self.cache_prefix, "user", user.id, "stats"
        )

        try:
            cached_stats = await self.cache_service.get(cache_key)
            if cached_stats:
                return cached_stats
        except CacheError as e:
            # Логируем ошибку кэша и продолжаем без кэша
            self.logger.warning(f"Ошибка кэша при получении статистики: {e}")

        try:
            # Получение статистики из базы данных
            stats = {}
            for notification_type in NotificationType:
                count = await Notification.filter(
                    user=user, type=notification_type
                ).count()
                stats[notification_type.value] = count

            stats["total"] = await Notification.filter(user=user).count()

            # Сохранение в кэш
            try:
                await self.cache_service.set(cache_key, stats)
            except CacheError as e:
                # Логируем ошибку кэша и продолжаем без кэша
                self.logger.warning(f"Ошибка кэша при сохранении статистики: {e}")

            return stats

        except Exception as e:
            raise DatabaseError(
                message="Ошибка получения статистики уведомлений",
                details={"error": str(e)},
            )

    async def clear_user_notifications_cache(self, user_id: int) -> None:
        """Очистить кэш уведомлений пользователя.

        Args:
            user_id: ID пользователя, чей кэш нужно очистить
        """
        try:
            pattern = self.cache_service.get_cache_key(
                self.cache_prefix, "user", user_id, "*"
            )
            await self.cache_service.clear_pattern(pattern)
        except CacheError as e:
            # Логируем ошибку кэша
            self.logger.warning(f"Ошибка кэша при очистке: {e}")
