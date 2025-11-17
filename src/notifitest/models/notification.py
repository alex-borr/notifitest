"""Модель уведомления."""

from datetime import datetime
from enum import Enum

from tortoise import fields
from tortoise.models import Model

from notifitest.models.user import User


class NotificationType(str, Enum):
    """Типы уведомлений."""

    LIKE = "like"
    COMMENT = "comment"
    REPOST = "repost"


class Notification(Model):
    """Модель уведомления в базе данных."""

    id: int = fields.IntField(primary_key=True, description="ID уведомления")
    user: fields.ForeignKeyRelation[User] = fields.ForeignKeyField(
        "models.User",
        related_name="notifications",
        description="Пользователь, которому принадлежит уведомление",
        db_index=True,  # Индекс для быстрого поиска по user_id
    )
    type: str = fields.CharEnumField(NotificationType, description="Тип уведомления")
    text: str = fields.TextField(description="Текст уведомления")
    created_at: datetime = fields.DatetimeField(
        auto_now_add=True,
        description="Время создания уведомления",
        db_index=True,  # Индекс для быстрой сортировки по дате
    )
    updated_at: datetime = fields.DatetimeField(
        auto_now=True, description="Время обновления уведомления"
    )

    def __str__(self) -> str:
        """Строковое представление уведомления."""
        return f"Notification(id={self.id}, type={self.type}, user_id={self.user_id})"

    class Meta:
        """Мета-класс модели."""

        table = "notifications"
        table_description = "Уведомления пользователей"
        ordering = ["-created_at"]

    class PydanticMeta:
        """Настройки Pydantic для модели."""

        include = ["id", "user_id", "type", "text", "created_at"]
