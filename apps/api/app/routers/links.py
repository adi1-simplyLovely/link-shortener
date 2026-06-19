import string
import random
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import text, or_
from database import get_db
from models import Link, User, Click
from schemas import LinkCreate, LinkResponse, LinkStatsResponse, AnalyticsResponse
from dependencies import verify_api_key
from limiter import limiter
from sqlalchemy.exc import IntegrityError
import logging
from datetime import datetime

from redis_client import redis_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/links", tags=["links"], dependencies=[Depends(verify_api_key)])

@router.delete("/{short_code}")
@limiter.limit("10/minute")
async def delete_link(
    short_code: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    request_id = getattr(request.state, "request_id", "unknown")
    
    db_link = db.query(Link).filter(
        Link.short_code == short_code,
        Link.owner_id == current_user.id
    ).first()
    
    if not db_link:
        # Protect metadata: if it belongs to someone else, return 404
        logger.warning(f"Delete failed | code={short_code} | error=not_found_or_forbidden | req_id={request_id}")
        raise HTTPException(status_code=404, detail="Short link not found")
        
    # 1. Invalidate Cache FIRST (to prevent race conditions)
    await redis_client.delete_url(short_code)
    
    # 2. Delete from DB
    db.delete(db_link)
    db.commit()
    
    logger.info(f"Link deleted | short_code={short_code} | owner_id={current_user.id} | req_id={request_id}")
    return {"message": "Link deleted successfully"}

def generate_short_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(random.choice(chars) for _ in range(length))

@router.post("/", response_model=LinkResponse)
@limiter.limit("30/minute")
def create_link(
    request: Request, 
    link: LinkCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    max_retries = 5
    for attempt in range(max_retries):
        code = generate_short_code()
        
        tags_str = ",".join(link.tags) if link.tags else None
        new_link = Link(
            original_url=link.original_url,
            short_code=code,
            tags_raw=tags_str,
            owner_id=current_user.id
        )
        
        try:
            db.add(new_link)
            db.commit()
            db.refresh(new_link)
            break
        except IntegrityError:
            db.rollback()
            if attempt == max_retries - 1:
                logger.error(f"Failed to generate unique code after {max_retries} attempts")
                raise HTTPException(status_code=500, detail="Could not generate unique short code")
            continue
    
    new_link.tags = new_link.tags_raw.split(",") if new_link.tags_raw else []
    
    # Log creation (Sanitized against log injection)
    req_id = getattr(request.state, "request_id", "unknown")
    safe_url = link.original_url.replace("\n", "\\n").replace("\r", "\\r")
    logger.info(
        f"Link created | short_code={new_link.short_code} | url={safe_url} | req_id={req_id}"
    )
    
    # Watchdog log (timezone check)
    app_time = datetime.utcnow()
    db_time = new_link.created_at
    # If created_at is naive, we might need to handle it. 
    # But in models.py it is timezone=True.
    if db_time:
        delta_hours = abs((app_time.replace(tzinfo=db_time.tzinfo) - db_time).total_seconds()) // 3600
        logger.info(
            f"Watchdog check | app_time={app_time} | db_time={db_time} | delta_hours={delta_hours} | req_id={req_id}"
        )

    return new_link

@router.get("/admin/", response_model=List[LinkResponse])
@limiter.limit("60/minute")
def get_paginated_links(
    request: Request,
    q: Optional[str] = None,
    page: int = 1, 
    limit: int = 10, 
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    # Filter by owner_id
    offset = (page - 1) * limit
    query = db.query(Link).filter(Link.owner_id == current_user.id)
    
    if q:
        search_pattern = f"%{q}%"
        query = query.filter(
            or_(
                Link.original_url.ilike(search_pattern),
                Link.tags_raw.ilike(search_pattern)
            )
        )
        
    links = query.order_by(Link.id.asc()).offset(offset).limit(limit).all()
    for link in links:
        link.tags = link.tags_raw.split(",") if link.tags_raw else []
    return links

@router.get("/{short_code}/stats", response_model=LinkStatsResponse)
@limiter.limit("60/minute")
def get_link_stats(
    short_code: str, 
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    db_link = db.query(Link).filter(
        Link.short_code == short_code,
        Link.owner_id == current_user.id
    ).first()
    
    if not db_link:
        # Return 404 even if it exists but belongs to someone else (metadata protection)
        raise HTTPException(status_code=404, detail="Short link not found")
    
    # Map tags and fetch last 10 clicks
    db_link.tags = db_link.tags_raw.split(",") if db_link.tags_raw else []
    db_link.last_clicks = db_link.clicks[-10:] # Last 10 clicks
    return db_link

@router.patch("/{short_code}", response_model=LinkResponse)
@limiter.limit("10/minute")
async def update_link(
    short_code: str,
    link_update: LinkCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    request_id = getattr(request.state, "request_id", "unknown")
    
    db_link = db.query(Link).filter(
        Link.short_code == short_code,
        Link.owner_id == current_user.id
    ).first()
    
    if not db_link:
        raise HTTPException(status_code=404, detail="Short link not found")
        
    db_link.original_url = link_update.original_url
    if link_update.tags:
        db_link.tags_raw = ",".join(link_update.tags)
    
    db.commit()
    db.refresh(db_link)
    
    # FIX: Correctly invalidate Redis cache on update
    await redis_client.delete_url(short_code)
    
    logger.info(f"Link updated | short_code={short_code} | req_id={request_id}")
    
    db_link.tags = db_link.tags_raw.split(",") if db_link.tags_raw else []
    return db_link

@router.get("/{short_code}/analytics", response_model=AnalyticsResponse)
@limiter.limit("20/minute")
async def get_link_analytics(
    short_code: str,
    request: Request,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(verify_api_key)
):
    """
    Returns aggregated analytics for a specific link within an optional time window.
    """
    request_id = getattr(request.state, "request_id", "unknown")
    
    db_link = db.query(Link).filter(
        Link.short_code == short_code,
        Link.owner_id == current_user.id
    ).first()
    
    if not db_link:
        raise HTTPException(status_code=404, detail="Short link not found")
    
    # 1. Base Query
    query = db.query(Click).filter(Click.link_id == db_link.id)
    
    # 2. Time Filtering
    if from_date:
        query = query.filter(Click.timestamp >= from_date)
    if to_date:
        query = query.filter(Click.timestamp <= to_date)
    
    # 3. Aggregate
    clicks_in_window = query.count()
    
    last_click = query.order_by(Click.timestamp.desc()).first()
    last_clicked_at = last_click.timestamp if last_click else None
    
    logger.info(f"Analytics retrieved | short_code={short_code} | clicks={clicks_in_window} | req_id={request_id}")
    
    return {
        "short_code": short_code,
        "total_clicks": db_link.click_count,
        "clicks_in_window": clicks_in_window,
        "last_clicked_at": last_clicked_at,
        "start_date": from_date,
        "end_date": to_date
    }
