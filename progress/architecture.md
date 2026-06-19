# Architectural Context: Link Shortener API

## Architecture Summary
- **Framework**: FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM.
- **Foundational Files (Include in all tasks)**:
  - `apps/api/app/config.py`: Application settings and environment variables.
  - `apps/api/app/models.py`: All data models, including the `User` model (foundational for auth/relationships).
  - `apps/api/app/database.py`: Session management.

## Coding Conventions
- **Naming**: 
  - Python variables/functions: `snake_case`
  - Classes: `PascalCase`
  - Files: `snake_case.py`
- **Error Handling**:
  - **Standard**: Use FastAPI's `HTTPException` for all client-facing errors.
  - **Format**: `raise HTTPException(status_code=..., detail="Clear message")`
  - **Divergence Warning**: Do NOT use `JSONResponse(content={"error": ...})` in routers. That is reserved for the global generic handler only.
  - Standard Status Codes:
    - `400`: Validation or logic error.
    - `401`: Missing or invalid API Key.
    - `404`: Resource not found.
    - `410`: Gone (for expired invitations).
    - `500`: Internal server error.
- **Validation**: 
  - Use Pydantic models in `schemas.py`.
  - Always use `from_attributes = True` in Pydantic `Config`.
- **Authentication**:
  - Use `Depends(verify_api_key)` from `dependencies.py`.
  - Mark protected routes or routers with this dependency.

## Constraints & Guardrails
- **No New Dependencies**: Do not add libraries to `requirements.txt` or `package.json` without explicit approval.
- **Reuse Middleware**: Always use the existing `verify_api_key` for authorization.
- **ORM Patterns**: Use the `db: Session = Depends(get_db)` pattern in routers.
- **Migrations**: Any change to `models.py` MUST be accompanied by an Alembic migration.
- **Naming Consistency**: New endpoints must follow the existing naming and prefix patterns (e.g., `/teams`, `/links`).
