FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY backend/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Create dedicated non-root application user
RUN groupadd --gid 10001 traceforge && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin traceforge

# Copy application files
COPY --chown=10001:10001 backend/ ./

# Prepare log directory
RUN mkdir -p /app/logs && chown 10001:10001 /app/logs && chmod 755 /app

# Run as non-root
USER 10001:10001

EXPOSE 8000

# Apply migrations and start application
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]