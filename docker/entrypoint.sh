#!/bin/sh

echo "Waiting for PostgreSQL..."
while ! nc -z db 5432; do
  sleep 1
done

echo "PostgreSQL is up!"

# Миграции
alembic upgrade head

# Тесты
pytest

# Сидирование базы (если нужно)
python seed_db.py

echo "Starting server..."

# Запуск uvicorn (путь к приложению скорректируй, если нужно)
uvicorn src.main:app --host 0.0.0.0 --port 8000
