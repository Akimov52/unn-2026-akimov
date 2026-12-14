FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/pizza.sqlite3

WORKDIR /app

RUN pip install --no-cache-dir aiohttp aiosqlite

COPY bot/ ./bot/
COPY migrations/ ./migrations/

RUN useradd --create-home --uid 10001 botuser \
    && mkdir -p /data \
    && chown -R botuser:botuser /app /data

USER botuser

CMD ["python", "-m", "bot"]
