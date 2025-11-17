# Используем официальный образ Python как базовый
FROM python:3.12-slim

# Устанавливаем рабочую директорию
WORKDIR /app

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Копируем файлы зависимостей
COPY pyproject.toml ./

# Устанавливаем uv для быстрой установки зависимостей
RUN pip install uv

# Устанавливаем зависимости проекта
RUN uv pip install --system -e .[dev]

# Копируем исходный код
COPY src/ ./src/
COPY .env ./

# Создаем пользователя с ограниченными правами
RUN useradd --create-home --shell /bin/bash app \
    && mkdir -p logs \
    && chown -R app:app /app
USER app

# Открываем порт
EXPOSE 8007

# Устанавливаем PYTHONPATH
ENV PYTHONPATH=/app/src

# Запускаем приложение
CMD ["python", "-m", "notifitest.main"]