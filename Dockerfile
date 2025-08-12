FROM python:3.11-alpine3.20

WORKDIR /usr/src/app

ARG DB_HOST=db

ENV DB_HOST="${DB_HOST}"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# системные зависимости для psycopg2 и geoalchemy
RUN apk update && apk add --no-cache \
    libpq-dev \
    build-base \
    postgresql-dev \
    libffi-dev \
    gcc \
    musl-dev \
    python3-dev \
    curl

# копируем poetry файлы
COPY pyproject.toml poetry.lock ./

RUN pip install poetry && poetry config virtualenvs.create false && poetry install --no-root

# entrypoint выполнит миграции и сид
COPY docker/entrypoint.sh ./docker/entrypoint.sh
RUN chmod +x ./docker/entrypoint.sh

COPY . .

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
