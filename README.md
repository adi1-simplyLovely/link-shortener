# 🔗 Link Shortener API

A production-grade URL shortening service built with **FastAPI**, **PostgreSQL**, **Redis**, and **Celery**. Designed with real-world engineering practices including multi-tenant isolation, async analytics, caching with fail-open resilience, rate limiting, and a full CI/CD pipeline.

> Built as part of the Upsk Engineering Bootcamp — covering System Design, Production Readiness, Debugging, and Technical Communication.

---

## ✨ Features

| Feature | Description |
|---|---|
| **URL Shortening** | Generate random 6-character short codes with collision retry logic |
| **307 Redirect** | Fast redirect with Redis cache → DB fallback |
| **Click Analytics** | Async fire-and-forget analytics via Celery workers |
| **Multi-Tenant Auth** | API key-based authentication with per-user link isolation |
| **Team Collaboration** | Create teams, invite members via secure tokens, role-based access |
| **Rate Limiting** | Per-IP and per-endpoint rate limiting via SlowAPI + Redis |
| **Negative Caching** | Cache 404s to prevent database enumeration attacks |
| **Search & Pagination** | Filter links by URL or tag with paginated results |
| **Time-Window Analytics** | Query click data within custom date ranges |
| **IDOR Protection** | Users can only access their own links — returns 404 (not 403) to protect metadata |
| **Health Probes** | `/live` (liveness) and `/ready` (deep dependency check) endpoints |
| **Structured Logging** | Request IDs, duration tracking, and sensitive data redaction |
| **Dockerized** | Multi-stage Docker build with non-root user and health checks |
| **CI Pipeline** | GitHub Actions with PostgreSQL + Redis service containers |
| **Reverse Proxy** | Caddy configuration with automatic HTTPS and security headers |

---

## 🏗️ Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Client     │────▶│  Caddy       │────▶│  FastAPI      │
│   (Browser)  │     │  (Reverse    │     │  (Uvicorn)    │
│              │     │   Proxy)     │     │              │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                          ┌──────────────────────┼──────────────────────┐
                          │                      │                      │
                          ▼                      ▼                      ▼
                   ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
                   │  PostgreSQL  │     │    Redis     │     │   Celery     │
                   │  (Primary    │     │  (Cache +    │     │  (Async      │
                   │   Store)     │     │   Rate Limit)│     │   Worker)    │
                   └──────────────┘     └──────────────┘     └──────────────┘
```

### Request Flow: `GET /r/{code}` (Redirect)

```
1. Client hits /r/abc123
2. Redis cache check (HOT PATH)
   ├── Cache HIT  → Return 307 redirect immediately
   └── Cache MISS → Query PostgreSQL
3. Populate Redis cache for future requests
4. Fire async Celery task (click analytics)
   └── Worker records: timestamp, user-agent, referer, IP hash
5. Return 307 redirect (never blocked by analytics)
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Framework** | FastAPI (Python 3.11) |
| **Database** | PostgreSQL 15 (SQLite for local dev) |
| **ORM** | SQLAlchemy 2.0 |
| **Migrations** | Alembic |
| **Cache** | Redis 7 (async, fail-open) |
| **Task Queue** | Celery (Redis broker) |
| **Rate Limiting** | SlowAPI + Redis-backed IP limiting |
| **Auth** | API key via `X-API-Key` header |
| **Reverse Proxy** | Caddy 2 (auto HTTPS + security headers) |
| **Container** | Docker (multi-stage, non-root) |
| **CI/CD** | GitHub Actions |
| **Testing** | pytest + in-memory SQLite + mocked Redis/Celery |

---

## 📁 Project Structure

