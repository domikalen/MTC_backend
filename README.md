# 🧪 MTC API

**Material Test Certificate** — a backend service for managing quality inspections and material certificates.

Backend service powering the QA Helper platform: it provides authentication, certificate storage,
inspection workflows, email notifications, and integrations with the web frontend.

---

## 🌐 Overview

MTC is a **FastAPI-based backend** designed to help QA engineers and inspectors manage:

- user accounts and authentication (JWT),
- material certificates and related metadata,
- inspection forms and inspection runs,
- email notifications for important events,
- rate limiting and caching via Redis.

It uses **PostgreSQL** as the primary database and **Redis** for caching / rate limiting.

---

## 📘 API Reference

- Local API docs (development): http://localhost:8000/docs

---

## ⚙️ Quick Start with Docker Compose

MTC API can be deployed quickly with Docker.  
You only need a `.env` file and a `docker-compose.yml` file.

### 📁 Example Directory Layout

/your-project

├── .env  
├── docker-compose.yml  
├── Dockerfile  
├── pyproject.toml  
└── qa_helper-app/

---

### 🧩 docker-compose.yml

```yaml
---
services:
  pg:
    image: postgres:16
    restart: unless-stopped
    env_file:
      - ./.env
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    ports:
      - "5432:5432"
    volumes:
      - pg_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    restart: unless-stopped
    ports:
      - "6379:6379"

  backend:
    build:
      context: .
      dockerfile: ./Dockerfile
    restart: unless-stopped

    command: ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

    environment:
      # DB (inside Docker the host is "pg")
      APP_CONFIG__DB__URL: postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@pg:5432/${POSTGRES_DB}
      APP_CONFIG__DB__ECHO: ${APP_CONFIG__DB__ECHO}
      APP_CONFIG__DB__ECHO_POOL: ${APP_CONFIG__DB__ECHO_POOL}
      APP_CONFIG__DB__POOL_SIZE: ${APP_CONFIG__DB__POOL_SIZE}
      APP_CONFIG__DB__MAX_OVERFLOW: ${APP_CONFIG__DB__MAX_OVERFLOW}

      # JWT
      APP_CONFIG__JWT__SECRET_KEY: ${APP_CONFIG__JWT__SECRET_KEY}
      APP_CONFIG__JWT__ALGORITHM: ${APP_CONFIG__JWT__ALGORITHM}
      APP_CONFIG__JWT__ACCESS_TOKEN_EXPIRES_MINUTES: ${APP_CONFIG__JWT__ACCESS_TOKEN_EXPIRES_MINUTES}

      # Run
      APP_CONFIG__RUN__HOST: 0.0.0.0
      APP_CONFIG__RUN__PORT: 8000

      # Superadmin (bootstrap user)
      APP_CONFIG__SUPERADMIN__EMAIL: ${APP_CONFIG__SUPERADMIN__EMAIL}
      APP_CONFIG__SUPERADMIN__USERNAME: ${APP_CONFIG__SUPERADMIN__USERNAME}
      APP_CONFIG__SUPERADMIN__FIRST_NAME: ${APP_CONFIG__SUPERADMIN__FIRST_NAME}
      APP_CONFIG__SUPERADMIN__LAST_NAME: ${APP_CONFIG__SUPERADMIN__LAST_NAME}
      APP_CONFIG__SUPERADMIN__PASSWORD: ${APP_CONFIG__SUPERADMIN__PASSWORD}

      # Mail
      APP_CONFIG__MAIL__SMTP_HOST: ${APP_CONFIG__MAIL__SMTP_HOST}
      APP_CONFIG__MAIL__SMTP_PORT: ${APP_CONFIG__MAIL__SMTP_PORT}
      APP_CONFIG__MAIL__USERNAME: ${APP_CONFIG__MAIL__USERNAME}
      APP_CONFIG__MAIL__PASSWORD: ${APP_CONFIG__MAIL__PASSWORD}
      APP_CONFIG__MAIL__USE_TLS: ${APP_CONFIG__MAIL__USE_TLS}
      APP_CONFIG__MAIL__FROM_EMAIL: ${APP_CONFIG__MAIL__FROM_EMAIL}
      APP_CONFIG__MAIL__FROM_NAME: ${APP_CONFIG__MAIL__FROM_NAME}
      APP_CONFIG__MAIL__ENABLED: ${APP_CONFIG__MAIL__ENABLED}

      # CORS
      APP_CONFIG__CORS__ALLOWED_ORIGINS: ${APP_CONFIG__CORS__ALLOWED_ORIGINS}

      # Redis (inside Docker the host is "redis")
      APP_CONFIG__REDIS__URL: redis://redis:6379/0
      REDIS_URL: redis://redis:6379/0

      # Rate limit
      APP_CONFIG__RATE_LIMIT__ENABLED: ${APP_CONFIG__RATE_LIMIT__ENABLED}
    volumes:
      - .:/app
    depends_on:
      - pg
      - redis
    ports:
      - "8000:8000"

volumes:
  pg_data:
```

