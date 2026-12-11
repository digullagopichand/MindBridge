import enum
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.utils.security import utc_now


class RequestSource(str, enum.Enum):
    QUESTIONNAIRE = "QUESTIONNAIRE"
    CHATBOT = "CHATBOT"
    DIRECT = "DIRECT"


class UrgencyLevel(str, enum.Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    URGENT_SAFETY = "URGENT_SAFETY"


class SupportRequest(Base):
    __tablename__ = "support_requests"
    __table_args__ = (
        Index("ix_support_requests_uni_student", "university_id", "student_user_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source = Column(Enum(RequestSource), nullable=False, default=RequestSource.QUESTIONNAIRE)
    primary_concern_category = Column(String(100), nullable=True)
    concern_summary = Column(Text, nullable=False)
    impact_level = Column(String(80), nullable=True)
    preferred_support_type = Column(String(100), nullable=True)
    preferred_mode = Column(String(40), nullable=False, default="IN_PERSON")
    questionnaire_answers = Column(JSON, nullable=True)
    chatbot_conversation_id = Column(
        Integer, ForeignKey("chatbot_conversations.id", ondelete="SET NULL"), nullable=True
    )
    urgency_level = Column(Enum(UrgencyLevel), nullable=False, default=UrgencyLevel.MODERATE)
    is_safety_escalated = Column(Boolean, nullable=False, default=False, index=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    student = relationship("User", foreign_keys=[student_user_id])
    triage_result = relationship(
        "TriageResult", back_populates="support_request", uselist=False, cascade="all, delete-orphan"
    )
    referrals = relationship("Referral", back_populates="support_request")
    consent_records = relationship(
        "ConsentRecord", back_populates="support_request", cascade="all, delete-orphan"
    )


class TriageResult(Base):
    __tablename__ = "triage_results"

    id = Column(Integer, primary_key=True, index=True)
    support_request_id = Column(
        Integer, ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    primary_category_key = Column(String(80), nullable=False, index=True)
    primary_category_label = Column(String(150), nullable=False)
    recommended_categories = Column(JSON, nullable=False, default=list)
    confidence_score = Column(Float, nullable=False, default=0.0)
    needs_human_review = Column(Boolean, nullable=False, default=False)
    safety_flag = Column(Boolean, nullable=False, default=False, index=True)
    safety_guidance = Column(Text, nullable=True)
    explanation = Column(Text, nullable=False)
    clarification_prompt = Column(Text, nullable=True)
    engine_version = Column(String(64), nullable=False, default="mindbridge-triage-v1")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    support_request = relationship("SupportRequest", back_populates="triage_result")


class ChatbotConversation(Base):
    __tablename__ = "chatbot_conversations"
    __table_args__ = (
        Index("ix_chatbot_uni_student", "university_id", "student_user_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False, default="Support Navigation Chat")
    messages = Column(JSON, nullable=False, default=list)
    detected_categories = Column(JSON, nullable=False, default=list)
    current_stage = Column(String(60), nullable=False, default="GREETING")
    safety_triggered = Column(Boolean, nullable=False, default=False)
    is_closed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    support_request_id = Column(
        Integer, ForeignKey("support_requests.id", ondelete="CASCADE"), nullable=True, index=True
    )
    consent_type = Column(String(80), nullable=False, default="REFERRAL_SHARING")
    consented = Column(Boolean, nullable=False, default=False)
    consent_text_version = Column(String(40), nullable=False, default="v1.0")
    scope_description = Column(Text, nullable=False)
    consented_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    support_request = relationship("SupportRequest", back_populates="consent_records")