```
link-shortener/
├── .github/workflows/ci.yml       # GitHub Actions CI pipeline
├── Caddyfile                       # Reverse proxy config (auto HTTPS)
├── docker-compose.yml              # Local development stack
├── docker-compose.prod.yml         # Production deployment stack
├── apps/api/
│   ├── Dockerfile                  # Multi-stage build (builder + runtime)
│   ├── .env.example                # Environment variable template
│   ├── alembic/                    # Database migration scripts
│   └── app/
│       ├── main.py                 # FastAPI application entry point
│       ├── config.py               # Pydantic Settings (env validation)
│       ├── database.py             # SQLAlchemy engine & session factory
│       ├── models.py               # ORM models (Link, Click, User, Team, etc.)
│       ├── schemas.py              # Pydantic request/response schemas
│       ├── dependencies.py         # Auth & permission dependencies
│       ├── redis_client.py         # Async Redis wrapper (fail-open)
│       ├── worker.py               # Celery tasks (click recording, purge)
│       ├── limiter.py              # SlowAPI rate limiter instance
│       ├── routers/
│       │   ├── links.py            # CRUD + analytics endpoints
│       │   ├── redirect.py         # Public redirect with caching
│       │   └── teams.py            # Team creation & invitation system
│       ├── utils/
│       │   └── email.py            # Background email sender
│       └── tests/
│           ├── conftest.py         # Test fixtures (in-memory DB, mocks)
│           ├── test_main.py        # Health & readiness probe tests
│           ├── test_links.py       # Auth, CRUD, IDOR, redirect tests
│           └── test_search.py      # Search isolation & pagination tests
└── progress/                       # Engineering documentation & decisions
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Redis (optional — app runs without it via fail-open)

### Local Development (without Docker)

```bash
# 1. Clone the repo
git clone https://github.com/adi1-simplyLovely/link-shortener.git
cd link-shortener/apps/api

# 2. Create environment file
cp .env.example .env
# Edit .env — set APP_ENV=development, API_KEY, DATABASE_URL, PORT=8000

# 3. Install dependencies
pip install -r app/requirements.txt

# 4. Run the server
cd app
python main.py
```

Open `http://localhost:8000/docs` for the interactive Swagger UI.

### Docker (Full Stack)

```bash
# Start PostgreSQL + Redis + API
docker-compose up -d --build

# Verify
curl http://localhost:8000/health
# {"status": "healthy"}
```

---

## 📡 API Endpoints

### 🟢 Health & Observability

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | ✗ | Liveness probe — process is running |
| `GET` | `/live` | ✗ | Alias for `/health` |
| `GET` | `/ready` | ✗ | Readiness probe — checks DB + Redis |

### 🔗 Links

| Method | Endpoint | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `POST` | `/links/` | ✓ | 30/min | Create a short link |
| `GET` | `/links/admin/` | ✓ | 60/min | List links (paginated, searchable) |
| `GET` | `/links/{code}/stats` | ✓ | 60/min | Link details + last 10 clicks |
| `GET` | `/links/{code}/analytics` | ✓ | 20/min | Click analytics with time filtering |
| `PATCH` | `/links/{code}` | ✓ | 10/min | Update link URL/tags |
| `DELETE` | `/links/{code}` | ✓ | 10/min | Delete link + invalidate cache |

### 🔄 Redirect

| Method | Endpoint | Auth | Rate Limit | Description |
|---|---|---|---|---|
| `GET` | `/r/{code}` | ✗ | 120/min | 307 redirect (cache → DB fallback) |

### 👥 Teams

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/teams/` | ✓ | Create a team |
| `POST` | `/teams/{id}/invites` | ✓ (admin) | Generate 24-hour invite token |
| `POST` | `/teams/invites/{token}/accept` | ✗ | Accept team invitation |

---

## 🔒 Security

- **API Key Authentication** — All `/links` and `/teams` routes require a valid `X-API-Key` header
- **IDOR Protection** — Users can only access their own links. Accessing another user's link returns `404` (not `403`) to prevent metadata leakage
- **URL Validation** — Rejects `javascript:`, `ftp://`, and malformed URLs via Pydantic validators
- **Sensitive Data Redaction** — Logging middleware redacts `Authorization` and `X-API-Key` headers
- **Log Injection Prevention** — User-supplied URLs are sanitized before logging (newlines escaped)
- **IP Hashing** — Click analytics store SHA-256 hashed IPs for privacy
- **Negative Caching** — Caches 404 responses to prevent database enumeration attacks
- **Non-Root Container** — Docker container runs as `appuser`, not root
- **Security Headers** — Caddy adds HSTS, X-Content-Type-Options, X-Frame-Options, and Referrer-Policy

