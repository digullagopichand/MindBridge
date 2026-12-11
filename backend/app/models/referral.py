import enum
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.utils.security import utc_now


class ReferralStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    TRIAGE_COMPLETED = "TRIAGE_COMPLETED"
    AWAITING_PROVIDER = "AWAITING_PROVIDER"
    PROVIDER_ASSIGNED = "PROVIDER_ASSIGNED"
    ACCEPTED = "ACCEPTED"
    APPOINTMENT_PENDING = "APPOINTMENT_PENDING"
    APPOINTMENT_SCHEDULED = "APPOINTMENT_SCHEDULED"
    SUPPORT_IN_PROGRESS = "SUPPORT_IN_PROGRESS"
    SUPPORT_COMPLETED = "SUPPORT_COMPLETED"
    FOLLOW_UP_REQUIRED = "FOLLOW_UP_REQUIRED"
    FOLLOW_UP_SCHEDULED = "FOLLOW_UP_SCHEDULED"
    CLOSED = "CLOSED"
    DECLINED = "DECLINED"
    CANCELLED = "CANCELLED"
    REASSIGNMENT_REQUIRED = "REASSIGNMENT_REQUIRED"


class AppointmentStatus(str, enum.Enum):
    REQUESTED = "REQUESTED"
    PROVIDER_OFFERED = "PROVIDER_OFFERED"
    CONFIRMED = "CONFIRMED"
    RESCHEDULE_REQUESTED = "RESCHEDULE_REQUESTED"
    RESCHEDULED = "RESCHEDULED"
    CANCELLED = "CANCELLED"
    ATTENDED = "ATTENDED"
    NO_SHOW = "NO_SHOW"
    COMPLETED = "COMPLETED"


class FollowUpStatus(str, enum.Enum):
    REQUESTED = "REQUESTED"
    SCHEDULED = "SCHEDULED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = (
        Index("ix_referrals_uni_status", "university_id", "status"),
        Index("ix_referrals_provider_status", "provider_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    support_request_id = Column(
        Integer, ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(
        Integer, ForeignKey("support_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    service_id = Column(
        Integer, ForeignKey("support_services.id", ondelete="SET NULL"), nullable=True, index=True
    )
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assigned_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(ReferralStatus), nullable=False, default=ReferralStatus.SUBMITTED, index=True)
    priority = Column(String(40), nullable=False, default="NORMAL", index=True)
    student_consent_granted = Column(Boolean, nullable=False, default=False)
    needs_human_coordination = Column(Boolean, nullable=False, default=False)
    welfare_coordination_notes = Column(Text, nullable=True)
    decline_reason = Column(Text, nullable=True)
    provider_responded_at = Column(DateTime(timezone=True), nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    support_request = relationship("SupportRequest", back_populates="referrals")
    student = relationship("User", foreign_keys=[student_user_id])
    category = relationship("SupportCategory")
    service = relationship("SupportService")
    provider = relationship("SupportProvider")
    history = relationship(
        "ReferralHistory",
        back_populates="referral",
        order_by="ReferralHistory.created_at.asc()",
        cascade="all, delete-orphan",
    )
    appointments = relationship("Appointment", back_populates="referral", cascade="all, delete-orphan")
    sessions = relationship("SupportSession", back_populates="referral", cascade="all, delete-orphan")
    follow_ups = relationship("FollowUp", back_populates="referral", cascade="all, delete-orphan")


class ReferralHistory(Base):
    __tablename__ = "referral_history"
    __table_args__ = (
        Index("ix_referral_history_ref_time", "referral_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    referral_id = Column(Integer, ForeignKey("referrals.id", ondelete="CASCADE"), nullable=False, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status = Column(Enum(ReferralStatus), nullable=True)
    new_status = Column(Enum(ReferralStatus), nullable=False)
    actor_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role = Column(String(40), nullable=False)
    student_visible_update = Column(Text, nullable=True)
    internal_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    referral = relationship("Referral", back_populates="history")
    actor = relationship("User", foreign_keys=[actor_user_id])


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        Index("ix_appointments_provider_start", "provider_id", "scheduled_start"),
        Index("ix_appointments_uni_status", "university_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    referral_id = Column(Integer, ForeignKey("referrals.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    availability_slot_id = Column(
        Integer, ForeignKey("provider_availability.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scheduled_start = Column(DateTime(timezone=True), nullable=False)
    scheduled_end = Column(DateTime(timezone=True), nullable=False)
    mode = Column(String(40), nullable=False, default="IN_PERSON")
    location_or_link = Column(String(255), nullable=True)
    status = Column(
        Enum(AppointmentStatus), nullable=False, default=AppointmentStatus.REQUESTED, index=True
    )
    provider_accepted = Column(Boolean, nullable=False, default=False)
    student_confirmed = Column(Boolean, nullable=False, default=False)
    notes = Column(Text, nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    reschedule_reason = Column(Text, nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    referral = relationship("Referral", back_populates="appointments")
    student = relationship("User", foreign_keys=[student_user_id])
    provider = relationship("SupportProvider")
    availability_slot = relationship("ProviderAvailability")
    session = relationship("SupportSession", back_populates="appointment", uselist=False)


class SupportSession(Base):
    __tablename__ = "support_sessions"

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    referral_id = Column(Integer, ForeignKey("referrals.id", ondelete="CASCADE"), nullable=False, index=True)
    appointment_id = Column(
        Integer, ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True, unique=True
    )
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    attendance_status = Column(String(40), nullable=False, default="ATTENDED")
    support_delivered = Column(Boolean, nullable=False, default=False)
    session_summary_for_student = Column(Text, nullable=True)
    # Strictly confidential: accessible ONLY to the assigned Counsellor/Provider
    confidential_notes = Column(Text, nullable=True)
    recommended_next_step = Column(String(120), nullable=True)
    session_completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    referral = relationship("Referral", back_populates="sessions")
    appointment = relationship("Appointment", back_populates="session")


class FollowUp(Base):
    __tablename__ = "follow_ups"

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    referral_id = Column(Integer, ForeignKey("referrals.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(
        Integer, ForeignKey("support_providers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    requested_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reason = Column(Text, nullable=False)
    target_date = Column(DateTime(timezone=True), nullable=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(FollowUpStatus), nullable=False, default=FollowUpStatus.REQUESTED, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    referral = relationship("Referral", back_populates="follow_ups")
