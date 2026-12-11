from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.middleware.auth import enforce_same_university, get_current_user, require_roles
from app.models import (
    Appointment,
    AppointmentMode,
    AppointmentStatus,
    DEPARTMENT_STAFF_ROLES,
    FollowUp,
    FollowUpStatus,
    ProviderAvailability,
    Referral,
    ReferralStatus,
    StaffProfile,
    SupportProvider,
    SupportSession,
    User,
    UserRole,
)
from app.schemas.referral import (
    AppointmentActionRequest,
    AppointmentCreateRequest,
    AppointmentOfferRequest,
    AppointmentOut,
    AppointmentRescheduleRequest,
    AvailabilityCreateRequest,
    FollowUpCreateRequest,
    FollowUpOut,
    SessionCompleteRequest,
    SupportSessionOut,
)
from app.schemas.directory import AvailabilitySlotOut
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification
from app.services.rbac_service import get_role_permissions, is_department_staff
from app.services.referral_service import transition_referral_status
from app.services.reward_service import award_points
from app.utils.security import utc_now

router = APIRouter(prefix="/api/appointments", tags=["Appointments & Sessions"])


def _link_open_followup(db: Session, referral_id: int, appointment_id: int) -> None:
    open_fu = (
        db.query(FollowUp)
        .filter(
            FollowUp.referral_id == referral_id,
            FollowUp.status == FollowUpStatus.REQUESTED,
            FollowUp.appointment_id.is_(None),
        )
        .order_by(FollowUp.created_at.asc())
        .first()
    )
    if open_fu:
        open_fu.status = FollowUpStatus.SCHEDULED
        open_fu.appointment_id = appointment_id


def _get_staff_provider(db: Session, user: User) -> SupportProvider:
    staff = db.query(StaffProfile).filter(StaffProfile.user_id == user.id).first()
    if not staff or not staff.support_provider:
        raise HTTPException(status_code=403, detail="No provider profile linked to this account")
    return staff.support_provider


def _serialize_appointment(appt: Appointment) -> AppointmentOut:
    provider_name = None
    if appt.provider and appt.provider.staff_profile and appt.provider.staff_profile.user:
        provider_name = appt.provider.staff_profile.user.full_name
    return AppointmentOut(
        id=appt.id,
        university_id=appt.university_id,
        referral_id=appt.referral_id,
        student_user_id=appt.student_user_id,
        student_name=appt.student.full_name if appt.student else None,
        provider_id=appt.provider_id,
        provider_name=provider_name,
        availability_slot_id=appt.availability_slot_id,
        scheduled_start=appt.scheduled_start,
        scheduled_end=appt.scheduled_end,
        mode=appt.mode,
        location_or_link=appt.location_or_link,
        status=appt.status.value,
        provider_accepted=appt.provider_accepted,
        student_confirmed=appt.student_confirmed,
        notes=appt.notes,
        cancellation_reason=appt.cancellation_reason,
        reschedule_reason=appt.reschedule_reason,
        is_demo=appt.is_demo,
        created_at=appt.created_at,
    )


