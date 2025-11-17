"""Роутеры для управления уведомлениями."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer

from notifitest.models import User
from notifitest.rest_models.common import ErrorResponse, SuccessResponse
from notifitest.rest_models.notification import (
    NotificationCreateRequest,
    NotificationListResponse,
    NotificationResponse,
)
from notifitest.routers.auth import get_current_user
from notifitest.services.dependencies import get_notification_service
from notifitest.services.notification import NotificationService

router = APIRouter(prefix="/notifications", tags=["Уведомления"])
security = HTTPBearer()


@router.post(
    "/",
    response_model=NotificationResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Создание уведомления",
    description="Создает новое уведомление для текущего пользователя",
)
async def create_notification(
    notification_data: NotificationCreateRequest,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
) -> NotificationResponse:
    """Создание нового уведомления.

    Args:
        notification_data: Данные для создания уведомления
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь

    Returns:
        NotificationResponse: Созданное уведомление

    Raises:
        BaseCustomException: Ошибка при создании уведомления (обрабатывается глобальным обработчиком)
    """
    notification = await notification_service.create_notification(
        user=current_user,
        notification_type=notification_data.type,
        text=notification_data.text,
    )

    return NotificationResponse(
        id=notification.id,
        type=notification.type,
        text=notification.text,
        created_at=notification.created_at.isoformat(),
        user_info={
            "id": current_user.id,
            "username": current_user.username,
            "avatar_url": current_user.avatar_url,
        },
    )


@router.get(
    "/",
    response_model=NotificationListResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Получение списка уведомлений",
    description="Возвращает список уведомлений текущего пользователя с пагинацией",
)
async def get_notifications(
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(10, ge=1, le=100, description="Лимит уведомлений на странице"),
    offset: int = Query(0, ge=0, description="Смещение от начала"),
) -> NotificationListResponse:
    """Получение списка уведомлений пользователя.

    Args:
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь
        limit: Лимит уведомлений на странице
        offset: Смещение от начала

    Returns:
        NotificationListResponse: Список уведомлений с пагинацией

    Raises:
        BaseCustomException: Ошибка при получении уведомлений (обрабатывается глобальным обработчиком)
    """
    result = await notification_service.get_user_notifications(
        user=current_user, limit=limit, offset=offset
    )

    return NotificationListResponse(
        notifications=result["notifications"],
        total=result["total"],
        limit=result["limit"],
        offset=result["offset"],
    )


@router.get(
    "/{notification_id}",
    response_model=NotificationResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        403: {"model": ErrorResponse, "description": "Доступ запрещен"},
        404: {"model": ErrorResponse, "description": "Уведомление не найдено"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Получение уведомления по ID",
    description="Возвращает уведомление по его ID (только свои уведомления)",
)
async def get_notification(
    notification_id: int,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
) -> NotificationResponse:
    """Получение уведомления по ID.

    Args:
        notification_id: ID уведомления
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь

    Returns:
        NotificationResponse: Уведомление

    Raises:
        BaseCustomException: Ошибка при получении уведомления (обрабатывается глобальным обработчиком)
    """
    notification = await notification_service.get_notification_by_id(
        notification_id=notification_id, user=current_user
    )

    return NotificationResponse(
        id=notification.id,
        type=notification.type,
        text=notification.text,
        created_at=notification.created_at.isoformat(),
        user_info={
            "id": notification.user.id,
            "username": notification.user.username,
            "avatar_url": notification.user.avatar_url,
        },
    )


@router.delete(
    "/{notification_id}",
    response_model=SuccessResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        403: {"model": ErrorResponse, "description": "Доступ запрещен"},
        404: {"model": ErrorResponse, "description": "Уведомление не найдено"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Удаление уведомления",
    description="Удаляет уведомление по его ID (только свои уведомления)",
)
async def delete_notification(
    notification_id: int,
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse:
    """Удаление уведомления.

    Args:
        notification_id: ID уведомления для удаления
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь

    Returns:
        SuccessResponse: Результат удаления

    Raises:
        BaseCustomException: Ошибка при удалении уведомления (обрабатывается глобальным обработчиком)
    """
    await notification_service.delete_notification(
        notification_id=notification_id, user=current_user
    )

    return SuccessResponse(
        message="Уведомление успешно удалено", data={"notification_id": notification_id}
    )


@router.delete(
    "/",
    response_model=SuccessResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Удаление всех уведомлений",
    description="Удаляет все уведомления текущего пользователя",
)
async def delete_all_notifications(
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
) -> SuccessResponse:
    """Удаление всех уведомлений пользователя.

    Args:
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь

    Returns:
        SuccessResponse: Результат удаления

    Raises:
        BaseCustomException: Ошибка при удалении уведомлений (обрабатывается глобальным обработчиком)
    """
    count = await notification_service.delete_all_user_notifications(user=current_user)

    return SuccessResponse(
        message=f"Удалено {count} уведомлений", data={"deleted_count": count}
    )


@router.get(
    "/stats/summary",
    response_model=dict,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Получение статистики уведомлений",
    description="Возвращает статистику уведомлений текущего пользователя",
)
async def get_notification_stats(
    notification_service: Annotated[
        NotificationService, Depends(get_notification_service)
    ],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    """Получение статистики уведомлений.

    Args:
        notification_service: Сервис уведомлений
        current_user: Текущий аутентифицированный пользователь

    Returns:
        dict: Статистика уведомлений

    Raises:
        BaseCustomException: Ошибка при получении статистики (обрабатывается глобальным обработчиком)
    """
    stats = await notification_service.get_notification_stats(user=current_user)
    return stats
