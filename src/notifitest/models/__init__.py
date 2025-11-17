"""Модели данных для Tortoise ORM."""

from notifitest.models.notification import Notification, NotificationType
from notifitest.models.user import User

__all__ = ["User", "Notification", "NotificationType"]
