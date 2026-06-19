from fastapi import FastAPI
from contextlib import asynccontextmanager
from config import settings, Environment
import database
import models
from routers import links, redirect, teams

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from limiter import limiter

import logging
import uuid
import time
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from schemas import ErrorResponse, ErrorDetail
from sqlalchemy import text

# Configure logging
class SensitiveDataFilter(logging.Filter):
    def filter(self, record):
        msg = str(record.msg)
        # Redact common secret patterns (simplified for demo)
        # In production, this would use regex for patterns like api_key=[A-Za-z0-9]+
        for secret in ["DEBUG_SECRET_123", "TEST_API_KEY_123"]:
            if secret in msg:
                msg = msg.replace(secret, "REDACTED_BY_FILTER")
        record.msg = msg
        return True

logging.basicConfig(
    level=settings.log_level.upper(),
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger(__name__)
logger.addFilter(SensitiveDataFilter())

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(
        f"Service starting in {settings.app_env.value} mode on port {settings.port}",
        extra={
            "environment": settings.app_env.value,
            "port": settings.port,
            "log_level": settings.log_level,
        },
    )
    # Initialize Redis
    from redis_client import redis_client
    await redis_client.connect()
    
    try:
        # Note: In production with Option B (One-Off Migrations), 
        # we would typically NOT run create_all() here.
        # But for the purpose of this bootcamp/demo, we keep it to ensure DB is ready.
        models.Base.metadata.create_all(bind=database.engine)
        logger.info("Database schemas synced.")
    except Exception as e:
        logger.error(f"Failed to sync database schemas | error={str(e)}")
        
    yield
    
    # Shutdown
    await redis_client.close()
    logger.info("Service shutting down.")

app = FastAPI(title="Link Shortener API", lifespan=lifespan)

@app.middleware("http")
async def add_request_id_and_log(request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    
    start_time = time.time()
    
    # Redact sensitive headers for logging
    headers_to_log = {}
    for k, v in request.headers.items():
        if k.lower() in settings.sensitive_headers:
            headers_to_log[k] = "REDACTED"
        else:
            headers_to_log[k] = v

    logger.info(
        f"Request started | method={request.method} | path={request.url.path} "
        f"| headers={headers_to_log} | req_id={request_id}"
    )
    
    try:
        response = await call_next(request)
    except Exception as e:
        # This catch-all in middleware is for safety, the actual handlers should catch most
        logger.exception(f"Unhandled error in middleware | req_id={request_id}")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred.",
                    "request_id": request_id
                }
            }
        )
    
    duration = round((time.time() - start_time) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    
    logger.info(
        f"Request finished | status={response.status_code} | duration_ms={duration} | req_id={request_id}"
    )
    
    return response
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    request_id = getattr(request.state, "request_id", "unknown")
    return JSONResponse(
        status_code=429,
        content={
            "error": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "Rate limit exceeded. Please slow down.",
                "request_id": request_id
            }
        }
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"HTTP error | status={exc.status_code} | detail={exc.detail} | req_id={request_id}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": str(exc.detail),
                "request_id": request_id
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"Validation error | errors={exc.errors()} | req_id={request_id}")
    
    # Flatten validation errors into a readable string
    error_messages = [f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors()]
    message = "Validation failed: " + "; ".join(error_messages)
    
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": message,
                "request_id": request_id
            }
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    request_id = getattr(request.state, "request_id", "unknown")
    # LOG the actual exception for internal debugging
    logger.exception(f"Unhandled exception | req_id={request_id}")
    
    # RETURN safe generic error to client
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred. Please contact support with the request_id.",
                "request_id": request_id
            }
        }
    )

app.include_router(links.router)
app.include_router(redirect.router)
app.include_router(teams.router)

@app.get("/health")
@app.get("/live")
def health_check():
    """Liveness check: process is up."""
    return {"status": "healthy"}

@app.get("/ready")
async def readiness_check():
    """
    Readiness check: app can talk to critical dependencies.
    Note: Redis is treated as a non-critical dependency (Fail Open).
    """
    from redis_client import redis_client
    
    critical_errors = []
    warnings = []
    
    # Check DB (CRITICAL)
    try:
        with database.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as e:
        critical_errors.append(f"database: {str(e)}")
        
    # Check Redis (NON-CRITICAL - Fail Open)
    if not redis_client.enabled:
        warnings.append("redis: disabled or failed connection")
    else:
        try:
            await redis_client.redis.ping()
        except Exception as e:
            warnings.append(f"redis: {str(e)}")
            
    if critical_errors:
        logger.error(f"Readiness check failed (CRITICAL) | errors={critical_errors} | warnings={warnings}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "unready",
                "errors": critical_errors,
                "warnings": warnings
            }
        )
    
    if warnings:
        logger.warning(f"Readiness check partial success | warnings={warnings}")
        
    return {
        "status": "ready",
        "warnings": warnings if warnings else None
    }

# Startup and Shutdown events replaced by lifespan handler

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.port)
