"""Сервис для работы с базой данных."""

from typing import TYPE_CHECKING, Any

from tortoise import Tortoise, connections
from tortoise.exceptions import DBConnectionError, OperationalError

from notifitest.exceptions import DatabaseError

if TYPE_CHECKING:
    from notifitest.config import Settings


class DatabaseService:
    """Сервис для управления подключением к базе данных."""

    def __init__(self, settings: "Settings") -> None:
        self.settings = settings

    async def init_db(self) -> None:
        """Инициализация базы данных.

        Raises:
            DatabaseError: Ошибка при подключении или инициализации базы данных
        """
        try:
            await Tortoise.init(
                db_url=self.settings.database_url,
                modules={"models": ["notifitest.models"]},
            )
            await Tortoise.generate_schemas()
        except (DBConnectionError, OperationalError) as e:
            raise DatabaseError(
                message="Ошибка подключения к базе данных", details={"error": str(e)}
            )
        except Exception as e:
            raise DatabaseError(
                message="Ошибка инициализации базы данных", details={"error": str(e)}
            )

    async def close_db(self) -> None:
        """Закрытие соединения с базой данных.

        Raises:
            DatabaseError: Ошибка при закрытии соединения с базой данных
        """
        try:
            await Tortoise.close_connections()
        except Exception as e:
            raise DatabaseError(
                message="Ошибка закрытия соединения с базой данных",
                details={"error": str(e)},
            )

    async def health_check(self) -> dict[str, Any]:
        """Проверка здоровья базы данных.

        Returns:
            dict[str, Any]: Информация о состоянии базы данных
        """
        try:
            # Простая проверка подключения через выполнение запроса
            conn = connections.get("default")
            await conn.execute_query("SELECT 1")

            return {
                "status": "healthy",
                "database": "connected",
                "details": "Database connection is working",
            }
        except Exception as e:
            return {"status": "unhealthy", "database": "disconnected", "error": str(e)}
