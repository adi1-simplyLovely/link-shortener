import logging
from datetime import datetime, timedelta
from celery import Celery
from database import SessionLocal
from models import Click, Link
from config import settings

logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery(
    "worker",
    broker=settings.redis_url,
    backend=settings.redis_url
)

# Celery Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    broker_connection_timeout=2,  # Fail fast if broker is down (2 seconds)
    broker_connection_retry=False, # DO NOT retry connection on startup or publishing
    task_publish_retry=False,     # DO NOT retry sending tasks if the broker is down
    broker_transport_options={
        "max_retries": 1,
        "interval_start": 0,
        "interval_step": 0.5,
        "interval_max": 1,
    }
)

@celery_app.task(name="record_click", bind=True, max_retries=3)
def record_click_task(self, link_id: int, short_code: str, request_id: str, user_agent: str, referer: str, ip_hash: str):
    """
    Asynchronously records a click event with idempotency protection.
    Increments the link's click_count.
    """
    db = SessionLocal()
    try:
        # 1. Idempotency Check
        existing = db.query(Click).filter(Click.request_id == request_id).first()
        if existing:
            logger.info(f"Duplicate job detected | request_id={request_id} | skipping")
            return "skipped"

        # 2. Resolve link_id if missing (e.g., on Cache Hit)
        if link_id is None:
            link = db.query(Link).filter(Link.short_code == short_code).first()
            if not link:
                logger.error(f"Link not found in worker | short_code={short_code}")
                return "failed_not_found"
            link_id = link.id
        else:
            link = db.query(Link).filter(Link.id == link_id).first()

        # 3. Record Click Event
        new_click = Click(
            link_id=link_id,
            request_id=request_id,
            user_agent=user_agent,
            referer=referer,
            ip_hash=ip_hash,
            timestamp=datetime.utcnow()
        )
        db.add(new_click)
        
        # 4. Update Link stats
        if link:
            link.click_count += 1
            link.last_accessed_at = datetime.utcnow()

        db.commit()
        
        logger.info(f"Click recorded async | short_code={short_code} | link_id={link_id} | request_id={request_id}")
        return "recorded"
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to record click | error={str(e)} | request_id={request_id}")
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=2 ** self.request.retries)
    finally:
        db.close()

@celery_app.task(name="purge_old_analytics")
def purge_old_analytics_task(retention_days: int = 30):
    """
    Deletes analytics records older than the retention window.
    """
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=retention_days)
        deleted = db.query(Click).filter(Click.timestamp < cutoff).delete()
        db.commit()
        
        logger.info(f"Purged old analytics | deleted_count={deleted} | cutoff={cutoff}")
        return deleted
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to purge analytics | error={str(e)}")
        return 0
    finally:
        db.close()
