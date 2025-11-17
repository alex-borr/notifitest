"""Главный файл приложения FastAPI."""

import sys
import time
from contextlib import asynccontextmanager
from typing import Annotated, Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from notifitest.config import Settings, get_settings
from notifitest.db_services.cache import CacheService
from notifitest.db_services.database import DatabaseService
from notifitest.db_services.dependencies import get_cache_service, get_database_service
from notifitest.exceptions import BaseCustomException
from notifitest.routers import auth_router, notification_router

# Версия приложения
APP_VERSION = "0.1.0"


def setup_logging() -> None:
    """Настройка логирования приложения."""
    logger.remove()
    logger.add(
        sink=sys.stdout,
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    )


# Глобальные обработчики исключений
async def custom_exception_handler(
    request: Request, exc: BaseCustomException
) -> JSONResponse:
    """Обработчик кастомных исключений.

    Args:
        request: HTTP запрос
        exc: Кастомное исключение

    Returns:
        JSONResponse: Ответ с ошибкой
    """
    logger.error(
        f"Кастомное исключение: {exc.error_code} - {exc.message} | "
        f"URL: {request.url} | Детали: {exc.details}"
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Обработчик HTTP исключений.

    Args:
        request: HTTP запрос
        exc: HTTP исключение

    Returns:
        JSONResponse: Ответ с ошибкой
    """
    logger.warning(
        f"HTTP исключение: {exc.status_code} - {exc.detail} | " f"URL: {request.url}"
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": "http_error", "message": exc.detail, "details": {}},
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Обработчик общих исключений.

    Args:
        request: HTTP запрос
        exc: Общее исключение

    Returns:
        JSONResponse: Ответ с ошибкой
    """
    logger.error(
        f"Необработанное исключение: {type(exc).__name__} - {str(exc)} | "
        f"URL: {request.url}"
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "message": "Внутренняя ошибка сервера",
            "details": {},
        },
    )


# Middleware для логирования запросов
async def log_requests(request: Request, call_next) -> Any:
    """Логирование HTTP запросов.

    Args:
        request: HTTP запрос
        call_next: Следующая middleware в цепочке

    Returns:
        Any: HTTP ответ
    """
    try:
        start_time = time.time()

        # Логирование запроса
        logger.info(
            f"Входящий запрос: {request.method} {request.url} | "
            f"Client: {request.client.host if request.client else 'unknown'}"
        )

        # Выполнение запроса
        response = await call_next(request)

        # Логирование ответа
        process_time = time.time() - start_time
        logger.info(
            f"Исходящий ответ: {response.status_code} | "
            f"Время выполнения: {process_time:.4f}s"
        )

        return response
    except Exception as e:
        # Логирование ошибки в middleware
        logger.error(f"Ошибка в middleware log_requests: {e}")
        # Пробрасываем исключение дальше для обработки другими обработчиками
        raise


async def root(settings: Annotated[Settings, Depends(get_settings)]):
    """Корневой эндпоинт для проверки работы сервиса.

    Args:
        settings: Настройки приложения

    Returns:
        dict: Информация о сервисе
    """
    return {
        "message": "NotifiTest API работает",
        "version": APP_VERSION,
        "docs_url": "/docs" if settings.debug else None,
        "status": "healthy",
    }


async def health_check(
    database_service: Annotated[DatabaseService, Depends(get_database_service)],
    cache_service: Annotated[CacheService, Depends(get_cache_service)],
):
    """Проверка здоровья сервиса.

    Args:
        database_service: Сервис базы данных
        cache_service: Сервис кэша

    Returns:
        dict: Информация о состоянии сервиса
    """
    try:
        # Проверка подключения к базе данных
        db_health = await database_service.health_check()

        # Проверка подключения к Redis
        cache_health = await cache_service.health_check()

        # Определяем общий статус
        overall_status = "healthy"
        if db_health["status"] != "healthy" or cache_health["status"] != "healthy":
            overall_status = "unhealthy"

        result = {
            "status": overall_status,
            "version": APP_VERSION,
            "services": {"database": db_health, "cache": cache_health},
        }

        # Если есть проблемы, возвращаем статус 503
        if overall_status != "healthy":
            return JSONResponse(status_code=503, content=result)

        return result

    except Exception as e:
        logger.error(f"Ошибка проверки здоровья: {e}")
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e), "version": APP_VERSION},
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> Any:
    """Управление жизненным циклом приложения.

    Инициализирует подключение к БД при старте.
    Redis подключается автоматически через dependency injection (singleton per event loop).

    Args:
        app: FastAPI приложение

    Yields:
        Any: Контекст управления жизненным циклом
    """
    # Запуск
    logger.info("Запуск приложения...")

    database_service = None

    try:
        # Инициализация базы данных
        database_service = get_database_service()
        await database_service.init_db()
        logger.info("База данных успешно инициализирована")
        logger.info("Redis будет подключен при первом обращении через dependencies")
        logger.info("Приложение успешно запущено")

    except Exception as e:
        logger.error(f"Ошибка при запуске приложения: {e}")
        raise

    yield

    # Остановка
    logger.info("Остановка приложения...")

    try:
        # Закрытие соединения с базой данных
        if database_service:
            await database_service.close_db()
            logger.info("Соединение с базой данных закрыто")

        # Redis подключения закроются автоматически при завершении event loop
        logger.info("Приложение успешно остановлено")

    except Exception as e:
        logger.error(f"Ошибка при остановке приложения: {e}")


def create_app() -> FastAPI:
    """Создание и настройка FastAPI приложения.

    Returns:
        FastAPI: Настроенное приложение
    """
    # Настройка логирования
    setup_logging()

    app = FastAPI(
        title="NotifiTest",
        description="Микросервис уведомлений с JWT-аутентификацией",
        version=APP_VERSION,
        lifespan=lifespan,
        docs_url="/docs",  # Всегда доступно для разработки
        redoc_url="/redoc",  # Всегда доступно для разработки
    )

    # Настройка CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # В продакшене указать конкретные домены
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Глобальные обработчики исключений
    app.exception_handler(BaseCustomException)(custom_exception_handler)
    app.exception_handler(HTTPException)(http_exception_handler)
    app.exception_handler(Exception)(general_exception_handler)

    # Middleware для логирования запросов
    app.middleware("http")(log_requests)

    # Подключение роутеров
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(notification_router, prefix="/api/v1")

    # Корневой эндпоинт
    app.get("/", tags=["Система"])(root)

    # Эндпоинт для проверки здоровья
    app.get("/health", tags=["Система"])(health_check)

    return app


app = create_app()


if __name__ == "__main__":
    settings = get_settings()
    logger.info(f"Запуск сервера на {settings.host}:{settings.port}")
    uvicorn.run(
        "notifitest.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info",
    )
