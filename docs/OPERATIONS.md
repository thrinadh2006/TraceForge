# TraceForge - Operations Guide

Last updated: 2026-12-28

This guide describes how to operate, test, back up and maintain TraceForge.

## 1. Architecture

TraceForge consists of:

- React and Vite frontend.
- Nginx reverse proxy and static frontend server.
- FastAPI backend.
- SQLAlchemy ORM and Alembic migrations.
- MySQL 8.4 database.
- APScheduler monitoring scheduler.
- Asynchronous notification worker.
- Automated MySQL backup service.

### Request flow

Browser â†’ Nginx â†’ FastAPI â†’ SQLAlchemy â†’ MySQL

Monitoring jobs are scheduled by the backend. Alert notifications are queued in MySQL and processed asynchronously by the notification worker.

## 2. Requirements

- Windows 10/11.
- Docker Desktop with Linux containers.
- Node.js 20 or later.
- Python 3.12 or later.
- PowerShell.

## 3. Development Environment

### Environment configuration

Create the local environment files using the supplied templates:

- Root `.env.example` â†’ `.env`
- `backend/.env.example` â†’ `backend/.env`

Configure unique local MySQL credentials and a JWT secret of at least 32 characters.

Keep actual environment files private. Never commit them to Git.

### Start development services

From the repository root:

```powershell
docker compose config
docker compose up --build -d
docker compose ps
```

### Start frontend separately

```powershell
Set-Location frontend
npm install
npm run dev
```

Open:

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- MySQL host port: 3307

Return to the repository root:

```powershell
Set-Location ..
```

### Stop development services

```powershell
docker compose down
```

Do not use `docker compose down -v` unless you deliberately intend to delete persistent database and application volumes.

## 4. Production Environment

TraceForge has a separate production Compose configuration.

Required configuration files:

- Root `.env.production`
- `backend/.env.production`

The root production environment contains MySQL configuration variables.

The backend production environment contains application configuration such as:

- `JWT_SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `CORS_ORIGINS`
- `SCHEDULER_ENABLED`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_MODE`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`

Use unique secrets and restrictive CORS origins appropriate to the actual frontend domain.

Never publish real environment files or secret values.

### Validate production configuration

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml config
```

### Start production services

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml up --build -d
```

### Check service status

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml ps
```

### View service logs

Backend:

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml logs --tail 100 backend
```

MySQL:

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml logs --tail 100 mysql
```

Nginx:

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml logs --tail 100 nginx
```

Notification worker:

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml logs --tail 100 worker
```

### Stop production services

```powershell
docker compose --env-file .env.production -f .\docker-compose.production.yml down
```

Do not add `-v`. Persistent data must be preserved.

## 5. Production Deployment Boundaries

The verified production-oriented Compose environment includes:

- MySQL 8.4.
- FastAPI backend.
- Nginx frontend.
- Notification worker.
- Internal Docker networking.
- Container health checks.
- Resource limits and log rotation.
- Non-root backend and worker execution.
- Docker capability restrictions.
- Nginx security headers and API rate limiting.

The production Nginx service currently publishes HTTP port 80.

Before public internet exposure, configure:

1. A domain name.
2. Trusted HTTPS/TLS termination.
3. Restrictive production CORS origins.
4. Secure secret management.
5. Firewall and network restrictions.
6. Appropriate monitoring and alerting.

HTTPS, HSTS and public cloud deployment are not currently claimed as completed.

Run only one scheduler-enabled backend instance unless distributed scheduling or leader election is implemented.

## 6. Database and Migrations

Production database:

- MySQL 8.4
- Database: `traceforge_db`
- Verified migration revision: `6c2a9f41d8b7`
- Verified schema: 12 tables

The application uses Alembic for schema migrations.

The backend container startup executes:

```bash
alembic upgrade head
```

For a deliberate production migration, first create and verify a database backup.

Do not manually edit the Alembic revision table.

Do not downgrade production migrations without an approved recovery plan.

## 7. Backend Testing

Latest reported backend test result:

**61 passed.**

The test suite uses isolated SQLite fixtures. It does not independently certify MySQL concurrency or production locking behavior.

Run backend tests:

```powershell
Set-Location backend
python -m pytest -v
Set-Location ..
```

## 8. Frontend Testing

