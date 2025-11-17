# NotifiTest

Микросервис для управления уведомлениями. Включает JWT-аутентификацию, CRUD для уведомлений и кэширование на Redis.

**Стек:** Python 3.12, FastAPI, PostgreSQL, Tortoise ORM, Redis, Docker.

## Запуск проекта

Для запуска требуется Docker и Docker Compose.

1.  Клонируйте репозиторий:
    ```bash
    git clone <URL репозитория>
    cd notifitest
    ```

2.  Запустите сервисы через Docker Compose:
    ```bash
    docker-compose up -d --build
    ```
    Приложение будет доступно по адресу `http://localhost:8007`.

3.  Для остановки выполните:
    ```bash
    docker-compose down
    ```

## API

Подробная интерактивная документация доступна после запуска:
- **Swagger UI**: `http://localhost:8007/docs`
- **ReDoc**: `http://localhost:8007/redoc`

### Основные эндпоинты

- **Аутентификация**
  - `POST /api/v1/auth/register`: Регистрация нового пользователя.
  - `POST /api/v1/auth/login`: Получение JWT токенов.
  - `POST /api/v1/auth/refresh`: Обновление access токена.

- **Уведомления**
  - `POST /api/v1/notifications/`: Создание уведомления.
  - `GET /api/v1/notifications/`: Получение списка своих уведомлений.
  - `DELETE /api/v1/notifications/{id}`: Удаление своего уведомления.

Все эндпоинты, кроме регистрации и логина, требуют `Authorization: Bearer <access_token>` в заголовках.

## Тестирование

Для запуска тестов необходимо установить dev-зависимости и выполнить `pytest`.

```bash
# Установка dev-зависимостей
uv pip install -e .[dev]

# Запуск тестов
PYTHONPATH=src uv run pytest -v
```

## Конфигурация

Проект настраивается через переменные окружения. Основные переменные заданы в `docker-compose.yml` и могут быть переопределены в `.env` файле. Ключевые параметры включают `DATABASE_URL`, `REDIS_URL` и `SECRET_KEY`.