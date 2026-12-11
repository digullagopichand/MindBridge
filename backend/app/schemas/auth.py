from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UniversityPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str
    country: str
    timezone: str
    emergency_contact_info: str
    privacy_policy_text: str
    is_demo: bool


class RegisterStudentRequest(BaseModel):
    university_id: Optional[int] = None
    university_code: Optional[str] = None
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    student_identifier: Optional[str] = Field(default=None, max_length=80)
    department: Optional[str] = Field(default=None, max_length=120)
    year_of_study: Optional[str] = Field(default=None, max_length=40)
    preferred_contact_mode: str = "IN_PERSON"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    university_code: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    is_demo: bool
    must_change_password: bool = False
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    university: UniversityPublicOut
    provider_id: Optional[int] = None
    staff_verification_status: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    permissions: Dict[str, bool] = {}


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    department: Optional[str] = None
    year_of_study: Optional[str] = None
    preferred_contact_mode: Optional[str] = None
    preferred_language: Optional[str] = None
    phone: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    data_retention_consent: Optional[bool] = None
