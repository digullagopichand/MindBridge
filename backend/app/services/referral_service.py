from typing import Dict, Optional, Set
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models import (
    Referral,
    ReferralHistory,
    ReferralStatus,
    SupportProvider,
    User,
    UserRole,
)
from app.schemas.referral import (
    AppointmentOut,
    FollowUpOut,
    ReferralHistoryOut,
    ReferralOut,
    SupportSessionOut,
)


ALLOWED_TRANSITIONS: Dict[ReferralStatus, Set[ReferralStatus]] = {
    ReferralStatus.SUBMITTED: {
        ReferralStatus.TRIAGE_COMPLETED,
        ReferralStatus.AWAITING_PROVIDER,
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.TRIAGE_COMPLETED: {
        ReferralStatus.AWAITING_PROVIDER,
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.AWAITING_PROVIDER: {
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.REASSIGNMENT_REQUIRED,
        ReferralStatus.CANCELLED,
        ReferralStatus.CLOSED,
    },
    ReferralStatus.PROVIDER_ASSIGNED: {
    ReferralStatus.ACCEPTED,
    ReferralStatus.APPOINTMENT_PENDING,  # Allow student to request an appointment
    ReferralStatus.DECLINED,
    ReferralStatus.REASSIGNMENT_REQUIRED,
    ReferralStatus.CANCELLED,
},
    ReferralStatus.ACCEPTED: {
        ReferralStatus.APPOINTMENT_PENDING,
        ReferralStatus.APPOINTMENT_SCHEDULED,
        ReferralStatus.SUPPORT_IN_PROGRESS,
        ReferralStatus.REASSIGNMENT_REQUIRED,
        ReferralStatus.CLOSED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.APPOINTMENT_PENDING: {
        ReferralStatus.APPOINTMENT_SCHEDULED,
        ReferralStatus.ACCEPTED,
        ReferralStatus.REASSIGNMENT_REQUIRED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.APPOINTMENT_SCHEDULED: {
        ReferralStatus.SUPPORT_IN_PROGRESS,
        ReferralStatus.SUPPORT_COMPLETED,
        ReferralStatus.APPOINTMENT_PENDING,
        ReferralStatus.FOLLOW_UP_REQUIRED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.SUPPORT_IN_PROGRESS: {
        ReferralStatus.SUPPORT_COMPLETED,
        ReferralStatus.FOLLOW_UP_REQUIRED,
        ReferralStatus.CLOSED,
    },
    ReferralStatus.SUPPORT_COMPLETED: {
        ReferralStatus.FOLLOW_UP_REQUIRED,
        ReferralStatus.FOLLOW_UP_SCHEDULED,
        ReferralStatus.CLOSED,
    },
    ReferralStatus.FOLLOW_UP_REQUIRED: {
        ReferralStatus.FOLLOW_UP_SCHEDULED,
        ReferralStatus.APPOINTMENT_PENDING,
        ReferralStatus.APPOINTMENT_SCHEDULED,
        ReferralStatus.CLOSED,
    },
    ReferralStatus.FOLLOW_UP_SCHEDULED: {
        ReferralStatus.SUPPORT_IN_PROGRESS,
        ReferralStatus.SUPPORT_COMPLETED,
        ReferralStatus.APPOINTMENT_PENDING,
        ReferralStatus.FOLLOW_UP_REQUIRED,
        ReferralStatus.CLOSED,
    },
    ReferralStatus.DECLINED: {
        ReferralStatus.REASSIGNMENT_REQUIRED,
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.REASSIGNMENT_REQUIRED: {
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.AWAITING_PROVIDER,
        ReferralStatus.CANCELLED,
    },
    ReferralStatus.CANCELLED: set(),
    ReferralStatus.CLOSED: {
        ReferralStatus.FOLLOW_UP_REQUIRED,
    },
}


def transition_referral_status(
    db: Session,
    referral: Referral,
    new_status: ReferralStatus,
    actor: User,
    student_visible_update: Optional[str] = None,
    internal_note: Optional[str] = None,
    force: bool = False,
) -> ReferralHistory:
    prev_status = referral.status
    if prev_status != new_status and not force:
        allowed = ALLOWED_TRANSITIONS.get(prev_status, set())
        if new_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid referral status transition from {prev_status.value} to {new_status.value}",
            )

    referral.status = new_status
    actor_role = actor.role.value if isinstance(actor.role, UserRole) else str(actor.role)
    history = ReferralHistory(
        referral_id=referral.id,
        university_id=referral.university_id,
        previous_status=prev_status,
        new_status=new_status,
        actor_user_id=actor.id,
        actor_role=actor_role,
        student_visible_update=student_visible_update,
        internal_note=internal_note,
    )
    db.add(history)
    db.flush()
    return history


def serialize_referral(db: Session, referral: Referral, viewer: User) -> ReferralOut:
    viewer_role = viewer.role.value if isinstance(viewer.role, UserRole) else str(viewer.role)
    is_student = viewer_role == UserRole.STUDENT.value

    # Confidential session notes are strictly restricted to the assigned Staff Provider
    is_assigned_provider = False
    if viewer_role != UserRole.STUDENT.value and referral.provider_id:
        provider = (
            db.query(SupportProvider)
            .filter(SupportProvider.id == referral.provider_id)
            .first()
        )
        if provider and provider.staff_profile and provider.staff_profile.user_id == viewer.id:
            is_assigned_provider = True

    history_items = []
    for h in referral.history:
        history_items.append(
            ReferralHistoryOut(
                id=h.id,
                referral_id=h.referral_id,
                previous_status=h.previous_status.value if h.previous_status else None,
                new_status=h.new_status.value,
                actor_role=h.actor_role,
                student_visible_update=h.student_visible_update,
                internal_note=None if is_student else h.internal_note,
                created_at=h.created_at,
            )
        )

    provider_name = None
    if referral.provider and referral.provider.staff_profile and referral.provider.staff_profile.user:
        provider_name = referral.provider.staff_profile.user.full_name

    appt_items = []
    for a in sorted(referral.appointments, key=lambda x: x.scheduled_start):
        appt_items.append(
            AppointmentOut(
                id=a.id,
                university_id=a.university_id,
                referral_id=a.referral_id,
                student_user_id=a.student_user_id,
                student_name=referral.student.full_name if referral.student else None,
                provider_id=a.provider_id,
                provider_name=provider_name,
                availability_slot_id=a.availability_slot_id,
                scheduled_start=a.scheduled_start,
                scheduled_end=a.scheduled_end,
                mode=a.mode,
                location_or_link=a.location_or_link,
                status=a.status.value,
                provider_accepted=a.provider_accepted,
                student_confirmed=a.student_confirmed,
                notes=a.notes,
                cancellation_reason=a.cancellation_reason,
                reschedule_reason=a.reschedule_reason,
                is_demo=a.is_demo,
                created_at=a.created_at,
            )
        )

    session_items = []
    for s in referral.sessions:
        session_items.append(
            SupportSessionOut(
                id=s.id,
                referral_id=s.referral_id,
                appointment_id=s.appointment_id,
                provider_id=s.provider_id,
                attendance_status=s.attendance_status,
                support_delivered=s.support_delivered,
                session_summary_for_student=s.session_summary_for_student,
                # Strictly hide confidential session notes from students, welfare coordinators, admins, and other staff
                confidential_notes=s.confidential_notes if is_assigned_provider else None,
                recommended_next_step=s.recommended_next_step,
                session_completed_at=s.session_completed_at,
                created_at=s.created_at,
            )
        )

    followup_items = [
        FollowUpOut(
            id=f.id,
            referral_id=f.referral_id,
            student_user_id=f.student_user_id,
            provider_id=f.provider_id,
            reason=f.reason,
            target_date=f.target_date,
            appointment_id=f.appointment_id,
            status=f.status.value,
            created_at=f.created_at,
        )
        for f in referral.follow_ups
    ]

    triage = referral.support_request.triage_result if referral.support_request else None

    return ReferralOut(
        id=referral.id,
        university_id=referral.university_id,
        support_request_id=referral.support_request_id,
        student_user_id=referral.student_user_id,
        student_name=referral.student.full_name if referral.student else None,
        student_email=referral.student.email if referral.student else None,
        category_id=referral.category_id,
        category_name=referral.category.name if referral.category else None,
        service_id=referral.service_id,
        service_name=referral.service.name if referral.service else None,
        provider_id=referral.provider_id,
        provider_name=provider_name,
        status=referral.status.value,
        priority=referral.priority,
        student_consent_granted=referral.student_consent_granted,
        needs_human_coordination=referral.needs_human_coordination,
        welfare_coordination_notes=None if is_student else referral.welfare_coordination_notes,
        decline_reason=referral.decline_reason,
        concern_summary=(
            referral.support_request.concern_summary
            if referral.support_request
            and (
                referral.student_consent_granted
                or is_student
                or viewer_role in {UserRole.WELFARE_OFFICER.value, UserRole.ADMIN.value}
            )
            else None
        ),
        triage_primary_label=triage.primary_category_label if triage else None,
        triage_confidence=triage.confidence_score if triage else None,
        is_safety_escalated=referral.support_request.is_safety_escalated if referral.support_request else False,
        is_demo=referral.is_demo,
        created_at=referral.created_at,
        updated_at=referral.updated_at,
        history=history_items,
        appointments=appt_items,
        sessions=session_items,
        follow_ups=followup_items,
    )
