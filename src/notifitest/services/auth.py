"""Сервис для аутентификации и работы с JWT токенами."""

import hashlib
import time
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import bcrypt
from jose import JWTError, jwt

from notifitest.exceptions import (
    AuthenticationError,
    InvalidCredentialsError,
    TokenError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from notifitest.models import User

if TYPE_CHECKING:
    from notifitest.config import Settings


class AuthService:
    """Сервис для аутентификации пользователей."""

    def __init__(self, settings: "Settings") -> None:
        """Инициализация сервиса аутентификации.

        Args:
            settings: Настройки приложения
        """
        self.settings = settings

    def _prepare_password_for_hashing(self, password: str) -> bytes:
        """Подготавливает пароль для хеширования bcrypt.

        bcrypt имеет ограничение на длину входных данных в 72 байта.
        Пароли длиннее 72 символов будут обрезаны, что снижает энтропию.
        SHA-256 используется для обхода этого ограничения:
        - Любой пароль преобразуется в 32-байтный хеш (256 бит)
        - Это гарантирует, что все пароли укладываются в лимит bcrypt
        - При этом сохраняется полная энтропия длинных паролей

        Args:
            password: Пароль в открытом виде

        Returns:
            bytes: Подготовленные байты пароля для хеширования (32 байта)
        """
        password_bytes = password.encode("utf-8")
        # Хешируем пароль через SHA-256 для обхода ограничения bcrypt в 72 байта
        return hashlib.sha256(password_bytes).digest()

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Проверить пароль.

        Args:
            plain_password: Пароль в открытом виде
            hashed_password: Хешированный пароль

        Returns:
            True если пароль верный, иначе False
        """
        # Подготавливаем пароль для хеширования
        password_bytes = self._prepare_password_for_hashing(plain_password)
        hash_bytes = hashed_password.encode("utf-8")

        # Проверяем пароль с помощью bcrypt
        return bcrypt.checkpw(password_bytes, hash_bytes)

    def get_password_hash(self, password: str) -> str:
        """Получить хеш пароля.

        Args:
            password: Пароль в открытом виде

        Returns:
            Хешированный пароль
        """
        # Подготавливаем пароль для хеширования
        password_bytes = self._prepare_password_for_hashing(password)
        salt = bcrypt.gensalt()
        hash_bytes = bcrypt.hashpw(password_bytes, salt)

        # Возвращаем как строку
        return hash_bytes.decode("utf-8")

    def create_access_token(
        self, data: dict[str, Any], expires_delta: timedelta | None = None
    ) -> str:
        """Создать access токен.

        Args:
            data: Данные для кодирования в токене
            expires_delta: Опциональное время жизни токена

        Returns:
            Закодированный JWT токен
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(UTC) + expires_delta
        else:
            expire = datetime.now(UTC) + timedelta(
                minutes=self.settings.access_token_expire_minutes
            )

        # Добавляем уникальный идентификатор времени с микросекундами для гарантии уникальности токена
        to_encode.update(
            {
                "exp": expire,
                "type": "access",
                "iat": time.time(),  # Время создания с микросекундами
            }
        )
        encoded_jwt = jwt.encode(
            to_encode, self.settings.secret_key, algorithm=self.settings.algorithm
        )
        return encoded_jwt

    def create_refresh_token(
        self, data: dict[str, Any], expires_delta: timedelta | None = None
    ) -> str:
        """Создать refresh токен.

        Args:
            data: Данные для кодирования в токене
            expires_delta: Опциональное время жизни токена

        Returns:
            Закодированный JWT токен
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(UTC) + expires_delta
        else:
            expire = datetime.now(UTC) + timedelta(
                days=self.settings.refresh_token_expire_days
            )

        # Добавляем уникальный идентификатор времени с микросекундами для гарантии уникальности токена
        to_encode.update(
            {
                "exp": expire,
                "type": "refresh",
                "iat": time.time(),  # Время создания с микросекундами
            }
        )
        encoded_jwt = jwt.encode(
            to_encode, self.settings.secret_key, algorithm=self.settings.algorithm
        )
        return encoded_jwt

    async def decode_token(
        self, token: str, token_type: str = "access"
    ) -> dict[str, Any]:
        """Декодировать токен.

        Args:
            token: JWT токен для декодирования
            token_type: Тип токена (access или refresh)

        Returns:
            dict[str, Any]: Декодированные данные токена

        Raises:
            TokenError: Ошибка при декодировании токена
        """
        try:
            payload = jwt.decode(
                token, self.settings.secret_key, algorithms=[self.settings.algorithm]
            )

            # Проверка типа токена
            if payload.get("type") != token_type:
                raise TokenError(f"Неверный тип токена. Ожидался: {token_type}")

            # Проверка срока действия
            exp = payload.get("exp")
            if exp is None or datetime.fromtimestamp(exp, tz=UTC) < datetime.now(UTC):
                raise TokenError("Срок действия токена истек")

            return payload
        except JWTError as e:
            raise TokenError(f"Ошибка декодирования токена: {str(e)}")

    async def get_current_user(self, token: str) -> User:
        """Получить текущего пользователя по токену.

        Args:
            token: JWT access токен

        Returns:
            User: Объект пользователя

        Raises:
            AuthenticationError: Ошибка аутентификации при неверных данных в токене
            UserNotFoundError: Пользователь не найден по ID из токена
        """
        payload = await self.decode_token(token, "access")
        user_id: int = payload.get("sub")

        if user_id is None:
            raise AuthenticationError("Неверные данные в токене")

        user = await User.get_or_none(id=user_id)
        if user is None:
            raise UserNotFoundError(user_id=user_id)

        return user

    async def register_user(self, username: str, password: str) -> dict[str, Any]:
        """Зарегистрировать нового пользователя и вернуть токены.

        Args:
            username: Имя пользователя
            password: Пароль пользователя

        Returns:
            dict[str, Any]: Словарь с токенами и информацией о пользователе

        Raises:
            UserAlreadyExistsError: Пользователь с таким именем уже существует
        """
        # Проверка существования пользователя
        existing_user = await User.get_or_none(username=username)
        if existing_user:
            raise UserAlreadyExistsError(username)

        # Создание нового пользователя
        password_hash = self.get_password_hash(password)
        user = await User.create(username=username, password_hash=password_hash)

        # Создание токенов
        access_token = self.create_access_token(data={"sub": str(user.id)})
        refresh_token = self.create_refresh_token(data={"sub": str(user.id)})

        return {
            "user_id": user.id,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def authenticate_user(self, username: str, password: str) -> User | None:
        """Аутентифицировать пользователя.

        Args:
            username: Имя пользователя
            password: Пароль пользователя

        Returns:
            User | None: Объект пользователя при успешной аутентификации, иначе None
        """
        user = await User.get_or_none(username=username)
        if not user:
            return None

        if not self.verify_password(password, user.password_hash):
            return None

        return user

    async def login_user(self, username: str, password: str) -> dict[str, Any]:
        """Войти пользователя и вернуть токены.

        Args:
            username: Имя пользователя
            password: Пароль пользователя

        Returns:
            dict[str, Any]: Словарь с токенами и информацией о пользователе

        Raises:
            InvalidCredentialsError: Неверные учетные данные
        """
        user = await self.authenticate_user(username, password)
        if not user:
            raise InvalidCredentialsError()

        # Создание токенов
        access_token = self.create_access_token(data={"sub": str(user.id)})
        refresh_token = self.create_refresh_token(data={"sub": str(user.id)})

        return {
            "user_id": user.id,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def refresh_access_token(self, refresh_token: str) -> dict[str, Any]:
        """Обновить access токен.

        Args:
            refresh_token: Refresh токен для обновления access токена

        Returns:
            dict[str, Any]: Словарь с новым access токеном

        Raises:
            TokenError: Ошибка при декодировании refresh токена
            UserNotFoundError: Пользователь не найден
        """
        payload = await self.decode_token(refresh_token, "refresh")
        user_id: int = payload.get("sub")

        if user_id is None:
            raise TokenError("Неверные данные в refresh токене")

        # Проверка существования пользователя
        user = await User.get_or_none(id=user_id)
        if not user:
            raise UserNotFoundError(user_id=user_id)

        # Создание нового access токена
        access_token = self.create_access_token(data={"sub": str(user.id)})

        return {"access_token": access_token, "token_type": "bearer"}
