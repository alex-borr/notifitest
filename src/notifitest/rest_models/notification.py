"""Pydantic модели для уведомлений."""

from pydantic import BaseModel, ConfigDict, Field

from notifitest.models.notification import NotificationType


class NotificationCreateRequest(BaseModel):
    """Модель для запроса создания уведомления."""

    type: NotificationType = Field(..., description="Тип уведомления")
    text: str = Field(
        ..., min_length=1, max_length=1000, description="Текст уведомления"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"type": "like", "text": "Ваш пост понравился пользователю"}
        }
    )


class NotificationResponse(BaseModel):
    """Модель для ответа с уведомлением."""

    id: int = Field(..., description="ID уведомления")
    type: NotificationType = Field(..., description="Тип уведомления")
    text: str = Field(..., description="Текст уведомления")
    created_at: str = Field(..., description="Время создания")
    user_info: "UserInfo" = Field(..., description="Информация о пользователе")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "user_id": 1,
                "type": "like",
                "text": "Ваш пост понравился пользователю",
                "created_at": "2023-01-01T00:00:00Z",
                "user_info": {
                    "id": 1,
                    "username": "john_doe",
                    "avatar_url": "https://example.com/default-avatar.png",
                },
            }
        }
    )


class NotificationListResponse(BaseModel):
    """Модель для ответа со списком уведомлений."""

    notifications: list[NotificationResponse] = Field(
        ..., description="Список уведомлений"
    )
    total: int = Field(..., description="Общее количество уведомлений")
    limit: int = Field(..., description="Лимит уведомлений на странице")
    offset: int = Field(..., description="Смещение")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "notifications": [
                    {
                        "id": 1,
                        "user_id": 1,
                        "type": "like",
                        "text": "Ваш пост понравился пользователю",
                        "created_at": "2023-01-01T00:00:00Z",
                        "user_info": {
                            "id": 1,
                            "username": "john_doe",
                            "avatar_url": "https://example.com/default-avatar.png",
                        },
                    }
                ],
                "total": 1,
                "limit": 10,
                "offset": 0,
            }
        }
    )


class UserInfo(BaseModel):
    """Модель для информации о пользователе в уведомлении."""

    id: int = Field(..., description="ID пользователя")
    username: str = Field(..., description="Имя пользователя")
    avatar_url: str = Field(..., description="URL аватара")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "username": "john_doe",
                "avatar_url": "https://example.com/default-avatar.png",
            }
        }
    )
