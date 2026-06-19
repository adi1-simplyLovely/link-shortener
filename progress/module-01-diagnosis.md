# Module 01 Diagnosis Notes

## Bug 1: The Service Will Not Start
- Symptom: Service crashes on startup with database connection error.
- Hypothesis A: "The database container is not running."
  - Command: `docker ps`
  - Observation: Disproven. `linkops-postgres` is Up and healthy.
- Hypothesis B: "The database connection string name mismatch."
  - Command: `docker exec linkops-api env | grep -E "DB_URL|DATABASE_URL"` and `rg -n "DATABASE_URL|DB_URL" .`
  - Observation: Confirmed. `.env` file uses `DB_URL` but `config.py` defines `database_url`. Pydantic is looking for `DATABASE_URL`.
- Fix: Renamed `DB_URL` to `DATABASE_URL` in `apps/api/.env`.
- Verification proof: Running `curl.exe -sS http://localhost:8000/health` returns `{"status":"healthy"}`.

## Bug 2: Pagination Is Broken
- Symptom: Duplicate items appear across page boundaries (e.g., last item on Page 1 is the first item on Page 2).
- Hypothesis A: "The OFFSET calculation is wrong."
  - Command: `rg -n "offset" apps/api/app/routers/links.py`
  - Observation: Confirmed. Code uses `offset = (page - 1) * limit` then subtracts 1 if `page > 1`, causing overlap.
- Hypothesis B: "The sort order is unstable."
  - Command: Inspect query logic in `links.py`.
  - Observation: Confirmed. The query lacks an `ORDER BY` clause, meaning the database is not guaranteed to return items in the same sequence every time.
- Fix: Removed the `offset -= 1` logic and added `order_by(Link.created_at.desc())`.
- Verification proof: Page 1 ends at ID 5, Page 2 starts at ID 6.