@router.post("/availability", response_model=AvailabilitySlotOut, status_code=status.HTTP_201_CREATED)
def create_availability_slot(
    payload: AvailabilityCreateRequest,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    if payload.end_time <= payload.start_time:
        raise HTTPException(status_code=400, detail="Slot end_time must be after start_time")

    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
    else:
        if not payload.provider_id:
            raise HTTPException(status_code=400, detail="provider_id is required for Admin")
        provider = (
            db.query(SupportProvider)
            .filter(
                SupportProvider.id == payload.provider_id,
                SupportProvider.university_id == current_user.university_id,
            )
            .first()
        )
        if not provider:
            raise HTTPException(status_code=404, detail="Provider not found")

    overlap = (
        db.query(ProviderAvailability)
        .filter(
            ProviderAvailability.provider_id == provider.id,
            ProviderAvailability.is_active == True,
            ProviderAvailability.start_time < payload.end_time,
            ProviderAvailability.end_time > payload.start_time,
        )
        .first()
    )
    if overlap:
        raise HTTPException(
            status_code=409,
            detail="This availability slot overlaps with an existing slot",
        )

    try:
        mode_enum = AppointmentMode(payload.mode)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid slot mode")

    slot = ProviderAvailability(
        provider_id=provider.id,
        university_id=current_user.university_id,
        start_time=payload.start_time,
        end_time=payload.end_time,
        mode=mode_enum,
        location_or_link=payload.location_or_link,
        is_booked=False,
        is_active=True,
        is_demo=provider.is_demo,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.get("/availability", response_model=List[AvailabilitySlotOut])
def get_my_availability(
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    query = db.query(ProviderAvailability).filter(
        ProviderAvailability.university_id == current_user.university_id,
        ProviderAvailability.is_active == True,
    )
    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        query = query.filter(ProviderAvailability.provider_id == provider.id)
    return query.order_by(ProviderAvailability.start_time.asc()).all()


@router.delete("/availability/{slot_id}")
def delete_availability_slot(
    slot_id: int,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    slot = db.query(ProviderAvailability).filter(ProviderAvailability.id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    enforce_same_university(current_user, slot.university_id)

    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        if slot.provider_id != provider.id:
            raise HTTPException(status_code=403, detail="Not your availability slot")

    if slot.is_booked:
        raise HTTPException(status_code=400, detail="Cannot delete an already booked slot")

    slot.is_active = False
    db.commit()
    return {"message": "Availability slot removed"}


def _reserve_slot_atomically(db: Session, slot_id: int, provider_id: int, university_id: int) -> ProviderAvailability:
    slot = (
        db.query(ProviderAvailability)
        .filter(
            ProviderAvailability.id == slot_id,
            ProviderAvailability.provider_id == provider_id,
            ProviderAvailability.university_id == university_id,
            ProviderAvailability.is_active == True,
        )
        .first()
    )
    if not slot:
        raise HTTPException(status_code=404, detail="Available slot not found for this provider")

    # Atomic conditional update to prevent race-condition double booking
    updated_rows = (
        db.query(ProviderAvailability)
        .filter(
            ProviderAvailability.id == slot_id,
            ProviderAvailability.is_booked == False,
            ProviderAvailability.is_active == True,
        )
        .update({"is_booked": True}, synchronize_session=False)
    )
    if updated_rows == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This appointment slot has already been booked. Please choose another slot.",
        )

    # Secondary check against active appointments in overlapping time
    conflict = (
        db.query(Appointment)
        .filter(
            Appointment.provider_id == provider_id,
            Appointment.status.in_(
                [
                    AppointmentStatus.REQUESTED,
                    AppointmentStatus.PROVIDER_OFFERED,
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.RESCHEDULE_REQUESTED,
                ]
            ),
            Appointment.scheduled_start < slot.end_time,
            Appointment.scheduled_end > slot.start_time,
        )
        .first()
    )
    if conflict:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Provider already has an active appointment overlapping this time.",
        )

    db.refresh(slot)
    return slot


@router.post("/request", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def request_appointment(
    payload: AppointmentCreateRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == payload.referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)
    if referral.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized referral")
    if not referral.provider_id:
        raise HTTPException(status_code=400, detail="Referral must have an assigned provider first")
    if referral.status not in {
        ReferralStatus.PROVIDER_ASSIGNED,
        ReferralStatus.ACCEPTED,
        ReferralStatus.APPOINTMENT_PENDING,
        ReferralStatus.FOLLOW_UP_REQUIRED,
    }:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot request an appointment when referral is {referral.status.value}",
        )

    slot = _reserve_slot_atomically(
        db, payload.availability_slot_id, referral.provider_id, current_user.university_id
    )

    appt = Appointment(
        university_id=current_user.university_id,
        referral_id=referral.id,
        student_user_id=current_user.id,
        provider_id=referral.provider_id,
        availability_slot_id=slot.id,
        scheduled_start=slot.start_time,
        scheduled_end=slot.end_time,
        mode=payload.mode,
        location_or_link=slot.location_or_link,
        status=AppointmentStatus.REQUESTED,
        provider_accepted=False,
        student_confirmed=True,
        notes=payload.notes,
        is_demo=current_user.is_demo,
    )
    db.add(appt)
    db.flush()
    _link_open_followup(db, referral.id, appt.id)

    if referral.status != ReferralStatus.APPOINTMENT_PENDING:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.APPOINTMENT_PENDING,
            current_user,
            student_visible_update="Appointment slot requested. Waiting for provider confirmation.",
        )

    provider = db.query(SupportProvider).filter(SupportProvider.id == referral.provider_id).first()
    if provider and provider.staff_profile:
        create_notification(
            db,
            university_id=current_user.university_id,
            user_id=provider.staff_profile.user_id,
            title="New Appointment Request",
            message=f"{current_user.full_name} requested an appointment slot for Referral #{referral.id}.",
            notification_type="APPOINTMENT_REQUESTED",
            related_entity_type="Appointment",
            related_entity_id=appt.id,
        )

    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt)


@router.post("/offer", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def provider_offer_appointment(
    payload: AppointmentOfferRequest,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    provider = _get_staff_provider(db, current_user)
    referral = db.query(Referral).filter(Referral.id == payload.referral_id).first()
    if not referral or referral.provider_id != provider.id:
        raise HTTPException(status_code=404, detail="Assigned referral not found")
    enforce_same_university(current_user, referral.university_id)

    slot = _reserve_slot_atomically(
        db, payload.availability_slot_id, provider.id, current_user.university_id
    )

    appt = Appointment(
        university_id=current_user.university_id,
        referral_id=referral.id,
        student_user_id=referral.student_user_id,
        provider_id=provider.id,
        availability_slot_id=slot.id,
        scheduled_start=slot.start_time,
        scheduled_end=slot.end_time,
        mode=payload.mode,
        location_or_link=slot.location_or_link,
        status=AppointmentStatus.PROVIDER_OFFERED,
        provider_accepted=True,
        student_confirmed=False,
        notes=payload.notes,
        is_demo=referral.is_demo,
    )
    db.add(appt)
    db.flush()
    _link_open_followup(db, referral.id, appt.id)

    if referral.status == ReferralStatus.PROVIDER_ASSIGNED:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.ACCEPTED,
            current_user,
            student_visible_update=f"{current_user.full_name} accepted your referral.",
        )

    if referral.status in {ReferralStatus.ACCEPTED, ReferralStatus.FOLLOW_UP_REQUIRED}:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.APPOINTMENT_PENDING,
            current_user,
            student_visible_update="Your provider offered an appointment slot. Please confirm to schedule.",
        )

    create_notification(
        db,
        university_id=referral.university_id,
        user_id=referral.student_user_id,
        title="Appointment Slot Offered",
        message=f"{current_user.full_name} offered an appointment slot for Referral #{referral.id}. Please confirm.",
        notification_type="APPOINTMENT_OFFERED",
        related_entity_type="Appointment",
        related_entity_id=appt.id,
    )

    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt)


