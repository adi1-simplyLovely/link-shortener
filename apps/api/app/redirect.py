from routers.links import router
from fastapi import APIRouter
from fastapi import HTTPException
from models import Link
from database import get_db
from fastapi import Depends
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse
from tasks import record_click
from datetime import datetime
import uuid

@router.get("/r/{code}")
def redirect_to_url(code: str, db: Session = Depends(get_db)):
    db_link = db.query(Link).filter(Link.short_code == code).first()
    if not db_link:
        raise HTTPException(status_code=404, detail="Short link not found")
    
    record_click.delay(
        short_code=code,
        timestamp=datetime.utcnow().isoformat(),
        idempotency_key=str(uuid.uuid4())
    )
    return RedirectResponse(url=db_link.original_url, status_code=307)