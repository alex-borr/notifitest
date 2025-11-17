"""Кастомные исключения приложения."""

from typing import Any

from fastapi import status


class BaseCustomException(Exception):
    """Базовое кастомное исключение."""

    def __init__(
        self,
        message: str,
        error_code: str = "internal_error",
        details: dict[str, Any] | None = None,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ) -> None:
        """Инициализация исключения."""
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(BaseCustomException):
    """Ошибка валидации данных."""

    def __init__(
        self,
        message: str = "Ошибка валидации данных",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="validation_error",
            details=details,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


class AuthenticationError(BaseCustomException):
    """Ошибка аутентификации."""

    def __init__(
        self,
        message: str = "Ошибка аутентификации",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="authentication_error",
            details=details,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class AuthorizationError(BaseCustomException):
    """Ошибка авторизации (доступ запрещен)."""

    def __init__(
        self, message: str = "Доступ запрещен", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="authorization_error",
            details=details,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class NotFoundError(BaseCustomException):
    """Ресурс не найден."""

    def __init__(
        self, message: str = "Ресурс не найден", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="not_found_error",
            details=details,
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ConflictError(BaseCustomException):
    """Конфликт данных (например, дубликат)."""

    def __init__(
        self, message: str = "Конфликт данных", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="conflict_error",
            details=details,
            status_code=status.HTTP_409_CONFLICT,
        )


class DatabaseError(BaseCustomException):
    """Ошибка базы данных."""

    def __init__(
        self, message: str = "Ошибка базы данных", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="database_error",
            details=details,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


class CacheError(BaseCustomException):
    """Ошибка кэша."""

    def __init__(
        self, message: str = "Ошибка кэша", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="cache_error",
            details=details,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


class TokenError(BaseCustomException):
    """Ошибка токена."""

    def __init__(
        self, message: str = "Ошибка токена", details: dict[str, Any] | None = None
    ) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=message,
            error_code="token_error",
            details=details,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class NotificationAccessError(AuthorizationError):
    """Ошибка доступа к уведомлению другого пользователя."""

    def __init__(self, notification_id: int, user_id: int) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=f"Доступ к уведомлению {notification_id} запрещен для пользователя {user_id}",
            details={"notification_id": notification_id, "user_id": user_id},
        )


class UserNotFoundError(NotFoundError):
    """Пользователь не найден."""

    def __init__(self, user_id: int | None = None, username: str | None = None) -> None:
        """Инициализация исключения."""
        if user_id:
            message = f"Пользователь с ID {user_id} не найден"
            details = {"user_id": user_id}
        elif username:
            message = f"Пользователь с именем '{username}' не найден"
            details = {"username": username}
        else:
            message = "Пользователь не найден"
            details = {}

        super().__init__(message=message, details=details)


class NotificationNotFoundError(NotFoundError):
    """Уведомление не найдено."""

    def __init__(self, notification_id: int) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=f"Уведомление с ID {notification_id} не найдено",
            details={"notification_id": notification_id},
        )


class UserAlreadyExistsError(ConflictError):
    """Пользователь уже существует."""

    def __init__(self, username: str) -> None:
        """Инициализация исключения."""
        super().__init__(
            message=f"Пользователь с именем '{username}' уже существует",
            details={"username": username},
        )


class InvalidCredentialsError(AuthenticationError):
    """Неверные учетные данные."""

    def __init__(self) -> None:
        """Инициализация исключения."""
        super().__init__(message="Неверное имя пользователя или пароль")