@router.post("/{appointment_id}/accept", response_model=AppointmentOut)
def provider_accept_appointment(
    appointment_id: int,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    provider = _get_staff_provider(db, current_user)
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt or appt.provider_id != provider.id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    enforce_same_university(current_user, appt.university_id)

    if appt.status not in {AppointmentStatus.REQUESTED, AppointmentStatus.RESCHEDULE_REQUESTED}:
        raise HTTPException(status_code=400, detail="Appointment is not awaiting provider acceptance")

    appt.provider_accepted = True
    appt.status = (
        AppointmentStatus.CONFIRMED if appt.student_confirmed else AppointmentStatus.PROVIDER_OFFERED
    )

    referral = appt.referral
    if referral.status == ReferralStatus.PROVIDER_ASSIGNED:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.ACCEPTED,
            current_user,
            student_visible_update=f"{current_user.full_name} accepted your referral.",
        )
    if appt.status == AppointmentStatus.CONFIRMED and referral.status != ReferralStatus.APPOINTMENT_SCHEDULED:
        next_ref_status = (
            ReferralStatus.FOLLOW_UP_SCHEDULED
            if referral.status == ReferralStatus.FOLLOW_UP_REQUIRED
            else ReferralStatus.APPOINTMENT_SCHEDULED
        )
        transition_referral_status(
            db,
            referral,
            next_ref_status,
            current_user,
            student_visible_update="Your appointment has been accepted and confirmed.",
        )

    create_notification(
        db,
        university_id=appt.university_id,
        user_id=appt.student_user_id,
        title="Appointment Confirmed",
        message=f"Your appointment with {current_user.full_name} is confirmed.",
        notification_type="APPOINTMENT_CONFIRMED",
        related_entity_type="Appointment",
        related_entity_id=appt.id,
    )
    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt)



