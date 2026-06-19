from celery.app.base import logger
from celery_app import celery
from database import SessionLocal
from models import Click
from sqlalchemy.exc import IntegrityError

@celery.task(name="record_click")
def record_click(short_code: str, timestamp: str, idempotency_key: str):
    db = SessionLocal()
    try:
        click = Click(
            short_code=short_code,
            clicked_at=timestamp,
            idempotency_key=idempotency_key
        )
        db.add(click)
        db.commit()
    except IntegrityError as e:
        db.rollback()
        logger.error(f"Click insert failed | short_code={short_code} | error={str(e.orig)} | idempotency_key={idempotency_key}")
    except Exception as e:
        db.rollback()
        logger.error(f"Unexpected error in record_click task | short_code={short_code} | error={str(e)}")
    finally:
        db.close()