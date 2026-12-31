# \# TraceForge

#

# \### API Monitoring \& Incident Intelligence Platform

#

# **Monitor APIs. Detect failures. Understand performance. Stay informed.**

#

# TraceForge is a full-stack API monitoring and incident intelligence platform designed to monitor endpoint availability, identify failures, analyze performance, manage incidents, and deliver notifications through a centralized dashboard.

#

# Built using React, FastAPI, MySQL-compatible TiDB Cloud, Docker, and Nginx, TraceForge combines API monitoring, operational visibility, analytics, and incident management in one platform.

#

# \## Live Deployment

#

# | Component | URL |

# |---|---|

# | Frontend | https://traceforge-frontend.onrender.com |

# | Backend API | https://traceforge-api-v10j.onrender.com |

# | Backend Health | https://traceforge-api-v10j.onrender.com/api/v1/system/health |

# | GitHub Repository | https://github.com/thrinadh2006/TraceForge |

#

# **Deployment:** Render

# **Production Database:** TiDB Cloud Starter

# **Local Database:** MySQL 8.4

#

# \## Core Features

#

# \### 1. API Monitoring

# \- Create, update, and manage API monitors.

# \- Configure monitoring intervals.

# \- Perform scheduled and manual health checks.

# \- Track HTTP response status codes.

# \- Measure response times.

# \- Record monitoring results.

# \- View monitor-specific history.

# \- Track endpoint availability.

#

# \### 2. Incident Intelligence

# \- Identify monitoring failures.

# \- Maintain incident records.

# \- Track incident lifecycle information.

# \- Acknowledge and resolve incidents.

# \- Review incident history.

# \- Associate incidents with monitored endpoints.

#

# \### 3. Alert Management

# \- Configure alert rules.

# \- Manage alert conditions.

# \- Track alert events.

# \- Review alert history.

# \- Support incident-related alert workflows.

#

# \### 4. Notification System

# \- SMTP-based email integration.

# \- Notification delivery tracking.

# \- Background notification processing.

# \- Retry handling.

# \- Delivery uniqueness protection.

#

# \### 5. Authentication and Account Security

# \- User registration and login.

# \- JWT-based authentication.

# \- Password hashing.

# \- Role-based authorization.

# \- Forgot Password functionality.

# \- Secure password reset using time-limited tokens.

# \- Single-use password reset tokens.

#

# \### 6. Analytics and Reporting

# \- Monitoring performance analytics.

# \- Response-time analysis.

# \- Availability insights.

# \- Incident analytics.

# \- Dashboard visualizations.

# \- CSV report support.

# \- Browser-based print-to-PDF reporting.

#

# \### 7. Administration and Collaboration

# \- Platform administration.

# \- Team management.

# \- Team membership management.

# \- Audit log records.

# \- Administrative dashboard.

#

# \### 8. Infrastructure and Operations

# \- Docker-based development environment.

# \- Production-oriented Docker Compose configuration.

# \- MySQL database support.

# \- Nginx reverse proxy.

# \- Background notification worker.

# \- Database backup and recovery utilities.

# \- Health checks and container resource limits.

#

# \## Architecture

#

# TraceForge uses a layered full-stack architecture.

#

# ```text

# &#x20;                  USER

# &#x20;                    |

# &#x20;                    v

# &#x20;             React Frontend

# &#x20;              Vite + Router

# &#x20;                    |

# &#x20;                    v

# &#x20;             FastAPI Backend

# &#x20;                    |

# &#x20;                    v

# &#x20;              SQLAlchemy ORM

# &#x20;                    |

# &#x20;                    v

# &#x20;            TiDB Cloud / MySQL

# &#x20;                    |

# &#x20;         +----------+----------+

# &#x20;         |                     |

# &#x20;         v                     v

# &#x20;   Monitoring Jobs       Application Data

# &#x20;         |

# &#x20;         v

# &#x20;  Monitoring Results

# &#x20;         |

# &#x20;         v

# &#x20;   Alert Processing

# &#x20;         |

# &#x20;         v

# &#x20;   Notification Queue

# &#x20;         |

# &#x20;         v

# &#x20;  Notification Worker

# &#x20;         |

# &#x20;         v

# &#x20;        SMTP

# ```

#

# \### Main Components

#

# | Component | Responsibility |

# |---|---|

# | React | Frontend interface |

# | Vite | Frontend build tooling |

# | FastAPI | Backend API and business logic |

# | SQLAlchemy | Database ORM |