@router.post("/{appointment_id}/confirm", response_model=AppointmentOut)
def student_confirm_appointment(
    appointment_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    # 1. Find appointment
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id)
        .first()
    )

    # 2. Verify appointment belongs to this student
    if not appt or appt.student_user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # 3. Verify university
    enforce_same_university(current_user, appt.university_id)

    # 4. Verify appointment status
    if appt.status not in {
        AppointmentStatus.PROVIDER_OFFERED,
        AppointmentStatus.RESCHEDULED,
    }:
        raise HTTPException(
            status_code=400,
            detail="Appointment does not require student confirmation"
        )

    # 5. Provider must accept before student confirms
    if not appt.provider_accepted:
        raise HTTPException(
            status_code=400,
            detail="Provider has not yet accepted this appointment"
        )

    # 6. Confirm appointment
    appt.student_confirmed = True
    appt.status = AppointmentStatus.CONFIRMED

    # 7. Update referral
    referral = appt.referral

    next_ref_status = (
        ReferralStatus.FOLLOW_UP_SCHEDULED
        if referral.status == ReferralStatus.FOLLOW_UP_REQUIRED
        else ReferralStatus.APPOINTMENT_SCHEDULED
    )

    transition_referral_status(
        db,
        referral,
        next_ref_status,
        current_user,
        student_visible_update=(
            "You confirmed the appointment. Session is scheduled."
        ),
    )

    # 8. Notify student
    create_notification(
        db,
        university_id=appt.university_id,
        user_id=current_user.id,
        title="Appointment Confirmed",
        message="Your follow-up appointment has been confirmed.",
        notification_type="APPOINTMENT_CONFIRMED",
        related_entity_type="Appointment",
        related_entity_id=appt.id,
    )

    # 9. Save changes
    db.commit()
    db.refresh(appt)

    return _serialize_appointment(appt)

    # return _serialize_appointment(appt)


