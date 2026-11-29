FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock \
    && useradd --create-home --uid 10001 app

COPY alembic.ini ./
COPY migrations ./migrations
COPY ref05 ./ref05
COPY scripts/container_start.py ./scripts/container_start.py

USER app
EXPOSE 8000
CMD ["python", "scripts/container_start.py"]
