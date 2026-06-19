from pydantic import BaseModel, HttpUrl, field_validator
from datetime import datetime
from typing import Optional, List

class LinkBase(BaseModel):
    original_url: str
    tags: Optional[List[str]] = []

class LinkCreate(LinkBase):
    @field_validator("original_url")
    @classmethod
    def validate_url_scheme(cls, v: str) -> str:
        v = v.strip()
        lower_v = v.lower()
        if not (lower_v.startswith("http://") or lower_v.startswith("https://")):
            raise ValueError("URL must start with http:// or https://")
        try:
            HttpUrl(v)
        except Exception:
            raise ValueError("Invalid URL format")
        return v

class ClickResponse(BaseModel):
    timestamp: datetime
    user_agent: Optional[str]
    referer: Optional[str]
    ip_hash: Optional[str]

    class Config:
        from_attributes = True

class LinkResponse(LinkBase):
    id: int
    short_code: str
    click_count: int
    created_at: datetime

    class Config:
        from_attributes = True

class LinkStatsResponse(LinkResponse):
    last_clicks: List[ClickResponse]

    class Config:
        from_attributes = True

class AnalyticsResponse(BaseModel):
    short_code: str
    total_clicks: int
    clicks_in_window: int
    last_clicked_at: Optional[datetime]
    start_date: Optional[datetime]
    end_date: Optional[datetime]

class TeamCreate(BaseModel):
    name: str

class TeamResponse(BaseModel):
    id: int
    name: str
    created_at: datetime

    class Config:
        from_attributes = True

class InviteCreate(BaseModel):
    email: str
    role: str = "member"

class InviteResponse(BaseModel):
    id: int
    team_id: int
    email: str
    token: str
    expires_at: datetime
    role: str
    invited_by: str

    class Config:
        from_attributes = True

class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str

class ErrorResponse(BaseModel):
    error: ErrorDetail
