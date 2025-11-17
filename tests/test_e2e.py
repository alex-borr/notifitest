"""E2E тесты с использованием hypothesis.strategies.composite."""

import httpx
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from notifitest.models.notification import NotificationType


@st.composite
def valid_username(draw):
    """Стратегия для генерации валидного имени пользователя."""
    # Генерируем произвольное имя пользователя из ASCII символов
    return draw(
        st.text(
            min_size=3,
            max_size=50,
            alphabet=st.characters(min_codepoint=97, max_codepoint=122),
        )
    )


@st.composite
def valid_password(draw):
    """Стратегия для генерации валидного пароля."""
    # Генерируем пароль из ASCII символов длиной от 6 до 30 символов
    return draw(
        st.text(
            min_size=6,
            max_size=30,
            alphabet=st.characters(min_codepoint=32, max_codepoint=126),
        )
    )


@st.composite
def notification_type_strategy(draw):
    """Стратегия для генерации типа уведомления."""
    return draw(st.sampled_from([t.value for t in NotificationType]))


@st.composite
def notification_text_strategy(draw):
    """Стратегия для генерации текста уведомления."""
    # Генерируем текст без нулевых символов и других проблемных символов
    return draw(
        st.text(
            min_size=1,
            max_size=100,
            alphabet=st.characters(
                min_codepoint=32,
                max_codepoint=126,  # ASCII printable characters
                exclude_characters="\x00",  # Исключаем нулевой символ
            ),
        )
    )


@settings(
    max_examples=20,
    deadline=3000,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    username=valid_username(),
    password=valid_password(),
    notification_count=st.integers(min_value=1, max_value=3),
    notification_types=st.lists(notification_type_strategy(), min_size=1, max_size=3),
    notification_text=notification_text_strategy(),
)
@pytest.mark.asyncio
async def test_complete_user_flow(
    username: str,
    password: str,
    notification_count: int,
    notification_types: list[str],
    notification_text: str,
    test_client: httpx.AsyncClient,
    hypothesis_cleanup,  # Добавляем очистку для Hypothesis
):
    """E2E тест: полный цикл работы пользователя с уведомлениями.

    Тестирует:
    1. Регистрацию пользователя
    2. Вход в систему
    3. Создание уведомлений
    4. Получение списка уведомлений
    5. Удаление уведомлений
    6. Обновление токена
    """
    # Очищаем БД перед каждым примером Hypothesis
    await hypothesis_cleanup()

    user_data = {"username": username, "password": password}

    # Генерируем уведомления
    notifications_data = []
    for i in range(min(notification_count, len(notification_types))):
        notifications_data.append(
            {"type": notification_types[i], "text": f"{notification_text}_{i}"}
        )

    # 1. Регистрация пользователя
    register_response = await test_client.post("/api/v1/auth/register", json=user_data)
    assert register_response.status_code == 200

    register_result = register_response.json()
    assert "user_id" in register_result
    assert "access_token" in register_result
    assert "refresh_token" in register_result
    assert register_result["token_type"] == "bearer"

    user_id = register_result["user_id"]
    access_token = register_result["access_token"]
    refresh_token = register_result["refresh_token"]

    # 2. Проверка входа
    login_response = await test_client.post("/api/v1/auth/login", json=user_data)
    assert login_response.status_code == 200

    login_result = login_response.json()
    assert "access_token" in login_result
    assert "refresh_token" in login_result

    # 3. Создание уведомлений
    created_notification_ids = []
    auth_headers = {"Authorization": f"Bearer {access_token}"}

    for notification_data in notifications_data:
        create_response = await test_client.post(
            "/api/v1/notifications/", json=notification_data, headers=auth_headers
        )
        assert create_response.status_code == 200

        create_result = create_response.json()
        assert create_result["type"] == notification_data["type"]
        assert create_result["text"] == notification_data["text"]
        assert "user_info" in create_result
        assert create_result["user_info"]["id"] == user_id

        created_notification_ids.append(create_result["id"])

    # 4. Получение списка уведомлений
    list_response = await test_client.get(
        "/api/v1/notifications/", headers=auth_headers
    )
    assert list_response.status_code == 200

    list_result = list_response.json()
    assert "notifications" in list_result
    assert "total" in list_result
    assert "limit" in list_result
    assert "offset" in list_result
    assert len(list_result["notifications"]) >= len(notifications_data)

    # Проверка что все созданные уведомления есть в списке
    notification_ids_in_list = [n["id"] for n in list_result["notifications"]]
    for notification_id in created_notification_ids:
        assert notification_id in notification_ids_in_list

    # 5. Обновление токена
    refresh_response = await test_client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_response.status_code == 200

    refresh_result = refresh_response.json()
    assert "access_token" in refresh_result
    new_access_token = refresh_result["access_token"]
    assert new_access_token != access_token

    # 6. Проверка работы нового токена
    new_auth_headers = {"Authorization": f"Bearer {new_access_token}"}
    me_response = await test_client.get("/api/v1/auth/me", headers=new_auth_headers)
    assert me_response.status_code == 200

    me_result = me_response.json()
    assert me_result["username"] == user_data["username"]
    assert me_result["id"] == user_id

    # 7. Удаление уведомлений
    for notification_id in created_notification_ids:
        delete_response = await test_client.delete(
            f"/api/v1/notifications/{notification_id}", headers=new_auth_headers
        )
        assert delete_response.status_code == 200

        delete_result = delete_response.json()
        assert delete_result["success"] is True

    # 8. Проверка что уведомления удалены
    final_list_response = await test_client.get(
        "/api/v1/notifications/", headers=new_auth_headers
    )
    final_list_result = final_list_response.json()

    final_notification_ids = [n["id"] for n in final_list_result["notifications"]]
    for notification_id in created_notification_ids:
        assert notification_id not in final_notification_ids


