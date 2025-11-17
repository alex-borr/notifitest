"""Роутеры для аутентификации."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from notifitest.models import User
from notifitest.rest_models.auth import (
    RefreshTokenRequest,
    TokenResponse,
)
from notifitest.rest_models.auth import UserInfo as AuthUserInfo
from notifitest.rest_models.auth import (
    UserLoginRequest,
    UserRegisterRequest,
)
from notifitest.rest_models.common import ErrorResponse
from notifitest.services.auth import AuthService
from notifitest.services.dependencies import get_auth_service

router = APIRouter(prefix="/auth", tags=["Аутентификация"])
security = HTTPBearer()


async def get_current_user(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> User:
    """Зависимость для получения текущего пользователя.

    Args:
        auth_service: Сервис аутентификации
        credentials: JWT токен из заголовка Authorization

    Returns:
        User: Текущий аутентифицированный пользователь

    Raises:
        BaseCustomException: Ошибка аутентификации (обрабатывается глобальным обработчиком)
    """
    user = await auth_service.get_current_user(credentials.credentials)
    return user


@router.post(
    "/register",
    response_model=TokenResponse,
    responses={
        409: {"model": ErrorResponse, "description": "Пользователь уже существует"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Регистрация пользователя",
    description="Регистрирует нового пользователя и возвращает JWT токены",
)
async def register(
    user_data: UserRegisterRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Регистрация нового пользователя.

    Args:
        user_data: Данные для регистрации пользователя
        auth_service: Сервис аутентификации

    Returns:
        TokenResponse: JWT токены и информация о пользователе

    Raises:
        BaseCustomException: Ошибка при регистрации (обрабатывается глобальным обработчиком)
    """
    token_data = await auth_service.register_user(
        username=user_data.username, password=user_data.password
    )

    return TokenResponse(**token_data)


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Неверные учетные данные"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Вход пользователя",
    description="Аутентифицирует пользователя и возвращает JWT токены",
)
async def login(
    user_data: UserLoginRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Вход пользователя.

    Args:
        user_data: Данные для входа пользователя
        auth_service: Сервис аутентификации

    Returns:
        TokenResponse: JWT токены и информация о пользователе

    Raises:
        BaseCustomException: Ошибка при входе (обрабатывается глобальным обработчиком)
    """
    token_data = await auth_service.login_user(
        username=user_data.username, password=user_data.password
    )

    return TokenResponse(**token_data)


@router.post(
    "/refresh",
    response_model=dict,
    responses={
        401: {"model": ErrorResponse, "description": "Неверный или просроченный токен"},
        422: {"model": ErrorResponse, "description": "Ошибка валидации"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Обновление access токена",
    description="Обновляет access токен с помощью refresh токена",
)
async def refresh_token(
    token_data: RefreshTokenRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict:
    """Обновление access токена.

    Args:
        token_data: Refresh токен для обновления
        auth_service: Сервис аутентификации

    Returns:
        dict: Новый access токен

    Raises:
        BaseCustomException: Ошибка при обновлении токена (обрабатывается глобальным обработчиком)
    """
    new_token_data = await auth_service.refresh_access_token(
        refresh_token=token_data.refresh_token
    )

    return new_token_data


@router.get(
    "/me",
    response_model=AuthUserInfo,
    responses={
        401: {"model": ErrorResponse, "description": "Неавторизованный доступ"},
        500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
    },
    summary="Получение информации о текущем пользователе",
    description="Возвращает информацию о текущем аутентифицированном пользователе",
)
async def get_current_user_info(
    current_user: Annotated[User, Depends(get_current_user)],
) -> AuthUserInfo:
    """Получение информации о текущем пользователе.

    Args:
        current_user: Текущий аутентифицированный пользователь

    Returns:
        AuthUserInfo: Информация о пользователе
    """
    return AuthUserInfo(
        id=current_user.id,
        username=current_user.username,
        avatar_url=current_user.avatar_url,
        created_at=current_user.created_at.isoformat(),
    )
