from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.orm import Session
from config import settings
from database import get_db
from models import User, Team
from typing import Optional

async def verify_api_key(x_api_key: Optional[str] = Header(None), db: Session = Depends(get_db)):
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key missing"
        )
    user = db.query(User).filter(User.api_key == x_api_key).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )
    return user

async def get_current_team_admin(
    team_id: int, 
    api_key: str = Depends(verify_api_key),
    db: Session = Depends(get_db)
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    
    if team.owner_api_key != api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You are not the admin of this team"
        )
    return api_key
