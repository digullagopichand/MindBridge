from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.middleware.auth import enforce_same_university, get_current_user, require_roles
from app.models import (
    Appointment,
    AppointmentStatus,
    ConsentRecord,
    DEPARTMENT_STAFF_ROLES,
    Referral,
    ReferralStatus,
    StaffProfile,
    SupportCategory,
    SupportProvider,
    SupportRequest,
    SupportService,
    UrgencyLevel,
    User,
    UserRole,
    VerificationStatus,
)
from app.schemas.referral import (
    ReferralAssignRequest,
    ReferralCreateRequest,
    ReferralOut,
    ReferralProviderRespondRequest,
    ReferralStatusUpdateRequest,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification
from app.services.rbac_service import (
    STRICT_CONFIDENTIAL_SLUGS,
    apply_referral_visibility_filter,
    can_user_access_referral,
    ensure_staff_can_act_on_referral,
    get_role_permissions,
)
from app.services.referral_service import serialize_referral, transition_referral_status
from app.services.routing_service import resolve_routing_targets
from app.utils.security import utc_now

router = APIRouter(prefix="/api/referrals", tags=["Referrals"])


def _get_provider_for_user(db: Session, user: User) -> Optional[SupportProvider]:
    staff = db.query(StaffProfile).filter(StaffProfile.user_id == user.id).first()
    if not staff:
        return None
    return db.query(SupportProvider).filter(SupportProvider.staff_profile_id == staff.id).first()


def _notify_welfare_officers(
    db: Session, university_id: int, title: str, message: str, referral_id: int
):
    officers = (
        db.query(User)
        .filter(
            User.university_id == university_id,
            User.is_active == True,
            User.role == UserRole.WELFARE_OFFICER,
        )
        .all()
    )
    for officer in officers:
        create_notification(
            db,
            university_id=university_id,
            user_id=officer.id,
            title=title,
            message=message,
            notification_type="REFERRAL_COORDINATION",
            related_entity_type="Referral",
            related_entity_id=referral_id,
        )


@router.post("", response_model=ReferralOut, status_code=status.HTTP_201_CREATED)
def create_referral(
    payload: ReferralCreateRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    req = (
        db.query(SupportRequest)
        .filter(
            SupportRequest.id == payload.support_request_id,
            SupportRequest.student_user_id == current_user.id,
            SupportRequest.university_id == current_user.university_id,
        )
        .first()
    )
    if not req:
        raise HTTPException(status_code=404, detail="Support request not found")

    if not payload.consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit student consent is required before sharing referral details with university support staff.",
        )

    category, service, provider = resolve_routing_targets(
        db=db,
        university_id=current_user.university_id,
        support_request=req,
        requested_category_id=payload.category_id,
        requested_service_id=payload.service_id,
        requested_provider_id=payload.provider_id,
        request_human_coordination=payload.request_human_coordination,
    )

    consent_rec = ConsentRecord(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        support_request_id=req.id,
        consent_type="REFERRAL_SHARING",
        consented=True,
        scope_description="Student consented to share concern summary and preferences with authorized support staff",
    )
    db.add(consent_rec)

    priority = "URGENT" if req.is_safety_escalated or req.urgency_level == UrgencyLevel.URGENT_SAFETY else (
        "HIGH" if req.urgency_level == UrgencyLevel.HIGH else "NORMAL"
    )

    referral = Referral(
        university_id=current_user.university_id,
        support_request_id=req.id,
        student_user_id=current_user.id,
        category_id=category.id if category else None,
        service_id=service.id if service else None,
        provider_id=provider.id if provider else None,
        status=ReferralStatus.SUBMITTED,
        priority=priority,
        student_consent_granted=True,
        needs_human_coordination=(
            payload.request_human_coordination or provider is None or req.is_safety_escalated
        ),
        is_demo=current_user.is_demo,
    )
    db.add(referral)
    db.flush()

    transition_referral_status(
        db,
        referral,
        ReferralStatus.SUBMITTED,
        current_user,
        student_visible_update="Your support request has been submitted securely.",
        force=True,
    )
    transition_referral_status(
        db,
        referral,
        ReferralStatus.TRIAGE_COMPLETED,
        current_user,
        student_visible_update="Triage navigation completed.",
    )

    if provider:
        dept_label = category.name if category else "university support"
        route_note = (
            "Student selected verified staff directly with consent."
            if payload.provider_id
            else f"Automatically routed via service/triage key to {dept_label}."
        )
        transition_referral_status(
            db,
            referral,
            ReferralStatus.PROVIDER_ASSIGNED,
            current_user,
            student_visible_update=(
                f"Referral routed to {provider.staff_profile.user.full_name} ({dept_label}) for review."
            ),
            internal_note=route_note,
        )
        create_notification(
            db,
            university_id=current_user.university_id,
            user_id=provider.staff_profile.user_id,
            title="New Support Referral Assigned",
            message=(
                f"A new support referral (#{referral.id}) from {current_user.full_name} "
                f"in {dept_label} awaits your review and acceptance."
            ),
            notification_type="NEW_REFERRAL",
            related_entity_type="Referral",
            related_entity_id=referral.id,
        )
    else:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.AWAITING_PROVIDER,
            current_user,
            student_visible_update="Awaiting assignment by a Student Welfare Coordinator.",
            internal_note="No eligible department staff available or coordination requested; queued for welfare routing.",
        )
        is_restricted = bool(category and category.slug in STRICT_CONFIDENTIAL_SLUGS)
        _notify_welfare_officers(
            db,
            current_user.university_id,
            title="Referral Awaiting Provider Coordination",
            message=(
                f"Confidential referral #{referral.id} ({priority}) requires department coordinator assignment."
                if is_restricted
                else f"Referral #{referral.id} ({priority}) from {current_user.full_name} needs provider routing."
            ),
            referral_id=referral.id,
        )

    record_audit_log(
        db,
        action="REFERRAL_CREATED",
        resource_type="Referral",
        resource_id=str(referral.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"provider_id": provider.id if provider else None, "priority": priority},
    )
    db.commit()
    db.refresh(referral)
    return serialize_referral(db, referral, current_user)


