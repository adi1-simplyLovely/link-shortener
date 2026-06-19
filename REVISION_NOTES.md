# 🔁 Bootcamp Revision Notes — Link Shortener

> **Skill:** System Design Fundamentals  
> **Track:** FastAPI (Python)  
> **Pack:** Launchpad  

---

## Module 01: Setup & Clean Code

### Decision Made
- **Chose Option B — Monorepo structure** over single-folder
- **Why:** Better long-term organization. Each service (API, worker, etc.) gets its own space while sharing common code. More setup now, avoids painful refactoring later.

---

### Key Concepts Learned

#### 1. Monorepo Structure
```
link-shortener/          ← project root
  apps/
    api/                 ← first service
      .env               ← environment variables (never commit this!)
      .env.example        ← template showing required vars (commit this)
      app/
        config.py         ← config validation
        main.py           ← FastAPI app + routes
```
- Each service lives under `apps/`
- Shared code can live at the root level later

#### 2. Fail-Fast Config Validation (pydantic-settings)
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    port: int          # ← NO default! Required field.

settings = Settings()  # ← crashes at import if PORT is missing/invalid
```
**Key rules:**
- ✅ `port: int` — required, no default → app crashes if missing
- ❌ `port: int = 3000` — default value → app starts silently on wrong port
- **NEVER add defaults to production-critical config fields** (PORT, DATABASE_URL, API keys, etc.)
- `extra="ignore"` means extra env vars won't cause errors

#### 3. Why Fail-Fast Matters
- **Without it:** App starts, runs fine for hours, then crashes at 2 AM when it first tries to use a missing config value
- **With it:** App refuses to start, gives a clear error message, you fix it in seconds
- Pydantic validates **type too** — `PORT=not_a_number` crashes with "unable to parse string as integer"

#### 4. FastAPI Health Check
```python
from fastapi import FastAPI
from config import settings

app = FastAPI()

@app.get("/health")
def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
```
- **GET /health** — returns `{"status": "healthy"}` with HTTP 200
- Monitoring tools (load balancers, Kubernetes) hit this every few seconds
- If it doesn't return 200, traffic is routed away from the instance
- `host="0.0.0.0"` → listen on all network interfaces

#### 5. Running the Server
- **Uvicorn** = ASGI server that runs FastAPI
- FastAPI = the blueprint, Uvicorn = the engine
- Run from `apps/api/app/`: `python main.py`
- `env_file` path is **relative to where you run the command**

---

### The BREAK Lesson (Module 1)
- **What happened:** A "teammate" added `port: int = 3000` as a quick fix
- **Result:** App started silently on port 3000 when PORT was missing from .env
- **Why it's dangerous:** In production, your load balancer points to port 8000 but the app is on 3000 — users can't reach your service, and there's no error to diagnose
- **Rule:** Required config fields must NEVER have default values

---

## Module 02: Database Design & Selection

### Decision Made
- **Chose Option A — PostgreSQL** over MongoDB
- **Why:** Link shorteners need strict data integrity (unique short codes), relational queries (joining links to users), and strong aggregation (grouping clicks by time).

---

### Key Concepts Learned

#### 1. Designing for the Hot Path
- **The Hot Path:** The query that happens most frequently in production.
- For a link shortener, the read-to-write ratio is massively skewed towards **redirects** (reads). 1 creation could lead to 10,000+ redirects.
- Everything should be optimized for making the `GET /:code -> original_url` lookup as fast as possible.

#### 2. Indexing for Performance
- Without an index, finding `abc123` requires a full table scan.
- Adding a **unique index** on the `short_code` field acts like a phone book, making the lookup near instant, and physically preventing duplicate codes from ever being inserted.

#### 3. Database Connection (SQLAlchemy)
- We use an **ORM** (Object-Relational Mapper) like SQLAlchemy so we don't have to write raw SQL strings.
- **Fail-fast integration:** The `DATABASE_URL` is managed by `pydantic-settings` just like the port, ensuring the app crashes at startup if it's missing.

#### 4. SQLAlchemy Setup
- `database.py`: Contains the `engine` (handles connection pool) and `SessionLocal` (handles individual request transactions).
- `models.py`: Defines the table structure (`Link`) as Python classes inherited from `Base`.
- We use `Base.metadata.create_all()` in `main.py` so the tables are created automatically on startup.
