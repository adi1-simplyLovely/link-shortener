from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class Link(Base):
    __tablename__ = "links"

    id = Column(Integer, primary_key=True, index=True)
    short_code = Column(String, unique=True, index=True, nullable=False)
    original_url = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Note: We can keep the denormalized clicks count for fast reads
    click_count = Column(Integer, default=0)
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    tags_raw = Column(String, nullable=True) 
    
    # Relationship to teams
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)

    # Relationship to clicks
    clicks = relationship("Click", back_populates="link", cascade="all, delete-orphan")
    team = relationship("Team", back_populates="links")

    # Relationship to owner (principal)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    owner = relationship("User", back_populates="links")

class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    owner_api_key = Column(String, nullable=False) # Simple ownership for this module
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    links = relationship("Link", back_populates="team")
    invitations = relationship("Invitation", back_populates="team", cascade="all, delete-orphan")
    activities = relationship("Activity", back_populates="team", cascade="all, delete-orphan")

class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    email = Column(String, nullable=False)
    token = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    accepted = Column(Boolean, default=False)
    role = Column(String(20), default="member", nullable=False)
    invited_by = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    team = relationship("Team", back_populates="invitations")

class Click(Base):
    __tablename__ = "clicks"

    id = Column(Integer, primary_key=True, index=True)
    link_id = Column(Integer, ForeignKey("links.id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    user_agent = Column(String, nullable=True)
    referer = Column(String, nullable=True)
    ip_hash = Column(String, nullable=True, index=True)
    request_id = Column(String, unique=True, index=True, nullable=False)

    link = relationship("Link", back_populates="clicks")

class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    event_type = Column(String, nullable=False) # e.g., "TEAM_CREATED", "USER_JOINED"
    details = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    team = relationship("Team", back_populates="activities")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    principal_id = Column(String, unique=True, index=True, nullable=False)
    api_key = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    links = relationship("Link", back_populates="owner")