@router.get("", response_model=List[ReferralOut])
def list_referrals(
    status_filter: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Referral)
        .options(
            joinedload(Referral.history),
            joinedload(Referral.appointments),
            joinedload(Referral.sessions),
            joinedload(Referral.follow_ups),
            joinedload(Referral.support_request),
        )
        .filter(Referral.university_id == current_user.university_id)
    )

    query = apply_referral_visibility_filter(db, query, current_user)

    if status_filter:
        query = query.filter(Referral.status == status_filter)

    referrals = query.order_by(Referral.updated_at.desc()).all()
    return [serialize_referral(db, r, current_user) for r in referrals]


@router.get("/{referral_id}", response_model=ReferralOut)
def get_referral_detail(
    referral_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)

    if not can_user_access_referral(db, current_user, referral):
        raise HTTPException(status_code=403, detail="You are not authorized to access this referral")

    return serialize_referral(db, referral, current_user)


@router.post("/{referral_id}/assign", response_model=ReferralOut)
def assign_referral_to_provider(
    referral_id: int,
    payload: ReferralAssignRequest,
    current_user: User = Depends(require_roles(UserRole.WELFARE_OFFICER, UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)

    provider = (
        db.query(SupportProvider)
        .join(StaffProfile, SupportProvider.staff_profile_id == StaffProfile.id)
        .join(User, StaffProfile.user_id == User.id)
        .filter(
            SupportProvider.id == payload.provider_id,
            SupportProvider.university_id == current_user.university_id,
        )
        .first()
    )
    if (
        not provider
        or not provider.is_verified
        or not provider.is_active
        or provider.staff_profile.verification_status != VerificationStatus.VERIFIED
        or not provider.staff_profile.user.is_active
    ):
        raise HTTPException(status_code=400, detail="Target provider must be verified and active")

    if (
        referral.category
        and referral.category.slug in STRICT_CONFIDENTIAL_SLUGS
        and not payload.category_id
    ):
        prov_dept = provider.staff_profile.department_id or provider.primary_category_id
        if prov_dept != referral.category_id:
            raise HTTPException(
                status_code=400,
                detail="Confidential Anti-Ragging / ICC referrals can only be routed to staff in the same cell",
            )

    referral.provider_id = provider.id
    referral.assigned_by_user_id = current_user.id
    if payload.category_id:
        referral.category_id = payload.category_id
    if payload.service_id:
        referral.service_id = payload.service_id
    referral.needs_human_coordination = False

    provider_name = provider.staff_profile.user.full_name
    transition_referral_status(
        db,
        referral,
        ReferralStatus.PROVIDER_ASSIGNED,
        current_user,
        student_visible_update=payload.student_visible_update
        or f"Your referral has been routed to {provider_name}.",
        internal_note=payload.internal_note or "Routed by Welfare/Admin coordinator.",
    )

    create_notification(
        db,
        university_id=referral.university_id,
        user_id=provider.staff_profile.user_id,
        title="Referral Assigned to You",
        message=f"Referral #{referral.id} has been assigned to you for review.",
        notification_type="NEW_REFERRAL",
        related_entity_type="Referral",
        related_entity_id=referral.id,
    )
    create_notification(
        db,
        university_id=referral.university_id,
        user_id=referral.student_user_id,
        title="Support Provider Assigned",
        message=f"Your referral #{referral.id} has been assigned to {provider_name}.",
        notification_type="REFERRAL_UPDATE",
        related_entity_type="Referral",
        related_entity_id=referral.id,
    )

    record_audit_log(
        db,
        action="REFERRAL_ASSIGNED",
        resource_type="Referral",
        resource_id=str(referral.id),
        university_id=referral.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"provider_id": provider.id},
    )
    db.commit()
    db.refresh(referral)
    return serialize_referral(db, referral, current_user)


@router.post("/{referral_id}/respond", response_model=ReferralOut)
def provider_respond_to_referral(
    referral_id: int,
    payload: ReferralProviderRespondRequest,
    current_user: User = Depends(require_roles(*DEPARTMENT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)

    provider = ensure_staff_can_act_on_referral(
        db, current_user, referral, allow_unassigned_in_dept=True
    )
    if payload.accept and referral.provider_id is None:
        referral.provider_id = provider.id

    referral.provider_responded_at = utc_now()

    if payload.accept:
        transition_referral_status(
            db,
            referral,
            ReferralStatus.ACCEPTED,
            current_user,
            student_visible_update=payload.student_visible_update
            or f"{current_user.full_name} accepted your referral. You may now request an appointment slot.",
            internal_note="Staff member accepted referral.",
        )
        create_notification(
            db,
            university_id=referral.university_id,
            user_id=referral.student_user_id,
            title="Referral Accepted",
            message=f"{current_user.full_name} has accepted your referral (#{referral.id}). Please select an appointment slot.",
            notification_type="REFERRAL_ACCEPTED",
            related_entity_type="Referral",
            related_entity_id=referral.id,
        )
    else:
        referral.decline_reason = payload.reason or "Staff unavailable"
        referral.needs_human_coordination = True
        transition_referral_status(
            db,
            referral,
            ReferralStatus.DECLINED,
            current_user,
            student_visible_update="The assigned staff member is currently unable to take this referral; a coordinator is reassigning you promptly.",
            internal_note=f"Declined: {referral.decline_reason}",
        )
        transition_referral_status(
            db,
            referral,
            ReferralStatus.REASSIGNMENT_REQUIRED,
            current_user,
            student_visible_update="Awaiting prompt reassignment to another verified staff member.",
            internal_note="Moved to reassignment queue after staff decline.",
        )
        is_restricted = bool(referral.category and referral.category.slug in STRICT_CONFIDENTIAL_SLUGS)
        _notify_welfare_officers(
            db,
            referral.university_id,
            title="Referral Needs Reassignment",
            message=(
                f"Confidential referral #{referral.id} requires reassignment."
                if is_restricted
                else f"Referral #{referral.id} was declined by {current_user.full_name} ({referral.decline_reason})."
            ),
            referral_id=referral.id,
        )

    db.commit()
    db.refresh(referral)
    return serialize_referral(db, referral, current_user)


@router.post("/{referral_id}/status", response_model=ReferralOut)
def update_referral_status(
    referral_id: int,
    payload: ReferralStatusUpdateRequest,
    current_user: User = Depends(
        require_roles(*DEPARTMENT_STAFF_ROLES, UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)

    if current_user.role == UserRole.WELFARE_OFFICER:
        if not can_user_access_referral(db, current_user, referral):
            raise HTTPException(status_code=403, detail="Unauthorized referral update")
    elif current_user.role != UserRole.ADMIN:
        ensure_staff_can_act_on_referral(
            db, current_user, referral, allow_unassigned_in_dept=False
        )

    try:
        target_status = ReferralStatus(payload.new_status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown referral status: {payload.new_status}")

    if (
        referral.support_request
        and referral.support_request.is_safety_escalated
        and target_status == ReferralStatus.CLOSED
        and not get_role_permissions(current_user.role)["can_handle_safety_escalation"]
    ):
        raise HTTPException(
            status_code=403,
            detail="Only safety-authorized staff, Welfare Officers, or Admins can close urgent safety-escalated referrals",
        )

    if current_user.role == UserRole.WELFARE_OFFICER and payload.internal_note:
        referral.welfare_coordination_notes = payload.internal_note

    transition_referral_status(
        db,
        referral,
        target_status,
        current_user,
        student_visible_update=payload.student_visible_update,
        internal_note=payload.internal_note,
    )

    if payload.student_visible_update:
        create_notification(
            db,
            university_id=referral.university_id,
            user_id=referral.student_user_id,
            title=f"Referral Update ({target_status.value.replace('_', ' ').title()})",
            message=payload.student_visible_update,
            notification_type="REFERRAL_UPDATE",
            related_entity_type="Referral",
            related_entity_id=referral.id,
        )

    db.commit()
    db.refresh(referral)
    return serialize_referral(db, referral, current_user)


@router.post("/{referral_id}/cancel", response_model=ReferralOut)
def cancel_referral(
    referral_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    referral = db.query(Referral).filter(Referral.id == referral_id).first()
    if not referral:
        raise HTTPException(status_code=404, detail="Referral not found")
    enforce_same_university(current_user, referral.university_id)
    if referral.student_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot cancel another student's referral")

    # Free any pending/confirmed future slots linked to this referral
    active_appts = (
        db.query(Appointment)
        .filter(
            Appointment.referral_id == referral.id,
            Appointment.status.in_(
                [
                    AppointmentStatus.REQUESTED,
                    AppointmentStatus.PROVIDER_OFFERED,
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.RESCHEDULE_REQUESTED,
                ]
            ),
        )
        .all()
    )
    for appt in active_appts:
        appt.status = AppointmentStatus.CANCELLED
        appt.cancellation_reason = "Referral cancelled by student"
        if appt.availability_slot:
            appt.availability_slot.is_booked = False

    transition_referral_status(
        db,
        referral,
        ReferralStatus.CANCELLED,
        current_user,
        student_visible_update="You cancelled this support referral.",
    )
    db.commit()
    db.refresh(referral)
    return serialize_referral(db, referral, current_user)
