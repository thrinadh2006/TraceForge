FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 traceforge \
    && useradd \
        --uid 10001 \
        --gid 10001 \
        --no-create-home \
        --shell /usr/sbin/nologin \
        traceforge

COPY --chown=10001:10001 backend/ ./

RUN mkdir -p /app/logs \
    && chown 10001:10001 /app/logs \
    && chmod 755 /app

USER 10001:10001

EXPOSE 10000

CMD ["sh", "-c", "attempt=1; until alembic upgrade head; do if [ \"$attempt\" -ge 30 ]; then echo 'Database migration failed after 30 attempts.'; exit 1; fi; echo \"Database unavailable or migration failed. Retry $attempt/30 in 5 seconds...\"; attempt=$((attempt + 1)); sleep 5; done; exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-10000}\""]