from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class QuestionnaireSubmitRequest(BaseModel):
    primary_concern_category: Optional[str] = None
    concern_summary: str = Field(min_length=5, max_length=4000)
    impact_level: Optional[str] = None
    preferred_support_type: Optional[str] = None
    preferred_mode: str = "IN_PERSON"
    additional_notes: Optional[str] = None
    privacy_consent: bool = True


class TriageClassifyPreviewRequest(BaseModel):
    text: str = Field(min_length=3, max_length=4000)
    preferred_category_hint: Optional[str] = None
    impact_level: Optional[str] = None


class TriageResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    support_request_id: int
    primary_category_key: str
    primary_category_label: str
    recommended_categories: List[Dict[str, Any]]
    confidence_score: float
    needs_human_review: bool
    safety_flag: bool
    safety_guidance: Optional[str] = None
    explanation: str
    clarification_prompt: Optional[str] = None
    engine_version: str
    created_at: datetime


class SupportRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    student_user_id: int
    source: str
    primary_concern_category: Optional[str] = None
    concern_summary: str
    impact_level: Optional[str] = None
    preferred_support_type: Optional[str] = None
    preferred_mode: str
    urgency_level: str
    is_safety_escalated: bool
    is_demo: bool
    created_at: datetime
    triage_result: Optional[TriageResultOut] = None


class ChatbotMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatbotSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    student_user_id: int
    title: str
    messages: List[Dict[str, Any]]
    detected_categories: List[Dict[str, Any]]
    current_stage: str
    safety_triggered: bool
    is_closed: bool
    created_at: datetime
    updated_at: datetime


class ChatbotConvertRequest(BaseModel):
    preferred_mode: str = "IN_PERSON"
    impact_level: Optional[str] = "MODERATE"
    privacy_consent: bool = True
