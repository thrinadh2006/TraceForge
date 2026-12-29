#!/bin/sh
# Render start script: migrate, then run the email worker and the API.
set -e
alembic upgrade head
python -m app.workers.notification_worker &
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