# | TiDB Cloud | Production database |

# | MySQL | Local development database |

# | Alembic | Database migrations |

# | APScheduler | Scheduled monitoring |

# | Notification Worker | Background email processing |

# | SMTP | Email integration |

# | Docker Compose | Service orchestration |

# | Nginx | Static file serving and reverse proxy |

#

# \## Technology Stack

#

# | Category | Technologies |

# |---|---|

# | Frontend | React, JavaScript |

# | Build Tool | Vite |

# | Routing | React Router |

# | Charts | Recharts |

# | Icons | Lucide React |

# | Backend | Python, FastAPI |

# | ORM | SQLAlchemy |

# | Validation | Pydantic |

# | Authentication | JWT |

# | HTTP Client | HTTPX |

# | Scheduling | APScheduler |

# | Database | MySQL 8.4, TiDB Cloud |

# | Migrations | Alembic |

# | Testing | Pytest, FastAPI TestClient |

# | Web Server | Nginx |

# | Containers | Docker |

# | Orchestration | Docker Compose |

# | Deployment | Render |

#

# \## Project Structure

#

# ```text

# TraceForge/

# |

# |-- backend/

# |   |-- app/

# |   |-- tests/

# |   |-- requirements.txt

# |   |-- Dockerfile

# |   |-- .env.example

# |   |-- .env.production.example

# |

# |-- frontend/

# |   |-- src/

# |   |-- public/

# |   |-- package.json

# |   |-- vite.config.js

# |

# |-- docs/

# |   |-- FINAL\_AUDIT.md

# |   |-- OPERATIONS.md

# |

# |-- scripts/

# |   |-- mysql\_backup.py

# |

# |-- backups/

# |

# |-- docker-compose.yml

# |-- docker-compose.production.yml

# |-- render.yaml

# |-- .env.example

# |-- .gitignore

# |-- README.md

# |-- PROJECT\_PROGRESS.md

# ```

#

# \## Getting Started

#

# \### Prerequisites

#

# Install:

#

# \- Git

# \- Docker Desktop

# \- Docker Compose

# \- Node.js and npm

# \- Python

#

# \### 1. Clone the Repository

#

# ```bash

# git clone https://github.com/thrinadh2006/TraceForge.git

# cd TraceForge

# ```

#

# \### 2. Configure Environment Files

#

# From the project root:

#

# ```powershell

# if (!(Test-Path .env)) {

# &#x20;   Copy-Item .env.example .env

# }

#

# if (!(Test-Path backend\.env)) {

# &#x20;   Copy-Item backend\.env.example backend\.env

# }

# ```

#

# Configure your local database credentials and application settings.

#

# Use a unique JWT secret of at least 32 characters.

#

# Never commit actual environment files or credentials.

#

# \### 3. Start Backend Services

#

# ```powershell

# docker compose up --build -d

# ```

#

# Check service status:

#

# ```powershell

# docker compose ps

# ```

#

# View backend logs:

#

# ```powershell

# docker compose logs backend

# ```

#

# \### 4. Start Frontend Separately

#

# ```powershell

# cd frontend

# npm install

# npm run dev

# ```

#

# Open the Vite URL displayed in the terminal.

#

# \## Production Deployment

#

# TraceForge is deployed using Render.

#

# \### Frontend

# \- Render Static Site.

# \- React and Vite production build.

# \- Environment variable: `VITE\_API\_BASE\_URL`.

#

# \### Backend

# \- Render Docker Web Service.

# \- FastAPI application.

# \- Health check endpoint: `/api/v1/system/health`.

#

# \### Database

# \- TiDB Cloud Starter.

# \- MySQL-compatible database.

# \- TLS certificate verification configured.

#

# \### Important Environment Variables

#

# | Variable | Purpose |

# |---|---|

# | DB\_USER | Database username |

# | DB\_PASSWORD | Database password |

# | DB\_HOST | Database hostname |

# | DB\_PORT | Database port |

# | DB\_NAME | Database name |

# | JWT\_SECRET\_KEY | JWT signing secret |

# | JWT\_ALGORITHM | JWT algorithm |

# | ACCESS\_TOKEN\_EXPIRE\_MINUTES | Token expiration |

# | CORS\_ORIGINS | Allowed frontend origin |

# | SCHEDULER\_ENABLED | Monitoring scheduler control |

# | FRONTEND\_URL | Frontend URL used for password reset links |

#

# Configure actual values securely in the deployment environment. Never publish secrets.

#

# \## Database and Migrations

