"""Pydantic модели для валидации данных."""

from notifitest.rest_models.auth import (
    RefreshTokenRequest,
    TokenResponse,
)
from notifitest.rest_models.auth import UserInfo as AuthUserInfo
from notifitest.rest_models.auth import (
    UserLoginRequest,
    UserRegisterRequest,
)
from notifitest.rest_models.common import (
    ErrorResponse,
    PaginatedResponse,
    SuccessResponse,
)
from notifitest.rest_models.notification import (
    NotificationCreateRequest,
    NotificationListResponse,
    NotificationResponse,
)
from notifitest.rest_models.notification import UserInfo as NotificationUserInfo

__all__ = [
    # Auth models
    "UserRegisterRequest",
    "UserLoginRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "AuthUserInfo",
    # Notification models
    "NotificationCreateRequest",
    "NotificationResponse",
    "NotificationListResponse",
    "NotificationUserInfo",
    # Common models
    "ErrorResponse",
    "SuccessResponse",
    "PaginatedResponse",
]