@settings(
    max_examples=15,
    deadline=2000,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    username=valid_username(),
    password=valid_password(),
    notification_type=notification_type_strategy(),
    notification_text=notification_text_strategy(),
)
@pytest.mark.asyncio
async def test_error_scenarios(
    username: str,
    password: str,
    notification_type: str,
    notification_text: str,
    test_client: httpx.AsyncClient,
    hypothesis_cleanup,  # Добавляем очистку для Hypothesis
):
    """E2E тест: сценарии обработки ошибок.

    Тестирует:
    1. Попытку входа с неверными данными
    2. Доступ без авторизации
    3. Доступ к чужим уведомлениям
    4. Неверные данные при создании уведомления
    """
    # Очищаем БД перед каждым примером Hypothesis
    await hypothesis_cleanup()

    user1_data = {"username": username, "password": password}
    user2_data = {"username": f"{username}_2", "password": f"{password}_2"}

    # 1. Попытка входа с неверными данными
    wrong_login_response = await test_client.post(
        "/api/v1/auth/login",
        json={"username": "wrong_user", "password": "wrong_password"},
    )
    assert wrong_login_response.status_code == 401

    error_data = wrong_login_response.json()
    assert "error" in error_data
    assert "message" in error_data

    # 2. Попытка доступа без токена
    unauthorized_response = await test_client.get("/api/v1/notifications/")
    assert unauthorized_response.status_code == 403

    # 3. Регистрация двух пользователей
    user1_register = await test_client.post("/api/v1/auth/register", json=user1_data)
    user2_register = await test_client.post("/api/v1/auth/register", json=user2_data)

    assert user1_register.status_code == 200
    assert user2_register.status_code == 200

    # 4. Вход как user1 и создание уведомления
    user1_login = await test_client.post("/api/v1/auth/login", json=user1_data)
    user1_token = user1_login.json()["access_token"]

    create_response = await test_client.post(
        "/api/v1/notifications/",
        json={"type": notification_type, "text": notification_text},
        headers={"Authorization": f"Bearer {user1_token}"},
    )
    assert create_response.status_code == 200
    notification_id = create_response.json()["id"]

    # 5. Вход как user2 и попытка доступа к уведомлению user1
    user2_login = await test_client.post("/api/v1/auth/login", json=user2_data)
    user2_token = user2_login.json()["access_token"]

    forbidden_response = await test_client.get(
        f"/api/v1/notifications/{notification_id}",
        headers={"Authorization": f"Bearer {user2_token}"},
    )
    assert forbidden_response.status_code == 403

    # 6. Попытка удаления чужого уведомления
    delete_forbidden_response = await test_client.delete(
        f"/api/v1/notifications/{notification_id}",
        headers={"Authorization": f"Bearer {user2_token}"},
    )
    assert delete_forbidden_response.status_code == 403

    # 7. Попытка доступа к несуществующему уведомлению
    not_found_response = await test_client.get(
        "/api/v1/notifications/99999",
        headers={"Authorization": f"Bearer {user1_token}"},
    )
    assert not_found_response.status_code == 404


@settings(
    max_examples=15,
    deadline=2000,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    username=valid_username(),
    password=valid_password(),
    notifications=st.lists(
        st.fixed_dictionaries(
            {"type": notification_type_strategy(), "text": notification_text_strategy()}
        ),
        min_size=1,
        max_size=5,
    ),
)
@pytest.mark.asyncio
async def test_user_notification_workflow(
    username: str,
    password: str,
    notifications: list[dict],
    test_client: httpx.AsyncClient,
    hypothesis_cleanup,  # Добавляем очистку для Hypothesis
):
    """E2E тест: полный рабочий процесс пользователя с уведомлениями.

    Тестирует:
    1. Регистрацию и вход
    2. Создание множественных уведомлений
    3. Получение статистики
    4. Массовое удаление
    """
    # Очищаем БД перед каждым примером Hypothesis
    await hypothesis_cleanup()

    credentials = {"username": username, "password": password}

    # Регистрация
    register_response = await test_client.post(
        "/api/v1/auth/register", json=credentials
    )
    assert register_response.status_code == 200

    # Вход
    login_response = await test_client.post("/api/v1/auth/login", json=credentials)
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Создание уведомлений
    created_ids = []
    for notification in notifications:
        create_response = await test_client.post(
            "/api/v1/notifications/",
            json=notification,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert create_response.status_code == 200
        created_ids.append(create_response.json()["id"])

    # Получение статистики
    stats_response = await test_client.get(
        "/api/v1/notifications/stats/summary",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert stats_response.status_code == 200
    stats = stats_response.json()
    assert "total" in stats
    assert stats["total"] >= len(notifications)

    # Удаление всех уведомлений
    delete_response = await test_client.delete(
        "/api/v1/notifications/", headers={"Authorization": f"Bearer {token}"}
    )
    assert delete_response.status_code == 200

    delete_result = delete_response.json()
    assert "data" in delete_result
    assert "deleted_count" in delete_result["data"]
    assert delete_result["data"]["deleted_count"] >= len(notifications)
