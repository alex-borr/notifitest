"""Роутеры FastAPI."""

from notifitest.routers.auth import router as auth_router
from notifitest.routers.notification import router as notification_router

__all__ = [
    "auth_router",
    "notification_router",
]