@router.post("/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentRescheduleRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT, *DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    enforce_same_university(current_user, appt.university_id)

    if current_user.role == UserRole.STUDENT and appt.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        if appt.provider_id != provider.id:
            raise HTTPException(status_code=403, detail="Unauthorized")

    if appt.availability_slot_id:
        old_slot = db.query(ProviderAvailability).filter(ProviderAvailability.id == appt.availability_slot_id).first()
        if old_slot:
            old_slot.is_booked = False

    new_slot = _reserve_slot_atomically(
        db, payload.new_availability_slot_id, appt.provider_id, appt.university_id
    )
    appt.availability_slot_id = new_slot.id
    appt.scheduled_start = new_slot.start_time
    appt.scheduled_end = new_slot.end_time
    appt.location_or_link = new_slot.location_or_link
    appt.reschedule_reason = payload.reason

    if current_user.role == UserRole.STUDENT:
        appt.student_confirmed = True
        appt.provider_accepted = False
        appt.status = AppointmentStatus.RESCHEDULE_REQUESTED
    else:
        appt.provider_accepted = True
        appt.student_confirmed = False
        appt.status = AppointmentStatus.RESCHEDULED

    transition_referral_status(
        db,
        appt.referral,
        ReferralStatus.APPOINTMENT_PENDING,
        current_user,
        student_visible_update="Appointment reschedule requested; awaiting confirmation.",
        force=True,
    )
    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt)


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: int,
    payload: AppointmentActionRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT, *DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    enforce_same_university(current_user, appt.university_id)

    if current_user.role == UserRole.STUDENT and appt.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        if appt.provider_id != provider.id:
            raise HTTPException(status_code=403, detail="Unauthorized")

    appt.status = AppointmentStatus.CANCELLED
    appt.cancellation_reason = payload.reason or "Cancelled"
    if appt.availability_slot_id:
        slot = db.query(ProviderAvailability).filter(ProviderAvailability.id == appt.availability_slot_id).first()
        if slot:
            slot.is_booked = False

    if appt.referral.status in {ReferralStatus.APPOINTMENT_PENDING, ReferralStatus.APPOINTMENT_SCHEDULED}:
        transition_referral_status(
            db,
            appt.referral,
            ReferralStatus.ACCEPTED,
            current_user,
            student_visible_update="Appointment cancelled. You may request another available slot.",
            force=True,
        )

    db.commit()
    db.refresh(appt)
    return _serialize_appointment(appt)