#

# TraceForge uses:

#

# \- MySQL 8.4 for local development.

# \- TiDB Cloud Starter for production.

# \- Alembic for database schema migrations.

#

# The database supports application data such as:

#

# \- Users.

# \- Monitors.

# \- Monitoring results.

# \- Incidents.

# \- Alert rules.

# \- Alert events.

# \- Notification deliveries.

# \- Teams.

# \- Team memberships.

# \- Audit logs.

# \- Revoked tokens.

# \- Password reset tokens.

#

# Inspect the current migration revision:

#

# ```powershell

# docker compose exec backend alembic current

# ```

#

# Inspect migration history:

#

# ```powershell

# docker compose exec backend alembic history

# ```

#

# \## Testing and Verification

#

# \### Backend Testing

#

# Latest reported backend test result:

#

# ```text

# 61 passed

# ```

#

# Run tests:

#

# ```powershell

# docker compose exec backend pytest -v

# ```

#

# Coverage includes authentication, authorization, monitoring, incidents, alerts, notifications, ownership validation, and security-related functionality.

#

# The test suite uses isolated SQLite fixtures. It does not constitute complete production MySQL concurrency certification.

#

# \### Frontend Verification

#

# Run ESLint:

#

# ```powershell

# cd frontend

# npm run lint

# ```

#

# Create a production build:

#

# ```powershell

# npm run build

# ```

#

# \### Password Recovery Verification

#

# The password recovery workflow was manually tested:

#

# 1. Forgot Password page.

# 2. Email submission.

# 3. Reset email delivery.

# 4. Reset link navigation.

# 5. New password saved.

# 6. Old password rejected.

# 7. Reset token reuse rejected.

# 8. Expired token rejected.

#

# \## Security Considerations

#

# Implemented security controls include:

#

# \- JWT-based authentication.

# \- Password hashing.

# \- Token expiration and revocation.

# \- Role-based authorization.

# \- Input validation.

# \- Authentication rate limiting.

# \- SSRF destination validation.

# \- Redirect destination validation.

# \- Nginx rate limiting.

# \- Docker non-root execution.

# \- Container capability restrictions.

# \- Security response headers.

# \- Restricted API documentation endpoints.

#

# \### Known Security Limitations

#

# 1. Authentication rate limiting is process-local.

# 2. DNS pinning is not implemented, so DNS rebinding protection is incomplete.

# 3. Content Security Policy remains in Report-Only mode.

# 4. Full MySQL production concurrency validation remains outstanding.

# 5. Exactly-once email delivery is not guaranteed.

# 6. Production TLS and HSTS require appropriate configuration.

#

# These limitations should be considered before scaling the application.

#

# \## Backup and Recovery

#

# TraceForge includes a MySQL backup utility supporting timestamped backups and restoration into a separate database.

#

# Create a development backup:

#

# ```powershell

# python scripts\\mysql\_backup.py backup --container traceforge-mysql

# ```

#

# Restore a backup into a separate database:

#

# ```powershell

# python scripts\\mysql\_backup.py restore <backup-file.sql> --container traceforge-mysql

# ```

#

# Never commit database backups or sensitive application data to GitHub.

#

# \## Documentation

#

# | Document | Description |

# |---|---|

# | `docs/OPERATIONS.md` | Operational procedures, testing, backup and recovery |

# | `docs/FINAL\_AUDIT.md` | Engineering, reliability and security audit |

# | `PROJECT\_PROGRESS.md` | Development progress and verification history |

#

# \## Project Status

#

# | Phase | Status |

# |---|---|

# | Core application development | Completed |

# | Frontend implementation | Completed |

# | Backend API development | Completed |

# | Database integration | Completed |

# | Authentication and authorization | Completed |

# | Password recovery | Completed |

# | Monitoring and incident workflows | Completed |

# | Analytics and reporting | Completed |

# | Docker configuration | Completed |

# | Backend testing | 61 tests passed (reported) |

# | Frontend lint and build | Passed (reported) |

# | Render deployment | Deployed |

# | Production database integration | TiDB Cloud |

# | Professional documentation | Final review |

#

# TraceForge is a production-oriented engineering project with documented limitations. Deployment does not imply independent production certification or completion of every scalability and security requirement.

#

# \## License

#

# No license has been added yet.

#

# A license should be selected before granting others permission to reuse, modify, or distribute this project.

#

# \---

#

# **TraceForge — Monitor APIs. Detect failures. Understand performance. Stay informed.**
