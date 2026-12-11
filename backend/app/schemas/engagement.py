from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CheckInCreateRequest(BaseModel):
    mood: str = Field(min_length=2, max_length=40)
    energy_level: int = Field(ge=1, le=5)
    stress_level: int = Field(ge=1, le=5)
    note: Optional[str] = Field(default=None, max_length=500)


class CheckInOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    mood: str
    energy_level: int
    stress_level: int
    note: Optional[str] = None
    check_in_date: str
    created_at: datetime


class GoalCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    category: str = Field(default="WELLBEING", max_length=60)
    target_count: int = Field(default=3, ge=1, le=14)


class GoalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    category: str
    target_count: int
    completed_count: int
    week_start: str
    status: str
    completed_at: Optional[datetime] = None
    created_at: datetime


class ActivityCompleteRequest(BaseModel):
    activity_key: str = Field(min_length=2, max_length=80)
    duration_seconds: int = Field(ge=0, le=7200)
    reflection_note: Optional[str] = Field(default=None, max_length=400)


class ModuleCompleteRequest(BaseModel):
    module_key: str = Field(min_length=2, max_length=80)
    selected_answer_index: int = Field(ge=0, le=10)
    reflection_note: Optional[str] = Field(default=None, max_length=400)


class RewardTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    activity_type: str
    points: int
    title: str
    description: Optional[str] = None
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    created_at: datetime


class BadgeOut(BaseModel):
    key: str
    title: str
    description: str
    earned: bool
    progress: str


class ActivityHistoryItemOut(BaseModel):
    kind: str
    title: str
    detail: str
    points_earned: Optional[int] = None
    created_at: datetime
