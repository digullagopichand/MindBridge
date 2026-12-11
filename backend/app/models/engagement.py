from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from app.database import Base
from app.utils.security import utc_now


class RewardTransaction(Base):
    __tablename__ = "reward_transactions"
    __table_args__ = (
        UniqueConstraint("student_user_id", "unique_event_key", name="uq_reward_student_event"),
        Index("ix_reward_tx_student_time", "student_user_id", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type = Column(String(60), nullable=False, index=True)
    points = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(String(300), nullable=True)
    reference_type = Column(String(60), nullable=True)
    reference_id = Column(Integer, nullable=True)
    unique_event_key = Column(String(120), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class WellbeingCheckIn(Base):
    __tablename__ = "wellbeing_checkins"
    __table_args__ = (
        Index("ix_checkins_student_date", "student_user_id", "check_in_date"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    mood = Column(String(40), nullable=False)
    energy_level = Column(Integer, nullable=False)
    stress_level = Column(Integer, nullable=False)
    note = Column(String(500), nullable=True)
    check_in_date = Column(String(10), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class StudentGoal(Base):
    __tablename__ = "student_goals"
    __table_args__ = (
        Index("ix_goals_student_status", "student_user_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    category = Column(String(60), nullable=False, default="WELLBEING")
    target_count = Column(Integer, nullable=False, default=3)
    completed_count = Column(Integer, nullable=False, default=0)
    week_start = Column(String(10), nullable=False, index=True)
    status = Column(String(30), nullable=False, default="ACTIVE", index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class SelfCareCompletion(Base):
    __tablename__ = "self_care_completions"
    __table_args__ = (
        Index("ix_self_care_student_kind", "student_user_id", "item_kind", "item_key"),
    )

    id = Column(Integer, primary_key=True, index=True)
    university_id = Column(Integer, ForeignKey("universities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    item_kind = Column(String(30), nullable=False)  # ACTIVITY or MODULE
    item_key = Column(String(80), nullable=False)
    item_title = Column(String(160), nullable=False)
    duration_seconds = Column(Integer, nullable=False, default=0)
    reflection_note = Column(String(400), nullable=True)
    completed_date = Column(String(10), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
