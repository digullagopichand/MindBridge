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
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.utils.security import utc_now


class UserRole(str, enum.Enum):
    STUDENT = "STUDENT"
    COUNSELLOR = "COUNSELLOR"
    ACADEMIC_COORDINATOR = "ACADEMIC_COORDINATOR"
    WELFARE_OFFICER = "WELFARE_OFFICER"
    CAREER_ADVISOR = "CAREER_ADVISOR"
    FINANCIAL_ASSISTANCE_OFFICER = "FINANCIAL_ASSISTANCE_OFFICER"
    HOSTEL_WARDEN = "HOSTEL_WARDEN"
    ANTI_RAGGING_OFFICER = "ANTI_RAGGING_OFFICER"
    COMMITTEE_OFFICER = "COMMITTEE_OFFICER"
    ACCESSIBILITY_COORDINATOR = "ACCESSIBILITY_COORDINATOR"
    HEALTH_CENTRE_STAFF = "HEALTH_CENTRE_STAFF"
    PEER_SUPPORT_COORDINATOR = "PEER_SUPPORT_COORDINATOR"
    ADMIN = "ADMIN"


DEPARTMENT_STAFF_ROLES = {
    UserRole.COUNSELLOR,
    UserRole.ACADEMIC_COORDINATOR,
    UserRole.WELFARE_OFFICER,
    UserRole.CAREER_ADVISOR,
    UserRole.FINANCIAL_ASSISTANCE_OFFICER,
    UserRole.HOSTEL_WARDEN,
    UserRole.ANTI_RAGGING_OFFICER,
    UserRole.COMMITTEE_OFFICER,
    UserRole.ACCESSIBILITY_COORDINATOR,
    UserRole.HEALTH_CENTRE_STAFF,
    UserRole.PEER_SUPPORT_COORDINATOR,
}


class VerificationStatus(str, enum.Enum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    SUSPENDED = "SUSPENDED"


class University(Base):
    __tablename__ = "universities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), nullable=False, unique=True, index=True)
    domain = Column(String(120), nullable=True)
    country = Column(String(100), nullable=False, default="India")
    timezone = Column(String(64), nullable=False, default="Asia/Kolkata")
    emergency_contact_info = Column(
        Text,
        nullable=False,
        default="Campus Security Desk (24x7) | Tele-MANAS National Helpline: 14416 | Emergency: 112",
    )
    data_retention_days = Column(Integer, nullable=False, default=365)
    privacy_policy_text = Column(
        Text,
        nullable=False,
        default=(
            "MindBridge collects only the minimum information needed to connect you with authorized "
            "university support professionals. Counselling notes are strictly confidential and never "
            "shared with unauthorized staff or students. You may request data export or deletion "
            "at any time subject to institutional safety policies."
        ),
    )
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    users = relationship("User", back_populates="university", cascade="all, delete-orphan")
    support_categories = relationship(
        "SupportCategory", back_populates="university", cascade="all, delete-orphan"
    )


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("university_id", "email", name="uq_user_university_email"),
        Index("ix_users_university_role", "university_id", "role"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=False)
    role = Column(
        Enum(UserRole, length=50, create_constraint=False, native_enum=False),
        nullable=False,
        index=True,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    must_change_password = Column(Boolean, nullable=False, default=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    university = relationship("University", back_populates="users")
    student_profile = relationship(
        "StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    staff_profile = relationship(
        "StaffProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_identifier = Column(String(80), nullable=True, index=True)
    department = Column(String(120), nullable=True)
    year_of_study = Column(String(40), nullable=True)
    preferred_contact_mode = Column(String(40), nullable=False, default="IN_PERSON")
    preferred_language = Column(String(50), nullable=False, default="English")
    phone = Column(String(30), nullable=True)
    emergency_contact_name = Column(String(120), nullable=True)
    emergency_contact_phone = Column(String(30), nullable=True)
    data_retention_consent = Column(Boolean, nullable=False, default=True)
    deletion_requested_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="student_profile")


class StaffProfile(Base):
    __tablename__ = "staff_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    staff_identifier = Column(String(80), nullable=True, index=True)
    designation = Column(String(150), nullable=False)
    department_id = Column(
        Integer, ForeignKey("support_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    department_name = Column(String(150), nullable=True)
    qualification = Column(String(200), nullable=True)
    bio = Column(Text, nullable=True)
    office_location = Column(String(150), nullable=True)
    verification_status = Column(
        Enum(VerificationStatus), nullable=False, default=VerificationStatus.PENDING, index=True
    )
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="staff_profile")
    department = relationship("SupportCategory", foreign_keys=[department_id])
    verifications = relationship(
        "StaffVerification", back_populates="staff_profile", cascade="all, delete-orphan"
    )
    support_provider = relationship(
        "SupportProvider", back_populates="staff_profile", uselist=False, cascade="all, delete-orphan"
    )


class StaffVerification(Base):
    __tablename__ = "staff_verifications"

    id = Column(Integer, primary_key=True, index=True)
    staff_profile_id = Column(
        Integer, ForeignKey("staff_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    verified_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(VerificationStatus), nullable=False, default=VerificationStatus.PENDING)
    credential_reference = Column(String(200), nullable=True)
    notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    staff_profile = relationship("StaffProfile", back_populates="verifications")
