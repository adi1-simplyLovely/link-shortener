import logging
import hashlib
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from database import get_db
from models import Link
from limiter import limiter
from redis_client import redis_client
from worker import record_click_task

logger = logging.getLogger(__name__)
router = APIRouter(tags=["redirect"])

def hash_ip(ip: str) -> str:
    """Privacy-preserving IP hashing."""
    return hashlib.sha256(ip.encode()).hexdigest()

@router.get("/r/{code}")
@limiter.limit("120/minute")
async def redirect_to_url(code: str, request: Request, db: Session = Depends(get_db)):
    request_id = getattr(request.state, "request_id", "unknown")
    client_ip = request.client.host if request.client else "unknown"

    # 1. Abuse Protection: Rate Limit (Redis-backed)
    if await redis_client.is_rate_limited(client_ip, limit=50, window=60):
        logger.warning(f"Abuse detected: Rate limited | ip={client_ip} | req_id={request_id}")
        raise HTTPException(status_code=429, detail="Too many redirect requests. Please try again later.")

    # 2. Cache Check (Hot Path)
    cached_url = await redis_client.get_url(code)
    
    if cached_url == "__NOT_FOUND__":
        logger.info(f"Negative cache hit | code={code} | req_id={request_id}")
        raise HTTPException(status_code=404, detail="Short link not found")
    
    if cached_url:
        logger.info(f"Cache hit | code={code} | target={cached_url} | req_id={request_id}")
        
        # Async Analytics (True Fire-and-Forget)
        click_id = f"click_{uuid.uuid4().hex}"
        import asyncio
        import anyio
        
        def submit_task_sync():
            try:
                record_click_task.apply_async(
                    kwargs={
                        "link_id": None, # Will resolve in worker via short_code
                        "short_code": code,
                        "request_id": click_id,
                        "user_agent": request.headers.get("user-agent"),
                        "referer": request.headers.get("referer"),
                        "ip_hash": hash_ip(client_ip)
                    },
                    retry=False
                )
            except Exception:
                pass 

        async def run_analytics():
            try:
                await anyio.to_thread.run_sync(submit_task_sync)
            except Exception:
                pass

        asyncio.create_task(run_analytics())
        
        return RedirectResponse(url=cached_url, status_code=307)

    # 3. Cache Miss - DB Fallback
    logger.info(f"Cache miss | code={code} | falling back to DB | req_id={request_id}")
    
    db_link = db.query(Link).filter(Link.short_code == code).first()
    
    if not db_link:
        logger.warning(f"Redirect failed | code={code} | error=not_found | req_id={request_id}")
        await redis_client.set_negative_cache(code)
        raise HTTPException(status_code=404, detail="Short link not found")
    
    # Populate cache for future requests
    await redis_client.set_url(code, db_link.original_url)
    
    # Async Analytics (True Fire-and-Forget)
    click_id = f"click_{uuid.uuid4().hex}"
    import asyncio
    import anyio
    
    def submit_task_sync():
        try:
            record_click_task.apply_async(
                kwargs={
                    "link_id": db_link.id,
                    "short_code": code,
                    "request_id": click_id,
                    "user_agent": request.headers.get("user-agent"),
                    "referer": request.headers.get("referer"),
                    "ip_hash": hash_ip(client_ip)
                },
                retry=False
            )
        except Exception:
            pass 

    async def run_analytics():
        try:
            await anyio.to_thread.run_sync(submit_task_sync)
        except Exception:
            pass

    asyncio.create_task(run_analytics())

    logger.info(f"Redirecting (DB) | code={code} | target={db_link.original_url} | req_id={request_id}")
    return RedirectResponse(url=db_link.original_url, status_code=307)
