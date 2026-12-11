from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class SupportServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    category_id: int
    name: str
    description: str
    eligibility: Optional[str] = None
    delivery_modes: str
    typical_response_hours: int
    fallback_contact: Optional[str] = None
    is_active: bool
    is_demo: bool


class SupportCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    university_id: int
    name: str
    slug: str
    triage_key: str
    description: str
    contact_email: Optional[str] = None
    contact_location: Optional[str] = None
    is_emergency_capable: bool
    is_active: bool
    is_demo: bool
    display_order: int
    services: List[SupportServiceOut] = []


class SpecializationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    triage_key: str
    specialization_label: str
    category_id: Optional[int] = None


class AvailabilitySlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    provider_id: int
    university_id: int
    start_time: datetime
    end_time: datetime
    mode: str
    location_or_link: Optional[str] = None
    is_booked: bool
    is_active: bool
    is_demo: bool


class SupportProviderOut(BaseModel):
    id: int
    university_id: int
    staff_profile_id: int
    user_id: int
    full_name: str
    designation: str
    department_name: Optional[str] = None
    qualification: Optional[str] = None
    bio: Optional[str] = None
    office_location: Optional[str] = None
    display_title: str
    languages: str
    supported_modes: str
    primary_category_id: Optional[int] = None
    primary_category_name: Optional[str] = None
    primary_service_id: Optional[int] = None
    is_verified: bool
    is_active: bool
    accepting_referrals: bool
    is_demo: bool
    specializations: List[SpecializationOut] = []
    available_slots_count: int = 0


class CategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=100)
    triage_key: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=5)
    contact_email: Optional[str] = None
    contact_location: Optional[str] = None
    is_emergency_capable: bool = False
    display_order: int = 0


class ServiceCreateRequest(BaseModel):
    category_id: int
    name: str = Field(min_length=2, max_length=180)
    description: str = Field(min_length=5)
    eligibility: Optional[str] = None
    delivery_modes: str = "IN_PERSON,ONLINE"
    typical_response_hours: int = 24
    fallback_contact: Optional[str] = None
