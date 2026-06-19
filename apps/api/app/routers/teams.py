from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import secrets
from database import get_db
from models import Team, Invitation, Activity
from schemas import TeamCreate, TeamResponse, InviteCreate, InviteResponse
from dependencies import verify_api_key, get_current_team_admin
from utils.email import send_invite_email

router = APIRouter(prefix="/teams", tags=["teams"], dependencies=[Depends(verify_api_key)])

@router.post("/", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(
    team: TeamCreate, 
    db: Session = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    db_team = Team(name=team.name, owner_api_key=api_key)
    db.add(db_team)
    db.commit()
    db.refresh(db_team)
    
    # Log activity
    db_activity = Activity(
        team_id=db_team.id,
        event_type="TEAM_CREATED",
        details=f"Team '{team.name}' created by {api_key}"
    )
    db.add(db_activity)
    db.commit()
    
    return db_team

@router.post("/{team_id}/invites", response_model=InviteResponse, status_code=status.HTTP_201_CREATED)
def create_invite(
    team_id: int, 
    invite_data: InviteCreate, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    api_key: str = Depends(get_current_team_admin)
):
    # 1. Verify team exists
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    
    # 2. Generate token and expiration
    token = secrets.token_urlsafe(32)[:32]
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    # 3. Create invitation
    db_invite = Invitation(
        team_id=team_id,
        email=invite_data.email,
        token=token,
        role=invite_data.role,
        invited_by=api_key, # Storing the API key as the inviter
        expires_at=expires_at
    )
    
    db.add(db_invite)
    db.commit()
    db.refresh(db_invite)
    
    # 4. Trigger background email
    background_tasks.add_task(send_invite_email, invite_data.email, token)
    
    return db_invite

@router.post("/invites/{token}/accept", status_code=status.HTTP_200_OK)
def accept_invite(token: str, db: Session = Depends(get_db)):
    # 1. Find the invitation
    invite = db.query(Invitation).filter(Invitation.token == token).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    # 2. Check if already accepted
    if invite.accepted:
        raise HTTPException(status_code=400, detail="Invitation already accepted")
    
    # 3. Check expiration
    # Note: Using datetime.utcnow() to match creation logic
    if invite.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="Invitation expired")
    
    # 4. Mark as accepted
    invite.accepted = True
    
    # 5. Log activity
    db_activity = Activity(
        team_id=invite.team_id,
        event_type="USER_JOINED",
        details=f"User with email {invite.email} joined the team."
    )
    db.add(db_activity)
    db.commit()
    
    return {"message": "Successfully joined the team", "team_id": invite.team_id}
