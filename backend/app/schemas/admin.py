from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[int] = None
    is_read: bool
    email_dispatched: bool
    created_at: datetime


class StaffVerificationActionRequest(BaseModel):
    status: str  # VERIFIED, REJECTED, SUSPENDED
    credential_reference: Optional[str] = None
    notes: Optional[str] = None


class CreateStaffProviderRequest(BaseModel):
    email: EmailStr
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    role: str = "COUNSELLOR"
    designation: str = Field(min_length=2, max_length=150)
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    qualification: Optional[str] = None
    office_location: Optional[str] = None
    primary_category_id: Optional[int] = None
    primary_service_id: Optional[int] = None
    display_title: Optional[str] = None
    languages: str = "English"
    supported_modes: str = "IN_PERSON,ONLINE"
    specializations: List[Dict[str, Any]] = []
    auto_verify: bool = False
    require_password_change: bool = True


class StaffUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    department_id: Optional[int] = None
    designation: Optional[str] = Field(default=None, min_length=2, max_length=150)
    qualification: Optional[str] = None
    office_location: Optional[str] = None
    is_active: Optional[bool] = None
    verification_status: Optional[str] = None
    accepting_referrals: Optional[bool] = None


class StaffStatusUpdateRequest(BaseModel):
    is_active: bool


class ResetStaffPasswordRequest(BaseModel):
    temporary_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class ProviderUpdateRequest(BaseModel):
    is_verified: Optional[bool] = None
    is_active: Optional[bool] = None
    accepting_referrals: Optional[bool] = None
    display_title: Optional[str] = None
    primary_category_id: Optional[int] = None
    primary_service_id: Optional[int] = None
    supported_modes: Optional[str] = None
    languages: Optional[str] = None
    specializations: Optional[List[Dict[str, Any]]] = None


class UserRoleUpdateRequest(BaseModel):
    role: str
    is_active: Optional[bool] = None


class UniversityConfigUpdateRequest(BaseModel):
    name: Optional[str] = None
    timezone: Optional[str] = None
    emergency_contact_info: Optional[str] = None
    data_retention_days: Optional[int] = Field(default=None, ge=30, le=3650)
    privacy_policy_text: Optional[str] = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: Optional[int] = None
    actor_user_id: Optional[int] = None
    actor_role: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: datetime
