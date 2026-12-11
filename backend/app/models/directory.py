import enum
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.utils.security import utc_now


class AppointmentMode(str, enum.Enum):
    IN_PERSON = "IN_PERSON"
    ONLINE = "ONLINE"
    BOTH = "BOTH"


class SupportCategory(Base):
    __tablename__ = "support_categories"
    __table_args__ = (
        UniqueConstraint("university_id", "slug", name="uq_category_university_slug"),
        Index("ix_support_categories_university_active", "university_id", "is_active"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    slug = Column(String(100), nullable=False, index=True)
    triage_key = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    contact_email = Column(String(255), nullable=True)
    contact_location = Column(String(200), nullable=True)
    is_emergency_capable = Column(Boolean, nullable=False, default=False)
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    display_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    university = relationship("University", back_populates="support_categories")
    services = relationship("SupportService", back_populates="category", cascade="all, delete-orphan")


class SupportService(Base):
    __tablename__ = "support_services"
    __table_args__ = (
        Index("ix_support_services_university_cat", "university_id", "category_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(
        Integer, ForeignKey("support_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = Column(String(180), nullable=False)
    description = Column(Text, nullable=False)
    eligibility = Column(String(255), nullable=True)
    delivery_modes = Column(String(100), nullable=False, default="IN_PERSON,ONLINE")
    typical_response_hours = Column(Integer, nullable=False, default=24)
    fallback_contact = Column(String(255), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    category = relationship("SupportCategory", back_populates="services")
    providers = relationship("SupportProvider", back_populates="primary_service")


class SupportProvider(Base):
    __tablename__ = "support_providers"
    __table_args__ = (
        Index("ix_support_providers_uni_active_verified", "university_id", "is_active", "is_verified"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    staff_profile_id = Column(
        Integer, ForeignKey("staff_profiles.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    primary_category_id = Column(
        Integer, ForeignKey("support_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    primary_service_id = Column(
        Integer, ForeignKey("support_services.id", ondelete="SET NULL"), nullable=True, index=True
    )
    display_title = Column(String(180), nullable=False)
    languages = Column(String(150), nullable=False, default="English")
    supported_modes = Column(String(80), nullable=False, default="IN_PERSON,ONLINE")
    is_verified = Column(Boolean, nullable=False, default=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    accepting_referrals = Column(Boolean, nullable=False, default=True)
    max_active_referrals = Column(Integer, nullable=False, default=15)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    staff_profile = relationship("StaffProfile", back_populates="support_provider")
    primary_category = relationship("SupportCategory")
    primary_service = relationship("SupportService", back_populates="providers")
    specializations = relationship(
        "ProviderSpecialization", back_populates="provider", cascade="all, delete-orphan"
    )
    availability_slots = relationship(
        "ProviderAvailability", back_populates="provider", cascade="all, delete-orphan"
    )


class ProviderSpecialization(Base):
    __tablename__ = "provider_specializations"
    __table_args__ = (
        UniqueConstraint("provider_id", "triage_key", name="uq_provider_triage_key"),
    )

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(
        Integer, ForeignKey("support_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    triage_key = Column(String(80), nullable=False, index=True)
    specialization_label = Column(String(150), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    provider = relationship("SupportProvider", back_populates="specializations")


class ProviderAvailability(Base):
    __tablename__ = "provider_availability"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_availability_end_after_start"),
        Index("ix_availability_provider_start", "provider_id", "start_time", "is_booked"),
    )

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    start_time = Column(DateTime(timezone=True), nullable=False, index=True)
    end_time = Column(DateTime(timezone=True), nullable=False)
    mode = Column(Enum(AppointmentMode), nullable=False, default=AppointmentMode.BOTH)
    location_or_link = Column(String(255), nullable=True)
    is_booked = Column(Boolean, nullable=False, default=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    provider = relationship("SupportProvider", back_populates="availability_slots")
