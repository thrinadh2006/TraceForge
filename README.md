# TraceForge



### API Monitoring & Incident Intelligence Platform



**Monitor APIs. Detect failures. Understand performance. Stay informed.**



TraceForge is a full-stack API monitoring and incident intelligence platform designed to monitor endpoint availability, identify failures, analyze performance, manage incidents, and deliver notifications through a centralized dashboard.



Built with React, FastAPI, MySQL, Docker, and Nginx, TraceForge brings API monitoring, operational visibility, and incident management together in one platform.



---



## Table of Contents



1\. \[Core Features](#core-features)

2\. \[Architecture](#architecture)

3\. \[Technology Stack](#technology-stack)

4\. \[Project Structure](#project-structure)

5\. \[Getting Started](#getting-started)

6\. \[Production-Oriented Docker Setup](#production-oriented-docker-setup)

7\. \[Environment Configuration](#environment-configuration)

8\. \[Database and Migrations](#database-and-migrations)

9\. \[Testing and Verification](#testing-and-verification)

10\. \[Security Considerations](#security-considerations)

11\. \[Backup and Recovery](#backup-and-recovery)

12\. \[Documentation](#documentation)

13\. \[Known Limitations](#known-limitations)

14\. \[Project Status](#project-status)

15\. \[License](#license)



---



## Core Features



### 1. API Monitoring



- Create, update, and manage API monitors.

- Configure monitoring intervals.

- Perform scheduled and manual health checks.

- Track HTTP response status codes.

- Measure response times.

- Record monitoring results.

- View monitor-specific history.

- Track endpoint availability.



### 2. Incident Intelligence



- Identify monitoring failures.

- Maintain incident records.

- Track incident lifecycle information.

- Review incident history.

- Associate incidents with monitored endpoints.



### 3. Alert Management



- Configure alert rules.

- Manage alert conditions.

- Track alert events.

- Review alert history.

- Support incident-related alert workflows.



### 4. Notification System



- SMTP-based notification integration.

- Notification delivery tracking.

- Notification worker service.

- Delivery uniqueness protection.

- Background notification processing.



### 5. Analytics and Reporting



- Monitoring performance analytics.

- Response-time analysis.

- Availability insights.

- Incident analytics.

- Historical monitoring information.

- Dashboard visualizations.

- CSV report support.

- Browser-based print-to-PDF reporting.



### 6. Administration and Collaboration



- User authentication.

- Role-based access controls.

- Platform administration.

- Team management.

- Team membership management.

- Audit log records.

- Administrative dashboard.



### 7. Infrastructure and Operations



- Docker-based development environment.

- Separate production-oriented Compose configuration.

- MySQL 8.4 database.

- Nginx reverse proxy.

- Background notification worker.

- Automated database backups.

- Database recovery workflow.

- Health checks for production services.

- Container resource limits.

- Restart policies.



---



## Architecture



TraceForge follows a layered architecture.



```text

                  USER

                    |

                    v

             React Frontend

              Vite + Router

                    |

                    v

              Nginx Server

                    |

          +---------+---------+

          |                   |

          v                   v

      Frontend             FastAPI

      Static Files         Backend

                              |

                              v

                       SQLAlchemy ORM

                              |

                              v

                         MySQL 8.4

                              |

                 +------------+------------+

                 |                         |

                 v                         v

           Monitoring                 Application

           Scheduler                  Data

                 |

                 v

          Monitoring Results

                 |

                 v

           Alert Processing

                 |

                 v

          Alert Event Queue

                 |

                 v

        Notification Worker

                 |

                 v

                SMTP

```



### Main Components



| Component | Responsibility |

|---|---|

| React Frontend | User interface and dashboard |

| Vite | Frontend development and build tooling |

| Nginx | Static file serving and reverse proxy |

| FastAPI | Backend API and business logic |

| SQLAlchemy | Database ORM |

| MySQL | Persistent application storage |

| APScheduler | Scheduled monitoring jobs |

| Notification Worker | Background notification processing |

| SMTP | Email notification integration |

| Docker Compose | Multi-service orchestration |



---



## Technology Stack



| Category | Technologies |

|---|---|

| Frontend | React |

| Build Tool | Vite |

| Language | JavaScript |

| Routing | React Router |

| Charts | Recharts |

| Icons | Lucide React |

| Backend | Python, FastAPI |

| ORM | SQLAlchemy |

| Validation | Pydantic |

| Authentication | JWT |

| HTTP Client | HTTPX |

| Scheduling | APScheduler |

| Database | MySQL 8.4 |

| Database Migrations | Alembic |

| Testing | Pytest, FastAPI TestClient |

| Web Server | Nginx |

| Containers | Docker |

| Orchestration | Docker Compose |



---



## Project Structure



```text

TraceForge/

|

|-- backend/

|   |-- app/

|   |-- tests/

|   |-- requirements.txt

|   |-- Dockerfile

|   |-- .env.example

|   |-- .env.production.example

|   |

|-- frontend/

|   |-- src/

|   |-- public/

|   |-- package.json

|   |-- vite.config.js

|   |

|-- docs/

|   |-- FINAL_AUDIT.md

|   |-- OPERATIONS.md

|

|-- scripts/

|   |-- mysql_backup.py

|

|-- backups/

|

|-- docker-compose.yml

|-- docker-compose.production.yml

|-- .env.example

|-- .gitignore

|-- README.md

```



The structure above highlights the main project components. Additional application modules, configuration files, and supporting resources are maintained within their respective directories.



---



## Getting Started



### Prerequisites



Install the following:



- Git

- Docker Desktop

- Docker Compose

- Node.js and npm



Docker Desktop should be running before starting the application.



### 1. Clone the Repository



```bash

git clone <YOUR_REPOSITORY_URL>

```



Navigate into the project:



```bash

cd TraceForge

```



Replace `<YOUR_REPOSITORY_URL>` with your GitHub repository URL.



### 2. Configure Environment Files



Create local environment files from the templates only when the destination files do not already exist.



From the project root, run:



```powershell

if (!(Test-Path .env)) {

    Copy-Item .env.example .env

}



if (!(Test-Path backend\.env)) {

    Copy-Item backend\.env.example backend\.env

}

```



Configure the required local settings:



- MySQL credentials.

- Database connection settings.

- A unique JWT secret of at least 32 characters.

- Appropriate application settings.



Keep actual environment files private.



**Never commit real passwords, database credentials, JWT secrets, or other sensitive configuration values.**



### 3. Start Backend Services



From the project root:



```powershell

docker compose up --build -d

```



Check service status:



```powershell

docker compose ps

```



View backend logs:



```powershell

docker compose logs backend

```



### 4. Start the Frontend



If you want to run the frontend separately during development:



Navigate to the frontend directory:



```powershell

cd frontend

```



Install dependencies:



```powershell

npm install

```



Start the development server:



```powershell

npm run dev

```



### 5. Access the Application



Open the frontend URL displayed by Vite in your browser.



For the production-oriented Nginx deployment, the application is served through the configured HTTP endpoint.



---



## Production-Oriented Docker Setup



TraceForge includes a separate production Compose configuration.



### 1. Create Production Environment Files



Create the production environment files only if they do not already exist.



Run these commands from the project root:



```powershell

if (!(Test-Path .env.production)) {

    Copy-Item .env.example .env.production

}



if (!(Test-Path backend\.env.production)) {

    Copy-Item backend\.env.production.example backend\.env.production

}

```



Required files:



- `.env.production`

- `backend/.env.production`



Edit the files and configure secure production values.



Important configuration requirements:



- Use strong, unique database passwords.

- Use a unique JWT secret.

- Configure the correct database username.

- Configure the correct database name.

- Set appropriate CORS origins.

- Configure SMTP settings if email delivery is required.



**Important:** Never overwrite existing production environment files with example templates. Never commit actual environment files or secrets to Git.



### 2. Validate Configuration



```powershell

docker compose --env-file .env.production -f .\docker-compose.production.yml config

```



Review the configuration before starting the services.



### 3. Build and Start



```powershell

docker compose --env-file .env.production -f .\docker-compose.production.yml up --build -d

```



### 4. Check Service Health



```powershell

docker compose --env-file .env.production -f .\docker-compose.production.yml ps

```



View production logs:



```powershell

docker compose --env-file .env.production -f .\docker-compose.production.yml logs

```



The production-oriented stack includes:



- MySQL database.

- FastAPI backend.

- Nginx frontend.

- Notification worker.

- Automated backup service.



### Deployment Note



The verified Nginx configuration currently publishes HTTP port 80.



Configure trusted TLS termination before exposing the application publicly.



Public cloud deployment is not claimed as completed.



---



## Environment Configuration



TraceForge separates application configuration from source code through environment files.



### Root Configuration



The root environment configuration contains database-related settings.



| Variable | Purpose |

|---|---|

| MYSQL_ROOT_PASSWORD | MySQL root password |

| MYSQL_DATABASE | Application database |

| MYSQL_USER | Application database user |

| MYSQL_PASSWORD | Application database password |



### Backend Configuration



The backend production environment supports the following settings:



| Variable | Purpose |

|---|---|

| JWT_SECRET_KEY | JWT signing secret |

| JWT_ALGORITHM | JWT signing algorithm |

| ACCESS_TOKEN_EXPIRE_MINUTES | Token expiration duration |

| CORS_ORIGINS | Allowed frontend origins |

| SCHEDULER_ENABLED | Monitoring scheduler control |

| SMTP_HOST | SMTP server |

| SMTP_PORT | SMTP port |

| SMTP_MODE | SMTP security mode |

| SMTP_USERNAME | SMTP authentication username |

| SMTP_PASSWORD | SMTP authentication password |

| SMTP_FROM_EMAIL | Sender email address |



Actual values should be configured privately.



Do not publish environment files containing real credentials.



---



## Database and Migrations



TraceForge uses MySQL 8.4 for persistent application data.



Alembic manages database schema migrations.



The database schema includes tables for:



- Users.

- Monitors.

- Monitoring results.

- Incidents.

- Alert rules.

- Alert events.

- Notification deliveries.

- Teams.

- Team memberships.

- Audit logs.

- Revoked tokens.

- Migration version tracking.



### Migration Commands



The backend container applies migrations during startup.



To inspect the current migration revision:



```powershell

docker compose exec backend alembic current

```



To inspect migration history:



```powershell

docker compose exec backend alembic history

```



Avoid manually modifying production database schemas.



Always take a database backup before performing production migration or recovery operations.



---



## Testing and Verification



TraceForge underwent backend testing, frontend verification, database checks, Docker health checks, and security reviews.



### Backend Testing



The backend test suite completed successfully.



**Latest verified result:**



```text

61 passed

```



Run the backend tests:



```powershell

docker compose exec backend sh -c "PYTHONDONTWRITEBYTECODE=1 pytest -v -p no:cacheprovider"

```



The test coverage includes:



- Authentication.

- Authorization.

- Rate limiting.

- Monitor operations.

- Ownership validation.

- Team and administrative permissions.

- Reporting permissions.

- Incident workflows.

- Alert processing.

- Notification delivery uniqueness.

- SSRF protections.

- SMTP configuration.



The test suite uses isolated test fixtures. It does not constitute a full MySQL production concurrency certification.



### Frontend Verification



The frontend passed ESLint validation and the Vite production build.



Run lint:



```powershell

cd frontend

npm run lint

```



Run the production build:



```powershell

npm run build

```



The application underwent manual verification of its main modules:



1\. Login.

2\. Register.

3\. Dashboard.

4\. Monitors.

5\. Monitor Details.

6\. History.

7\. Analytics.

8\. Availability.

9\. Incidents.

10\. Alerts.

11\. Notifications.

12\. Teams.

13\. Reports.

14\. Admin Dashboard.

15\. Audit Logs.



Additional checks included navigation, responsive layouts, route refreshes, browser history navigation, and frontend asset loading.



### Production Runtime



The production-oriented Docker stack was verified.



The following services reached healthy status:



- Backend.

- MySQL.

- Nginx.

- Notification Worker.



Additional checks included:



- Frontend HTTP response.

- Backend health endpoint.

- Protected API authentication response.

- Frontend JavaScript and CSS asset delivery.

- Nginx security headers.

- Restricted API documentation endpoints.



These results describe the tested project configuration, not a public internet deployment.



---



## Security Considerations



Security controls implemented and reviewed include:



### Authentication



- JWT-based authentication.

- Token expiration validation.

- Token revocation.

- Password hashing.

- Active-user validation.

- Role-based authorization.



### API Security



- Authentication and authorization checks.

- Request rate limiting.

- Input validation.

- Generic error responses.

- SSRF destination validation.

- Redirect destination validation.



### Docker Security



- Non-root backend container execution.

- Dedicated application user.

- Dropped Linux capabilities.

- No-new-privileges configuration.

- Container resource limits.

- Health checks.

- Restart policies.



### Nginx Security



The verified Nginx configuration includes:



- Rate limiting.

- Restricted API documentation endpoints.

- Request body size limits.

- Proxy timeouts.

- Security response headers.

- Server token hiding.



Configured security headers include:



- `X-Content-Type-Options`

- `X-Frame-Options`

- `Referrer-Policy`

- `Permissions-Policy`

- `Content-Security-Policy-Report-Only`



The Content Security Policy is currently report-only, not enforced.



---



## Known Limitations



TraceForge has undergone significant hardening, but the following limitations remain documented.



1\. **HTTPS and HSTS:** TLS configuration is required before public exposure.



2\. **CSP enforcement:** Content Security Policy remains in report-only mode.



3\. **Rate limiting:** Authentication and registration limiting is process-local. A shared limiter is required for multi-instance scaling.



4\. **SSRF DNS protection:** DNS resolution is validated, but DNS pinning to the actual HTTP connection is not implemented. DNS rebinding protection is therefore incomplete.



5\. **Scheduler scaling:** Only one scheduler-enabled backend replica should run.



6\. **Database concurrency:** Full MySQL production concurrency and worker-locking certification has not been completed.



7\. **Production SMTP:** Production email delivery has not been independently verified.



8\. **Public deployment:** A public cloud deployment is not claimed as completed.



9\. **CORS:** Configure the actual trusted frontend origin before public deployment.



10\. **Token cleanup:** Expired revoked-token cleanup does not currently have an independent periodic cleanup process.



These limitations should be addressed before scaling or exposing the application to public production traffic.



---



## Backup and Recovery



TraceForge includes a MySQL backup utility.



The utility supports:



- Database backup.

- Timestamped SQL dump files.

- Backup restoration into an isolated database.

- Protection against overwriting an existing restore database.



### Create a Development Backup



From the project root:



```powershell

python scripts\mysql_backup.py backup --container traceforge-mysql

```



### Create a Production Backup



```powershell

python scripts\mysql_backup.py backup --container traceforge-mysql-production

```



### Restore a Backup



The restore utility creates a separate restore database rather than directly overwriting the production database.



Example:



```powershell

python scripts\mysql_backup.py restore <backup-file.sql> --container traceforge-mysql

```



For production, use the appropriate production container name.



Review the operations guide before carrying out recovery procedures.



**Important:** Never commit SQL backups or database dumps to GitHub.



---



## Documentation



Additional project documentation is available in the `docs` directory.



| Document | Description |

|---|---|

| `docs/OPERATIONS.md` | Operational procedures, testing, backup and recovery |

| `docs/FINAL_AUDIT.md` | Final engineering, reliability and security audit |



These documents provide additional implementation and operational details.



---



## Project Status



TraceForge has completed its major engineering and hardening phases.



| Phase | Status |

|---|---|

| Core application development | Completed |

| Frontend implementation | Completed |

| Backend API development | Completed |

| Database integration | Completed |

| Authentication and authorization | Completed |

| Monitoring and incident workflows | Completed |

| Analytics and reporting | Completed |

| Docker security hardening | Completed |

| Production configuration hardening | Completed |

| Reliability and security testing | Completed |

| Professional documentation | Completed / Final review |



The project is a production-oriented application with documented limitations. It should not be interpreted as a certified or publicly deployed production service.



---



## License



No license has been added yet.



A license should be selected and included before granting others permission to reuse, modify, or distribute this project.



---



**TraceForge — Monitor APIs. Detect failures. Understand performance. Stay informed.**
