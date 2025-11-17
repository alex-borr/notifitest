"""Конфигурация приложения."""

from functools import lru_cache

from pydantic import ConfigDict, Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки приложения."""

    # Настройки базы данных
    database_url: str = Field(
        default="postgres://notifitest:notifitest@localhost:5433/notifitest",
        description="URL для подключения к PostgreSQL",
    )

    # Настройки Redis
    redis_url: str = Field(
        default="redis://localhost:6380/0", description="URL для подключения к Redis"
    )

    # Настройки JWT
    secret_key: str = Field(
        description="Секретный ключ для JWT токенов (обязательная переменная окружения)"
    )
    algorithm: str = Field(default="HS256", description="Алгоритм шифрования JWT")
    access_token_expire_minutes: int = Field(
        default=30, description="Время жизни access токена в минутах"
    )
    refresh_token_expire_days: int = Field(
        default=7, description="Время жизни refresh токена в днях"
    )

    # Настройки приложения
    app_name: str = Field(default="NotifiTest", description="Название приложения")
    debug: bool = Field(default=False, description="Режим отладки")
    host: str = Field(default="0.0.0.0", description="Хост для запуска сервера")
    port: int = Field(default=8007, description="Порт для запуска сервера")

    # Настройки кэширования
    cache_ttl_seconds: int = Field(
        default=300, description="Время жизни кэша в секундах"
    )

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    """Получить экземпляр настроек приложения.

    Использует lru_cache для создания singleton инстанса.
    Настройки загружаются один раз при первом вызове.

    Returns:
        Settings: Настройки приложения
    """
    return Settings()
