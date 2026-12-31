# \# TraceForge — Operations Guide

#

# \## 1. Overview

#

# This document explains how to configure, run, monitor, and maintain TraceForge.

#

# TraceForge consists of:

#

# \- React + Vite frontend

# \- FastAPI backend

# \- MySQL-compatible database

# \- Docker and Docker Compose

# \- Background monitoring and notification processing

# \- Nginx

# \- Render deployment

#

# \## 2. Local Development Requirements

#

# Install the following tools:

#

# \- Python 3.12 or compatible project-supported version

# \- Node.js and npm

# \- Docker Desktop

# \- Git

# \- MySQL-compatible database tools (if needed)

#

# \## 3. Running the Application Locally

#

# Navigate to the project directory:

#

# ```powershell

# cd TraceForge

# ```

#

# \### Start Docker Services

#

# ```powershell

# docker compose up --build -d

# ```

#

# Check running services:

#

# ```powershell

# docker compose ps

# ```

#

# View backend logs:

#

# ```powershell

# docker compose logs -f backend

# ```

#

# Stop services:

#

# ```powershell

# docker compose down

# ```

#

# \### Backend Without Docker

#

# Navigate to the backend directory:

#

# ```powershell

# cd backend

# ```

#

# Install dependencies:

#

# ```powershell

# python -m pip install -r requirements.txt

# ```

#

# Run database migrations:

#

# ```powershell

# alembic upgrade head

# ```

#

# Start the FastAPI server using the project's configured application entry point.

#

# \### Frontend Without Docker

#

# Navigate to the frontend directory:

#

# ```powershell

# cd frontend

# ```

#

# Install dependencies:

#

# ```powershell

# npm install

# ```

#

# Start the development server:

#

# ```powershell

# npm run dev

# ```

#

# Build the frontend:

#

# ```powershell

# npm run build

# ```

#

# \## 4. Environment Configuration

#

# Do not commit credentials, API secrets, database passwords, or SMTP passwords to GitHub.

#

# Configure the following variables using the project's supported environment configuration.

#

# \### Backend Configuration

#

# | Variable | Purpose |

# |---|---|

# | `DATABASE\_URL` | Database connection |

# | `SECRET\_KEY` | JWT/application secret |

# | `FRONTEND\_URL` | Frontend origin used for password-reset links |

# | `CORS\_ORIGINS` | Allowed frontend origins |

# | SMTP configuration | Email notification delivery |

#

# Use the exact variable names expected by the backend configuration.

#

# \### Frontend Configuration

#

# | Variable | Purpose |

# |---|---|

# | `VITE\_API\_BASE\_URL` | Backend API base URL |

#

# For the deployed frontend, the intended API base URL is:

#

# ```text

# https://traceforge-api-v10j.onrender.com/api/v1

# ```

#

# The local Vite proxy configuration is separate from the deployed frontend environment.

#

# \## 5. Production Deployment

#

# TraceForge is deployed using Render.

#

# \### Production URLs

#

# Frontend:

#

# https://traceforge-frontend.onrender.com

#

# Backend:

#

# https://traceforge-api-v10j.onrender.com

#

# Health endpoint:

#

# https://traceforge-api-v10j.onrender.com/api/v1/system/health

#

# \### Deployment Responsibilities

#

# 1. Configure backend environment variables.

# 2. Configure the production database connection.

# 3. Configure frontend API URL.

# 4. Configure CORS for the frontend origin.

# 5. Configure SMTP credentials if email functionality is required.

# 6. Deploy backend and frontend services.

# 7. Verify application availability after deployment.

#

# The production database uses TiDB Cloud Starter, which is MySQL-compatible.

#

# Local development uses MySQL 8.4.

#

# \## 6. Database Operations

#

# Alembic manages database schema changes.

#

# Apply migrations:

#

# ```powershell

# cd backend

# alembic upgrade head

# ```

#

# View migration history:

#

# ```powershell

# alembic history

# ```

#

# Check the current migration:

#

# ```powershell

# alembic current

# ```

#

# Before applying migrations to production:

#

# \- Review the migration.

# \- Back up important data.

# \- Confirm database connectivity.

# \- Apply the migration.

# \- Verify application functionality afterward.

#

# \## 7. Testing and Validation

#

# \### Backend Tests

#

# From the backend directory:

#

# ```powershell

# python -m pytest -q

# ```

#

# \### Frontend Validation

#

# From the frontend directory:

#

# ```powershell

# npm run lint

# npm run build

# ```

#

# Run these checks before committing significant changes or deploying updates.

#

# \## 8. Monitoring and Troubleshooting

#

# \### Backend Health

#

# Check:

#

# ```text

# https://traceforge-api-v10j.onrender.com/api/v1/system/health

# ```

#

# \### Common Issues

#

# | Problem | Recommended Check |

# |---|---|

# | Frontend cannot connect to backend | Verify `VITE\_API\_BASE\_URL` |

# | CORS errors | Check backend `CORS\_ORIGINS` |

# | Database connection failure | Verify `DATABASE\_URL` |

# | Email delivery failure | Verify SMTP configuration |

# | Authentication failure | Check JWT configuration and token validity |

# | Migration error | Review Alembic history and database state |

# | Slow first request | Check whether the Render service has spun down |

#

# Review backend and frontend service logs through the Render dashboard.

#

# \## 9. Password Recovery Operations

#

# The password recovery workflow uses expiring, single-use reset tokens.

#

# Operational considerations:

#

# \- Configure the correct `FRONTEND\_URL`.

# \- Maintain valid SMTP settings.

# \- Keep the application secret secure.

# \- Never expose reset tokens in application logs.

# \- Monitor email delivery failures.

# \- Review rate-limiting behavior.

#

# Reset tokens expire after 30 minutes.

#

# \## 10. Backup and Recovery

#

# Database backups are important for preserving:

#

# \- User accounts

# \- Monitoring configurations

# \- Monitoring results

# \- Incident records

# \- Notifications

# \- Audit information

#

# Maintain secure database backups and periodically verify that restoration works.

#

# Do not store database backup files or credentials in the public Git repository.

#

# \## 11. Production Limitations

#

# \- Render free-tier services may spin down during inactivity.

# \- Continuous background processing should not be assumed on a service that may stop or restart.

# \- In-memory rate limiting is not distributed across multiple instances.

# \- Production database availability depends on the configured TiDB Cloud service and its limits.

#

# For critical workloads, evaluate dedicated hosting, persistent background workers, centralized rate limiting, monitoring, and backup automation.

#

# \## 12. Maintenance Checklist

#

# \- Review application logs.

# \- Check backend health.

# \- Check frontend availability.

# \- Verify database connectivity.

# \- Monitor email delivery.

# \- Review dependency updates.

# \- Apply database migrations carefully.

# \- Maintain backups.

# \- Run backend tests.

# \- Run frontend lint and build checks.

# \- Review security-sensitive configuration.

#

# \---

#

# **TraceForge Operations Guide**

# Last Updated: 31 December 2026
