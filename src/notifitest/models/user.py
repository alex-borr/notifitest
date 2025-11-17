"""Модель пользователя."""

from datetime import datetime
from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.models import Model

if TYPE_CHECKING:
    from notifitest.models.notification import Notification


class User(Model):
    """Модель пользователя в базе данных."""

    id: int = fields.IntField(primary_key=True, description="ID пользователя")
    username: str = fields.CharField(
        max_length=50, unique=True, description="Имя пользователя"
    )
    password_hash: str = fields.CharField(max_length=255, description="Хеш пароля")
    avatar_url: str = fields.CharField(
        max_length=255,
        default="https://example.com/default-avatar.png",
        description="URL аватара пользователя",
    )
    created_at: datetime = fields.DatetimeField(
        auto_now_add=True, description="Время создания пользователя"
    )
    updated_at: datetime = fields.DatetimeField(
        auto_now=True, description="Время обновления пользователя"
    )

    # Связь с уведомлениями
    notifications: fields.ReverseRelation["Notification"]

    def __str__(self) -> str:
        """Строковое представление пользователя."""
        return f"User(id={self.id}, username={self.username})"

    class Meta:
        """Мета-класс модели."""

        table = "users"
        table_description = "Пользователи системы"

    class PydanticMeta:
        """Настройки Pydantic для модели."""

        exclude = ["password_hash"]