@router.post("/{appointment_id}/session", response_model=SupportSessionOut, status_code=status.HTTP_201_CREATED)
def record_session_completion(
    appointment_id: int,
    payload: SessionCompleteRequest,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    provider = _get_staff_provider(db, current_user)
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt or appt.provider_id != provider.id:
        raise HTTPException(status_code=404, detail="Appointment not found")
    enforce_same_university(current_user, appt.university_id)

    perms = get_role_permissions(current_user.role)
    if payload.confidential_notes and payload.confidential_notes.strip() and not perms["can_record_confidential_notes"]:
        raise HTTPException(
            status_code=403,
            detail="Your role does not have permission to record confidential clinical notes",
        )
    if (
        payload.recommended_next_step == "CLOSED"
        and appt.referral
        and appt.referral.support_request
        and appt.referral.support_request.is_safety_escalated
        and not perms["can_handle_safety_escalation"]
    ):
        raise HTTPException(
            status_code=403,
            detail="Only safety-authorized staff or Welfare Officers can close urgent safety-escalated cases",
        )

    if appt.status not in {AppointmentStatus.CONFIRMED, AppointmentStatus.ATTENDED}:
        raise HTTPException(
            status_code=400,
            detail="Only confirmed appointments can be recorded as completed sessions",
        )

    existing_session = (
        db.query(SupportSession).filter(SupportSession.appointment_id == appt.id).first()
    )
    if existing_session:
        raise HTTPException(status_code=409, detail="Session already recorded for this appointment")

    now = utc_now()
    if payload.attendance_status == "NO_SHOW":
        appt.status = AppointmentStatus.NO_SHOW
    elif payload.support_delivered:
        appt.status = AppointmentStatus.COMPLETED
    else:
        appt.status = AppointmentStatus.ATTENDED

    session_row = SupportSession(
        university_id=appt.university_id,
        referral_id=appt.referral_id,
        appointment_id=appt.id,
        provider_id=provider.id,
        student_user_id=appt.student_user_id,
        attendance_status=payload.attendance_status,
        support_delivered=payload.support_delivered,
        session_summary_for_student=payload.session_summary_for_student,
        confidential_notes=payload.confidential_notes,
        recommended_next_step=payload.recommended_next_step,
        session_completed_at=now if payload.support_delivered else None,
    )
    db.add(session_row)
    db.flush()

    referral = appt.referral

    # Identify if this verified session fulfills an agreed follow-up before creating any new follow-up
    linked_followup = (
        db.query(FollowUp)
        .filter(
            FollowUp.referral_id == referral.id,
            FollowUp.status.in_([FollowUpStatus.REQUESTED, FollowUpStatus.SCHEDULED]),
            FollowUp.appointment_id == appt.id,
        )
        .first()
    )
    if not linked_followup and referral.status == ReferralStatus.FOLLOW_UP_SCHEDULED:
        linked_followup = (
            db.query(FollowUp)
            .filter(
                FollowUp.referral_id == referral.id,
                FollowUp.status.in_([FollowUpStatus.REQUESTED, FollowUpStatus.SCHEDULED]),
            )
            .order_by(FollowUp.created_at.asc())
            .first()
        )
    if not linked_followup:
        prior_completed = (
            db.query(SupportSession)
            .filter(
                SupportSession.referral_id == referral.id,
                SupportSession.id != session_row.id,
                SupportSession.support_delivered == True,
                SupportSession.attendance_status == "ATTENDED",
            )
            .count()
        )
        if prior_completed > 0:
            linked_followup = (
                db.query(FollowUp)
                .filter(
                    FollowUp.referral_id == referral.id,
                    FollowUp.status.in_([FollowUpStatus.REQUESTED, FollowUpStatus.SCHEDULED]),
                )
                .order_by(FollowUp.created_at.asc())
                .first()
            )

    if payload.support_delivered:
        if payload.attendance_status == "ATTENDED":
            if linked_followup:
                linked_followup.status = FollowUpStatus.COMPLETED
                linked_followup.appointment_id = appt.id
                award_points(
                    db,
                    university_id=appt.university_id,
                    student_user_id=appt.student_user_id,
                    activity_type="FOLLOW_UP_COMPLETED",
                    title="Completed agreed follow-up meeting",
                    description=f"Verified follow-up session for Support Request #{referral.id}",
                    reference_type="FollowUp",
                    reference_id=linked_followup.id,
                    unique_event_key=f"followup:{linked_followup.id}",
                )
            else:
                award_points(
                    db,
                    university_id=appt.university_id,
                    student_user_id=appt.student_user_id,
                    activity_type="SESSION_ATTENDED",
                    title="Attended completed support meeting",
                    description=f"Verified support session for Support Request #{referral.id}",
                    reference_type="SupportSession",
                    reference_id=session_row.id,
                    unique_event_key=f"session:{session_row.id}",
                )

        transition_referral_status(
            db,
            referral,
            ReferralStatus.SUPPORT_COMPLETED,
            current_user,
            student_visible_update=payload.session_summary_for_student
            or "Your support session has been completed and recorded.",
            force=True,
        )
        if payload.recommended_next_step == "FOLLOW_UP_REQUIRED":
            transition_referral_status(
                db,
                referral,
                ReferralStatus.FOLLOW_UP_REQUIRED,
                current_user,
                student_visible_update="A follow-up session has been recommended.",
            )
            fu = FollowUp(
                university_id=appt.university_id,
                referral_id=referral.id,
                student_user_id=appt.student_user_id,
                provider_id=provider.id,
                requested_by_user_id=current_user.id,
                reason="Provider-recommended follow-up session",
                status=FollowUpStatus.REQUESTED,
            )
            db.add(fu)
        elif payload.recommended_next_step == "CLOSED":
            transition_referral_status(
                db,
                referral,
                ReferralStatus.CLOSED,
                current_user,
                student_visible_update="Support referral marked closed following completion.",
            )
    elif payload.attendance_status == "NO_SHOW":
        transition_referral_status(
            db,
            referral,
            ReferralStatus.FOLLOW_UP_REQUIRED,
            current_user,
            student_visible_update="Appointment marked as missed. Please request a new slot if you still need support.",
            force=True,
        )

    create_notification(
        db,
        university_id=appt.university_id,
        user_id=appt.student_user_id,
        title="Session Record Updated",
        message=f"Your session record for Referral #{referral.id} has been updated.",
        notification_type="SESSION_UPDATED",
        related_entity_type="Referral",
        related_entity_id=referral.id,
    )

    record_audit_log(
        db,
        action="SUPPORT_SESSION_RECORDED",
        resource_type="SupportSession",
        resource_id=str(appt.id),
        university_id=appt.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"attendance": payload.attendance_status, "support_delivered": payload.support_delivered},
    )
    db.commit()
    db.refresh(session_row)
    return session_row


