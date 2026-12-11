from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ReferralCreateRequest(BaseModel):
    support_request_id: int
    category_id: Optional[int] = None
    service_id: Optional[int] = None
    provider_id: Optional[int] = None
    request_human_coordination: bool = False
    consent_granted: bool = True


class ReferralAssignRequest(BaseModel):
    provider_id: int
    category_id: Optional[int] = None
    service_id: Optional[int] = None
    student_visible_update: Optional[str] = None
    internal_note: Optional[str] = None


class ReferralProviderRespondRequest(BaseModel):
    accept: bool
    reason: Optional[str] = None
    student_visible_update: Optional[str] = None


class ReferralStatusUpdateRequest(BaseModel):
    new_status: str
    student_visible_update: Optional[str] = None
    internal_note: Optional[str] = None


class ReferralHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    referral_id: int
    previous_status: Optional[str] = None
    new_status: str
    actor_role: str
    student_visible_update: Optional[str] = None
    internal_note: Optional[str] = None
    created_at: datetime


class AppointmentCreateRequest(BaseModel):
    referral_id: int
    availability_slot_id: int
    mode: str = "IN_PERSON"
    notes: Optional[str] = None


class AppointmentOfferRequest(BaseModel):
    referral_id: int
    availability_slot_id: int
    mode: str = "IN_PERSON"
    notes: Optional[str] = None


class AppointmentActionRequest(BaseModel):
    reason: Optional[str] = None


class AppointmentRescheduleRequest(BaseModel):
    new_availability_slot_id: int
    reason: Optional[str] = None


class AvailabilityCreateRequest(BaseModel):
    start_time: datetime
    end_time: datetime
    mode: str = "BOTH"
    location_or_link: Optional[str] = None
    provider_id: Optional[int] = None


class SessionCompleteRequest(BaseModel):
    attendance_status: str = "ATTENDED"  # ATTENDED, NO_SHOW
    support_delivered: bool = True
    session_summary_for_student: Optional[str] = None
    confidential_notes: Optional[str] = None
    recommended_next_step: Optional[str] = None  # FOLLOW_UP_REQUIRED, CLOSED, SUPPORT_COMPLETED


class FollowUpCreateRequest(BaseModel):
    referral_id: int
    reason: str = Field(min_length=3, max_length=1500)
    target_date: Optional[datetime] = None


class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    referral_id: int
    student_user_id: int
    provider_id: Optional[int] = None
    reason: str
    target_date: Optional[datetime] = None
    appointment_id: Optional[int] = None
    status: str
    created_at: datetime


class SupportSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    referral_id: int
    appointment_id: Optional[int] = None
    provider_id: int
    attendance_status: str
    support_delivered: bool
    session_summary_for_student: Optional[str] = None
    confidential_notes: Optional[str] = None
    recommended_next_step: Optional[str] = None
    session_completed_at: Optional[datetime] = None
    created_at: datetime


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    referral_id: int
    student_user_id: int
    student_name: Optional[str] = None
    provider_id: int
    provider_name: Optional[str] = None
    availability_slot_id: Optional[int] = None
    scheduled_start: datetime
    scheduled_end: datetime
    mode: str
    location_or_link: Optional[str] = None
    status: str
    provider_accepted: bool
    student_confirmed: bool
    notes: Optional[str] = None
    cancellation_reason: Optional[str] = None
    reschedule_reason: Optional[str] = None
    is_demo: bool
    created_at: datetime


class ReferralOut(BaseModel):
    id: int
    university_id: int
    support_request_id: int
    student_user_id: int
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    service_id: Optional[int] = None
    service_name: Optional[str] = None
    provider_id: Optional[int] = None
    provider_name: Optional[str] = None
    status: str
    priority: str
    student_consent_granted: bool
    needs_human_coordination: bool
    welfare_coordination_notes: Optional[str] = None
    decline_reason: Optional[str] = None
    concern_summary: Optional[str] = None
    triage_primary_label: Optional[str] = None
    triage_confidence: Optional[float] = None
    is_safety_escalated: bool = False
    is_demo: bool
    created_at: datetime
    updated_at: datetime
    history: List[ReferralHistoryOut] = []
    appointments: List[AppointmentOut] = []
    sessions: List[SupportSessionOut] = []
    follow_ups: List[FollowUpOut] = []