---

## 🏗️ Engineering Decisions

### Redis Fail-Open Strategy
Redis is treated as a **non-critical dependency**. If Redis is down:
- The `/ready` endpoint returns a **warning** (not an error)
- Redirects fall back to direct database queries
- Rate limiting fails open (allows traffic through)
- The service continues serving 100% of requests

### Async Fire-and-Forget Analytics
Click events are recorded via Celery tasks dispatched with `asyncio.create_task()`. The redirect endpoint **never waits** for the analytics write to complete. If the Celery broker is down, the task silently fails and the redirect still succeeds.

### Idempotent Click Recording
Each click gets a unique `request_id`. The Celery worker checks for duplicates before inserting, preventing double-counting from task retries.

### Multi-Stage Docker Build
The Dockerfile uses a builder stage to compile `psycopg2` with system dependencies, then copies only the installed packages to a slim runtime image — reducing the final image size significantly.

### Structured Error Responses
Every error (400, 401, 404, 422, 429, 500) returns a consistent JSON format:
```json
{
  "error": {
    "code": "HTTP_404",
    "message": "Short link not found",
    "request_id": "a1b2c3d4-..."
  }
}
```
The `request_id` enables end-to-end request tracing across logs.

---

## 🧪 Testing

```bash
cd apps/api/app
pytest -v
```

### Test Coverage

| Test | What it validates |
|---|---|
| `test_auth_protection` | 401 returned without API key |
| `test_create_link_happy_path` | Link creation with tags |
| `test_url_validation_rejection` | Rejects `javascript:`, `ftp://`, malformed URLs |
| `test_redirect_correctness` | 307 redirect with correct Location header |
| `test_idor_protection` | User B cannot access User A's links |
| `test_retention_filtering` | Time-window analytics returns correct click counts |
| `test_search_isolation` | Search results scoped to authenticated user only |
| `test_pagination_boundaries` | Correct pagination without off-by-one errors |
| `test_health` / `test_live` / `test_ready` | Operational probe correctness |

Tests use **in-memory SQLite**, **mocked Redis**, and **mocked Celery** — zero external dependencies required.

---

## ⚙️ Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `APP_ENV` | ✓ | — | `development` / `staging` / `production` |
| `API_KEY` | ✓ | — | API key for authentication |
| `DATABASE_URL` | ✓ | — | PostgreSQL or SQLite connection string |
| `PORT` | ✓ | — | Server port |
| `REDIS_URL` | ✗ | `redis://localhost:6379/0` | Redis connection URL |
| `CORS_ORIGIN` | ✓ | — | Allowed CORS origin |
| `LOG_LEVEL` | ✗ | `info` | Logging verbosity |

See [`.env.example`](apps/api/.env.example) for the full template.

---

## 🚢 Deployment

### Production (Docker Compose + Caddy)

```bash
# Set environment variables
export DB_USER=postgres DB_PASSWORD=secure_password DB_NAME=link_shortener
export API_KEY=your_production_key CORS_ORIGIN=https://yourdomain.com
export DOMAIN_NAME=yourdomain.com ACME_EMAIL=admin@yourdomain.com

# Deploy
docker-compose -f docker-compose.prod.yml up -d --build
```

The production stack includes:
- **FastAPI** app with PostgreSQL
- **Caddy** reverse proxy with automatic HTTPS (Let's Encrypt)
- **Health checks** on all services
- **Restart policies** for self-healing

---

## 📄 License

MIT
