"""Общие Pydantic модели для ответов."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    """Модель для ответа с ошибкой."""

    error: str = Field(..., description="Тип ошибки")
    message: str = Field(..., description="Сообщение об ошибке")
    details: dict[str, Any] | None = Field(None, description="Детали ошибки")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "validation_error",
                "message": "Неверные данные запроса",
                "details": {"username": "Имя пользователя обязательно"},
            }
        }
    )


class SuccessResponse(BaseModel):
    """Модель для успешного ответа."""

    success: bool = Field(default=True, description="Флаг успеха")
    message: str = Field(..., description="Сообщение об успехе")
    data: dict[str, Any] | None = Field(None, description="Данные ответа")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Операция выполнена успешно",
                "data": {"id": 1},
            }
        }
    )


class PaginatedResponse(BaseModel):
    """Базовая модель для пагинированных ответов."""

    total: int = Field(..., description="Общее количество элементов")
    limit: int = Field(..., description="Лимит элементов на странице")
    offset: int = Field(..., description="Смещение")
    has_next: bool = Field(..., description="Есть ли следующая страница")
    has_prev: bool = Field(..., description="Есть ли предыдущая страница")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 100,
                "limit": 10,
                "offset": 0,
                "has_next": True,
                "has_prev": False,
            }
        }
    )
