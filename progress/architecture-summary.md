# Architecture Summary - Link Shortener API

## 1. Folder Structure
- **apps/api**: The containerized FastAPI service.
- **apps/api/app**: Core application logic (models, schemas, database).
- **apps/api/app/routers**: API route definitions.
- **progress**: Evidence and tracking for the AI-augmented engineering track.

## 2. Data Models
- **Link**:
    - `id` (Int, PK)
    - `short_code` (String, Unique)
    - `original_url` (String)
    - `created_at` (DateTime)
    - `click_count` (Int, Denormalized counter)
    - `tags_raw` (String, Comma-separated tags)
    - *Relationship*: One-to-many with `Click`.
- **Click**:
    - `id` (Int, PK)
    - `link_id` (Int, FK to links.id)
    - `timestamp` (DateTime)
    - `user_agent` (String)
    - `referer` (String)
    - *Relationship*: Many-to-one with `Link`.

## 3. API Routes
- `POST /links/`: Create a short link.
- `GET /links/`: List all links.
- `GET /links/{short_code}/stats`: Retrieve analytics for a link.
- `GET /r/{code}`: Redirect endpoint (Public).
- `GET /health`, `/live`, `/ready`: Health checks.

## 4. Authentication
- **Enforcement**: Custom `verify_api_key` dependency checking the `X-API-KEY` header.
- **Scope**: Applied at the router level for `/links`. Redirection and health routes are public.

## 5. Database
- **Technology**: SQL-based (SQLAlchemy ORM).
- **Configuration**: `database.py` manages the engine and sessions via `DATABASE_URL`.
- **Migration**: Uses `create_all()` on startup; no formal migration tool (like Alembic) is currently in use.