@router.get("", response_model=List[AppointmentOut])
def list_appointments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Appointment).filter(Appointment.university_id == current_user.university_id)
    if current_user.role == UserRole.STUDENT:
        query = query.filter(Appointment.student_user_id == current_user.id)
    elif is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        query = query.filter(Appointment.provider_id == provider.id)
    return [_serialize_appointment(a) for a in query.order_by(Appointment.scheduled_start.asc()).all()]


@router.post("/follow-ups", response_model=FollowUpOut, status_code=status.HTTP_201_CREATED)
def create_follow_up(
    payload: FollowUpCreateRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT, *DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == payload.referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)

    if current_user.role == UserRole.STUDENT and referral.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    if is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        if referral.provider_id != provider.id:
            raise HTTPException(status_code=403, detail="Unauthorized")

    fu = FollowUp(
        university_id=referral.university_id,
        referral_id=referral.id,
        student_user_id=referral.student_user_id,
        provider_id=referral.provider_id,
        requested_by_user_id=current_user.id,
        reason=payload.reason,
        target_date=payload.target_date,
        status=FollowUpStatus.REQUESTED,
    )
    db.add(fu)

    if referral.status in {ReferralStatus.SUPPORT_COMPLETED, ReferralStatus.CLOSED}:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.FOLLOW_UP_REQUIRED,
            current_user,
            student_visible_update="Follow-up support requested.",
        )

    if current_user.role == UserRole.STUDENT and referral.provider and referral.provider.staff_profile:
        create_notification(
            db,
            university_id=referral.university_id,
            user_id=referral.provider.staff_profile.user_id,
            title="Student Requested Follow-Up",
            message=f"{current_user.full_name} requested follow-up assistance for Referral #{referral.id}.",
            notification_type="FOLLOW_UP_REQUESTED",
            related_entity_type="Referral",
            related_entity_id=referral.id,
        )

    db.commit()
    db.refresh(fu)
    return fu


@router.get("/follow-ups", response_model=List[FollowUpOut])
def list_follow_ups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FollowUp).filter(FollowUp.university_id == current_user.university_id)
    if current_user.role == UserRole.STUDENT:
        query = query.filter(FollowUp.student_user_id == current_user.id)
    elif is_department_staff(current_user):
        provider = _get_staff_provider(db, current_user)
        query = query.filter(FollowUp.provider_id == provider.id)
    return query.order_by(FollowUp.created_at.desc()).all()


@router.post("/follow-ups/{follow_up_id}/complete", response_model=FollowUpOut)
def complete_follow_up(
    follow_up_id: int,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    provider = _get_staff_provider(db, current_user)
    fu = db.query(FollowUp).filter(FollowUp.id == follow_up_id).first()
    if not fu or fu.provider_id != provider.id:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    enforce_same_university(current_user, fu.university_id)

    if fu.status == FollowUpStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="Cancelled follow-up cannot be completed")

    fu.status = FollowUpStatus.COMPLETED
    award_points(
        db,
        university_id=fu.university_id,
        student_user_id=fu.student_user_id,
        activity_type="FOLLOW_UP_COMPLETED",
        title="Completed agreed follow-up meeting",
        description=f"Verified follow-up for Support Request #{fu.referral_id}",
        reference_type="FollowUp",
        reference_id=fu.id,
        unique_event_key=f"followup:{fu.id}",
    )
    if fu.referral and fu.referral.status in {
        ReferralStatus.FOLLOW_UP_REQUIRED,
        ReferralStatus.FOLLOW_UP_SCHEDULED,
    }:
        transition_referral_status(
            db,
            fu.referral,
            ReferralStatus.SUPPORT_COMPLETED,
            current_user,
            student_visible_update="Follow-up support meeting completed.",
            force=True,
        )

    db.commit()
    db.refresh(fu)
    return fu