### 🧾 .env

```yaml
---
# ---------- Database ----------
# Local DB URL (used when you run the app directly on the host)
APP_CONFIG__DB__URL=postgresql+asyncpg://qahelper_user:secretpassword@localhost:5432/qahelper
APP_CONFIG__DB__ECHO=false
APP_CONFIG__DB__ECHO_POOL=false
APP_CONFIG__DB__POOL_SIZE=50
APP_CONFIG__DB__MAX_OVERFLOW=10

# PostgreSQL container configuration
POSTGRES_DB=qahelper
POSTGRES_USER=qahelper_user
POSTGRES_PASSWORD=secretpassword

# ---------- JWT ----------
APP_CONFIG__JWT__SECRET_KEY=super-long-random-secret-string-change-me
APP_CONFIG__JWT__ALGORITHM=HS256
APP_CONFIG__JWT__ACCESS_TOKEN_EXPIRES_MINUTES=60

# ---------- Run ----------
APP_CONFIG__RUN__HOST=0.0.0.0
APP_CONFIG__RUN__PORT=8000

# ---------- Superadmin ----------
APP_CONFIG__SUPERADMIN__EMAIL=admin@example.com
APP_CONFIG__SUPERADMIN__USERNAME=admin
APP_CONFIG__SUPERADMIN__FIRST_NAME=Admin
APP_CONFIG__SUPERADMIN__LAST_NAME=User
APP_CONFIG__SUPERADMIN__PASSWORD=change_me_admin_password

# ---------- Mail ----------
APP_CONFIG__MAIL__SMTP_HOST=smtp.gmail.com
APP_CONFIG__MAIL__SMTP_PORT=587
APP_CONFIG__MAIL__USERNAME=qahelper@example.com
APP_CONFIG__MAIL__PASSWORD=example_app_password
APP_CONFIG__MAIL__USE_TLS=true
APP_CONFIG__MAIL__FROM_EMAIL=qahelper@example.com
APP_CONFIG__MAIL__FROM_NAME=QA Helper
APP_CONFIG__MAIL__ENABLED=false

# ---------- CORS ----------
APP_CONFIG__CORS__ALLOWED_ORIGINS=["http://localhost:5173"]

# ---------- Redis ----------
# Local URLs (used when you run the app directly on the host)
APP_CONFIG__REDIS__URL=redis://localhost:6379/0
REDIS_URL=redis://localhost:6379/0

# ---------- Rate limit ----------
APP_CONFIG__RATE_LIMIT__ENABLED=false
APP_CONFIG__FRONTEND__BASE_URL=http://localhost:5173
```

### ▶️ Running MTC

**🚀 The system will automatically:**
- Start PostgreSQL.
- Run database migrations.
- Start Redis.
- launch the backend API on port 8000.

**You can access:**
- API Docs: http://localhost:8000/docs


### ▶️ Running Unit tests
```
poetry run pytest
```

## 📧 Email Verification

Email verification is disabled by default for local development and testing.

Detailed explanation and configuration options can be found here:
➡️ [EMAIL_VERIFICATION.md](./EMAIL_VERIFICATION.md)