"""Конфигурация тестов с транзакционной изоляцией для Hypothesis."""

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from tortoise import Tortoise

from notifitest.main import app
from notifitest.models import Notification, User


@pytest_asyncio.fixture(scope="session", autouse=True)
async def init_test_db():
    """Инициализация тестовой базы данных для всей сессии."""
    # Используем in-memory SQLite для тестов
    test_db_url = "sqlite://:memory:"

    await Tortoise.init(db_url=test_db_url, modules={"models": ["notifitest.models"]})
    await Tortoise.generate_schemas(safe=True)

    yield

    await Tortoise.close_connections()


async def cleanup_db():
    """Вспомогательная функция для очистки БД."""
    await Notification.all().delete()
    await User.all().delete()


@pytest_asyncio.fixture(scope="function")
async def test_client() -> AsyncGenerator[AsyncClient, None]:
    """
    Создаёт HTTP-клиент для тестирования приложения.

    ВАЖНО: Эта фикстура выполняется один раз на тестовую функцию,
    а не на каждый пример Hypothesis. Для очистки между примерами
    используйте явный вызов cleanup_db() в тестах.
    """
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest.fixture
def hypothesis_cleanup():
    """
    Возвращает функцию очистки для использования в Hypothesis тестах.

    Использование:
        @given(username=st.text())
        async def test_something(test_client, hypothesis_cleanup, username):
            await hypothesis_cleanup()  # Явная очистка перед каждым примером
            ...
    """
    return cleanup_db
