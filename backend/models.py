from typing import Dict, Optional
from pydantic import BaseModel


class Participant(BaseModel):
    name: str
    email: str
    gender: str
    city: str
    status: str
    source: str
    registered_at: str


class ParticipantCreate(BaseModel):
    """Schema untuk request body POST /api/participants (Use Case 3)."""
    name: str
    email: str
    gender: Optional[str] = None
    city: Optional[str] = None
    status: str = "registered"
    registered_at: Optional[str] = None


class CityStat(BaseModel):
    total: int
    active: int
    attended: int
    waitlisted: int
    quota: int
    rate: float


class SummaryResponse(BaseModel):
    total_participants: int
    active_participants: int
    waitlisted_participants: int
    by_gender: Dict[str, int]
    by_city: Dict[str, CityStat]
    attendance_rate: float


class CancelResponse(BaseModel):
    cancelled_email: str
    promoted_participant: Optional[Participant] = None