Run ESLint:

```powershell
Set-Location frontend
npm run lint
```

Create a production build:

```powershell
npm run build
Set-Location ..
```

The final reported frontend lint and production build checks passed.

## 9. MySQL Backup

The helper creates timestamped SQL dumps without overwriting existing backups.

### Development database backup

```powershell
python scripts\mysql_backup.py backup --container traceforge-mysql
```

### Production database backup

```powershell
python scripts\mysql_backup.py backup --container traceforge-mysql-production
```

SQL backups contain sensitive application data. Store them securely and never commit them to source control.

### Automated backups

The production Compose configuration includes a backup service.

Its configuration supports:

- Configurable backup interval.
- Timestamped SQL dumps.
- Retention of generated automatic backups.
- Retry after a failed backup.

Default configuration:

- Backup interval: 86400 seconds.
- Retention: 30 days.

Manual backup files are not automatically removed by the automatic-backup retention process.

## 10. Restore Procedure

The restore helper creates a separate database named:

`traceforge_restore_YYYYMMDD_HHMMSS`

It refuses arbitrary target names and does not overwrite an existing database.

### Development restore

```powershell
python scripts\mysql_backup.py restore backups\traceforge_YYYYMMDD_HHMMSS.sql --container traceforge-mysql
```

### Production restore

```powershell
python scripts\mysql_backup.py restore backups\traceforge_YYYYMMDD_HHMMSS.sql --container traceforge-mysql-production
```

After restoration, verify:

- Database tables.
- Alembic migration revision.
- Important row counts.
- Foreign-key relationships.
- Application data consistency.

A restore operation is not a replacement for a complete disaster-recovery plan.

Never drop the original database during an inspection restore.

## 11. Alerts and Notifications

### Alert workflow

1. Create a monitor.
2. Configure an enabled alert rule.
3. Monitoring produces a result.
4. The rule evaluator checks the result.
5. A matching rule creates an alert event.
6. Notification delivery is queued.
7. The notification worker processes the queue.
8. Delivery status is recorded.

Failure rules use configured consecutive failure conditions.

Slow-response rules require a valid response-time threshold.

Duplicate suppression prevents repeated active events for the same condition.

### Email configuration

Configure valid SMTP settings in the backend environment.

Required configuration depends on the provider:

- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_MODE`
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`

Without valid SMTP configuration, the worker pauses queue consumption rather than continuously consuming retry attempts.

### Delivery behavior

The notification worker records delivery attempts and processing outcomes.

Delivery is at-least-once. If a process crashes after SMTP acceptance but before the success state is committed, duplicate delivery may occur.

A successful SMTP acceptance does not guarantee final mailbox receipt.

Use the Notifications interface and worker logs to investigate delivery issues.

## 12. Security Limitations

The following limitations must remain visible in future development and deployment decisions:

1. Authentication rate limiting is process-local. Multiple backend replicas require shared rate-limit storage.
2. SSRF validation checks resolved destinations, but the HTTP connection does not pin the validated IP. DNS rebinding protection is incomplete.
3. Content Security Policy is currently Report-Only.
4. HTTPS and HSTS require TLS configuration.
5. MySQL concurrency and worker-locking behavior need dedicated production-scale validation.
6. Exactly-once email delivery is not guaranteed.

Do not describe these controls as fully resolved until the corresponding engineering work and verification are completed.

## 13. Release Checklist

- [ ] Review source changes.
- [ ] Confirm environment files are excluded from Git.
- [ ] Run backend tests.
- [ ] Run frontend lint.
- [ ] Run frontend production build.
- [ ] Validate production Compose configuration.
- [ ] Create and verify a database backup.
- [ ] Confirm database migration revision.
- [ ] Confirm all production services are healthy.
- [ ] Verify frontend response.
- [ ] Verify backend health endpoint.
- [ ] Verify protected API authorization.
- [ ] Verify Nginx security headers.
- [ ] Verify notification worker health.
- [ ] Review application and container logs.
- [ ] Confirm recovery procedures.
- [ ] Configure TLS before public exposure.
- [ ] Review remaining security limitations.

## 14. Operational References

- `docs/FINAL_AUDIT.md`
- `README.md`

TraceForge has passed its reported local production-style runtime checks. Public cloud deployment and the remaining security limitations are separate tasks.
