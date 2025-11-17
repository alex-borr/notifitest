"""Pydantic модели для аутентификации."""

from pydantic import BaseModel, ConfigDict, Field


class UserRegisterRequest(BaseModel):
    """Модель для запроса регистрации пользователя."""

    username: str = Field(
        ..., min_length=3, max_length=50, description="Имя пользователя"
    )
    password: str = Field(
        ..., min_length=6, max_length=100, description="Пароль пользователя"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"username": "john_doe", "password": "secure_password123"}
        }
    )


class UserLoginRequest(BaseModel):
    """Модель для запроса входа пользователя."""

    username: str = Field(..., description="Имя пользователя")
    password: str = Field(..., description="Пароль пользователя")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"username": "john_doe", "password": "secure_password123"}
        }
    )


class TokenResponse(BaseModel):
    """Модель для ответа с токенами."""

    user_id: int = Field(..., description="ID пользователя")
    access_token: str = Field(..., description="Access токен")
    refresh_token: str = Field(..., description="Refresh токен")
    token_type: str = Field(default="bearer", description="Тип токена")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": 1,
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "bearer",
            }
        }
    )


class RefreshTokenRequest(BaseModel):
    """Модель для запроса обновления токена."""

    refresh_token: str = Field(..., description="Refresh токен")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."}
        }
    )


class UserInfo(BaseModel):
    """Модель для информации о пользователе."""

    id: int = Field(..., description="ID пользователя")
    username: str = Field(..., description="Имя пользователя")
    avatar_url: str = Field(..., description="URL аватара")
    created_at: str = Field(..., description="Время создания")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "username": "john_doe",
                "avatar_url": "https://example.com/default-avatar.png",
                "created_at": "2023-01-01T00:00:00Z",
            }
        }
    )
