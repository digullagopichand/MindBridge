from datetime import timedelta
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.middleware.auth import enforce_same_university, require_roles
from app.models import (
    Appointment,
    AppointmentStatus,
    AuditLog,
    DEPARTMENT_STAFF_ROLES,
    FollowUp,
    FollowUpStatus,
    ProviderSpecialization,
    Referral,
    ReferralStatus,
    StaffProfile,
    StaffVerification,
    SupportCategory,
    SupportProvider,
    SupportRequest,
    SupportService,
    SupportSession,
    University,
    User,
    UserRole,
    VerificationStatus,
)
from app.routers.directory import serialize_provider
from app.schemas.admin import (
    AuditLogOut,
    CreateStaffProviderRequest,
    ProviderUpdateRequest,
    ResetStaffPasswordRequest,
    StaffStatusUpdateRequest,
    StaffUpdateRequest,
    StaffVerificationActionRequest,
    UniversityConfigUpdateRequest,
    UserRoleUpdateRequest,
)
from app.schemas.directory import (
    CategoryCreateRequest,
    ServiceCreateRequest,
    SupportCategoryOut,
    SupportProviderOut,
    SupportServiceOut,
)
from app.services.audit_service import record_audit_log
from app.services.rbac_service import DEPARTMENT_ROLE_CATALOG, ROLE_TO_DEPARTMENT_SLUG
from app.utils.security import generate_temporary_password, hash_password, utc_now

router = APIRouter(prefix="/api/admin", tags=["Admin & Analytics"])


@router.get("/analytics")
def get_university_analytics(
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.WELFARE_OFFICER)),
    db: Session = Depends(get_db),
):
    uni_id = current_user.university_id
    total_submitted_requests = (
        db.query(SupportRequest).filter(SupportRequest.university_id == uni_id).count()
    )
    all_referrals = db.query(Referral).filter(Referral.university_id == uni_id).all()

    awaiting_assignment = sum(
        1
        for r in all_referrals
        if r.status in {
            ReferralStatus.SUBMITTED,
            ReferralStatus.TRIAGE_COMPLETED,
            ReferralStatus.AWAITING_PROVIDER,
            ReferralStatus.REASSIGNMENT_REQUIRED,
        }
    )
    accepted_referrals = sum(
        1
        for r in all_referrals
        if r.status in {
            ReferralStatus.ACCEPTED,
            ReferralStatus.APPOINTMENT_PENDING,
            ReferralStatus.APPOINTMENT_SCHEDULED,
            ReferralStatus.SUPPORT_IN_PROGRESS,
            ReferralStatus.SUPPORT_COMPLETED,
            ReferralStatus.FOLLOW_UP_REQUIRED,
            ReferralStatus.FOLLOW_UP_SCHEDULED,
            ReferralStatus.CLOSED,
        }
    )
    unresolved_referrals = sum(
        1
        for r in all_referrals
        if r.status not in {
            ReferralStatus.SUPPORT_COMPLETED,
            ReferralStatus.CLOSED,
            ReferralStatus.CANCELLED,
        }
    )

    confirmed_appointments = (
        db.query(Appointment)
        .filter(
            Appointment.university_id == uni_id,
            Appointment.status.in_([AppointmentStatus.CONFIRMED, AppointmentStatus.COMPLETED]),
        )
        .count()
    )
    completed_support_connections = (
        db.query(SupportSession)
        .filter(
            SupportSession.university_id == uni_id,
            SupportSession.support_delivered == True,
        )
        .count()
    )
    pending_follow_ups = (
        db.query(FollowUp)
        .filter(
            FollowUp.university_id == uni_id,
            FollowUp.status.in_([FollowUpStatus.REQUESTED, FollowUpStatus.SCHEDULED]),
        )
        .count()
    )

    response_hours: List[float] = []
    for r in all_referrals:
        if r.provider_responded_at and r.created_at:
            delta = (r.provider_responded_at - r.created_at).total_seconds() / 3600.0
            if delta >= 0:
                response_hours.append(delta)
    avg_response_hours = (
        round(sum(response_hours) / len(response_hours), 2) if response_hours else None
    )

    status_distribution: Dict[str, int] = {}
    for r in all_referrals:
        key = r.status.value
        status_distribution[key] = status_distribution.get(key, 0) + 1

    urgent_safety_cases = (
        db.query(SupportRequest)
        .filter(
            SupportRequest.university_id == uni_id,
            SupportRequest.is_safety_escalated == True,
        )
        .count()
    )

    return {
        "total_submitted_requests": total_submitted_requests,
        "total_referrals": len(all_referrals),
        "requests_awaiting_assignment": awaiting_assignment,
        "accepted_referrals": accepted_referrals,
        "confirmed_appointments": confirmed_appointments,
        "completed_support_connections": completed_support_connections,
        "pending_follow_ups": pending_follow_ups,
        "unresolved_referrals": unresolved_referrals,
        "urgent_safety_cases": urgent_safety_cases,
        "average_provider_response_hours": avg_response_hours,
        "referral_status_distribution": status_distribution,
    }


@router.get("/university")
def get_university_config(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    return uni


@router.patch("/university")
def update_university_config(
    payload: UniversityConfigUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    for field in ["name", "timezone", "emergency_contact_info", "data_retention_days", "privacy_policy_text"]:
        val = getattr(payload, field)
        if val is not None:
            setattr(uni, field, val)
    record_audit_log(
        db,
        action="UNIVERSITY_CONFIG_UPDATED",
        resource_type="University",
        resource_id=str(uni.id),
        university_id=uni.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
    )
    db.commit()
    db.refresh(uni)
    return uni


@router.post("/categories", response_model=SupportCategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(SupportCategory)
        .filter(
            SupportCategory.university_id == current_user.university_id,
            SupportCategory.slug == payload.slug,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Category slug already exists in this university")

    cat = SupportCategory(
        university_id=current_user.university_id,
        name=payload.name,
        slug=payload.slug,
        triage_key=payload.triage_key,
        description=payload.description,
        contact_email=payload.contact_email,
        contact_location=payload.contact_location,
        is_emergency_capable=payload.is_emergency_capable,
        display_order=payload.display_order,
        is_active=True,
        is_demo=False,
    )
    db.add(cat)
    record_audit_log(
        db,
        action="CATEGORY_CREATED",
        resource_type="SupportCategory",
        resource_id=payload.slug,
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
    )
    db.commit()
    db.refresh(cat)
    return cat


@router.post("/services", response_model=SupportServiceOut, status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    cat = (
        db.query(SupportCategory)
        .filter(
            SupportCategory.id == payload.category_id,
            SupportCategory.university_id == current_user.university_id,
        )
        .first()
    )
    if not cat:
        raise HTTPException(status_code=404, detail="Support category not found")

    svc = SupportService(
        university_id=current_user.university_id,
        category_id=cat.id,
        name=payload.name,
        description=payload.description,
        eligibility=payload.eligibility,
        delivery_modes=payload.delivery_modes,
        typical_response_hours=payload.typical_response_hours,
        fallback_contact=payload.fallback_contact,
        is_active=True,
        is_demo=False,
    )
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return svc


@router.get("/roles")
def list_staff_roles(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    categories = (
        db.query(SupportCategory)
        .filter(SupportCategory.university_id == current_user.university_id, SupportCategory.is_active == True)
        .order_by(SupportCategory.display_order.asc(), SupportCategory.id.asc())
        .all()
    )
    by_slug = {c.slug: c for c in categories}
    roles_out = []
    for slug, meta in DEPARTMENT_ROLE_CATALOG.items():
        cat = by_slug.get(slug)
        roles_out.append(
            {
                "role": meta["role"],
                "default_designation": meta["default_designation"],
                "department_slug": slug,
                "department_id": cat.id if cat else None,
                "department_name": cat.name if cat else meta["department_name"],
                "triage_key": cat.triage_key if cat else meta["triage_key"],
            }
        )
    return roles_out


@router.get("/staff")
def list_all_staff(
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.WELFARE_OFFICER)),
    db: Session = Depends(get_db),
):
    staff_rows = (
        db.query(StaffProfile)
        .filter(StaffProfile.university_id == current_user.university_id)
        .order_by(StaffProfile.id.asc())
        .all()
    )
    out = []
    for sp in staff_rows:
        prov = sp.support_provider
        dept_id = sp.department_id or (prov.primary_category_id if prov else None)
        dept_name = sp.department.name if sp.department else sp.department_name
        out.append(
            {
                "staff_profile_id": sp.id,
                "user_id": sp.user_id,
                "staff_identifier": sp.staff_identifier,
                "full_name": sp.user.full_name,
                "email": sp.user.email,
                "role": sp.user.role.value,
                "is_user_active": sp.user.is_active,
                "must_change_password": sp.user.must_change_password,
                "last_login_at": sp.user.last_login_at,
                "designation": sp.designation,
                "department_id": dept_id,
                "department_name": dept_name,
                "qualification": sp.qualification,
                "office_location": sp.office_location,
                "verification_status": sp.verification_status.value,
                "is_demo": sp.is_demo,
                "provider": serialize_provider(db, prov) if prov else None,
            }
        )
    return out


def _resolve_department_and_service(
    db: Session,
    university_id: int,
    role_enum: UserRole,
    department_id: Optional[int],
    primary_category_id: Optional[int],
    primary_service_id: Optional[int],
):
    target_cat_id = department_id or primary_category_id
    dept: Optional[SupportCategory] = None
    if target_cat_id:
        dept = (
            db.query(SupportCategory)
            .filter(
                SupportCategory.id == target_cat_id,
                SupportCategory.university_id == university_id,
            )
            .first()
        )
        if not dept:
            raise HTTPException(status_code=404, detail="Selected department not found")
    elif role_enum in DEPARTMENT_STAFF_ROLES:
        slug = ROLE_TO_DEPARTMENT_SLUG.get(role_enum.value)
        if slug:
            dept = (
                db.query(SupportCategory)
                .filter(
                    SupportCategory.university_id == university_id,
                    SupportCategory.slug == slug,
                )
                .first()
            )
    if role_enum in DEPARTMENT_STAFF_ROLES and not dept:
        raise HTTPException(
            status_code=400,
            detail="Department staff accounts must be assigned to a valid university department",
        )

    service: Optional[SupportService] = None
    if primary_service_id:
        service = (
            db.query(SupportService)
            .filter(
                SupportService.id == primary_service_id,
                SupportService.university_id == university_id,
            )
            .first()
        )
        if not service:
            raise HTTPException(status_code=404, detail="Selected support service not found")
        if dept and service.category_id != dept.id:
            raise HTTPException(
                status_code=400,
                detail="Selected support service does not belong to the assigned department",
            )
    elif dept:
        service = (
            db.query(SupportService)
            .filter(
                SupportService.university_id == university_id,
                SupportService.category_id == dept.id,
                SupportService.is_active == True,
            )
            .order_by(SupportService.id.asc())
            .first()
        )
    return dept, service


@router.post("/staff", status_code=status.HTTP_201_CREATED)
def create_staff_and_provider(
    payload: CreateStaffProviderRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    email_norm = payload.email.strip().lower()
    existing = (
        db.query(User)
        .filter(User.university_id == current_user.university_id, User.email == email_norm)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered in this university")

    try:
        role_enum = UserRole(payload.role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role")
    if role_enum == UserRole.STUDENT:
        raise HTTPException(status_code=400, detail="Use student registration for student accounts")

    dept, service = _resolve_department_and_service(
        db,
        current_user.university_id,
        role_enum,
        payload.department_id,
        payload.primary_category_id,
        payload.primary_service_id,
    )

    temp_password = payload.password or generate_temporary_password()
    user = User(
        university_id=current_user.university_id,
        email=email_norm,
        password_hash=hash_password(temp_password),
        full_name=payload.full_name.strip(),
        role=role_enum,
        is_active=True,
        is_demo=False,
        must_change_password=payload.require_password_change,
    )
    db.add(user)
    db.flush()

    ver_status = (
        VerificationStatus.VERIFIED if payload.auto_verify else VerificationStatus.PENDING
    )
    staff = StaffProfile(
        user_id=user.id,
        university_id=current_user.university_id,
        designation=payload.designation.strip(),
        department_id=dept.id if dept else None,
        department_name=dept.name if dept else payload.department_name,
        qualification=payload.qualification,
        office_location=payload.office_location or (dept.contact_location if dept else None),
        verification_status=ver_status,
        is_demo=False,
    )
    db.add(staff)
    db.flush()

    ver = StaffVerification(
        staff_profile_id=staff.id,
        university_id=current_user.university_id,
        verified_by_user_id=current_user.id if payload.auto_verify else None,
        status=ver_status,
        notes="Created by university administrator",
        reviewed_at=utc_now() if payload.auto_verify else None,
    )
    db.add(ver)

    provider_out = None
    if role_enum in DEPARTMENT_STAFF_ROLES:
        provider = SupportProvider(
            university_id=current_user.university_id,
            staff_profile_id=staff.id,
            primary_category_id=dept.id if dept else None,
            primary_service_id=service.id if service else None,
            display_title=payload.display_title or payload.designation.strip(),
            languages=payload.languages,
            supported_modes=payload.supported_modes,
            is_verified=payload.auto_verify,
            is_active=True,
            accepting_referrals=payload.auto_verify,
            is_demo=False,
        )
        db.add(provider)
        db.flush()

        specs = list(payload.specializations or [])
        if not specs and dept:
            specs = [
                {
                    "category_id": dept.id,
                    "triage_key": dept.triage_key,
                    "specialization_label": dept.name,
                }
            ]
        for spec in specs:
            db.add(
                ProviderSpecialization(
                    provider_id=provider.id,
                    university_id=current_user.university_id,
                    category_id=spec.get("category_id") or (dept.id if dept else None),
                    triage_key=spec["triage_key"],
                    specialization_label=spec["specialization_label"],
                )
            )
        db.flush()
        provider_out = serialize_provider(db, provider)

    record_audit_log(
        db,
        action="STAFF_ACCOUNT_CREATED",
        resource_type="StaffProfile",
        resource_id=str(staff.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={
            "role": role_enum.value,
            "department_id": dept.id if dept else None,
            "auto_verify": payload.auto_verify,
            "must_change_password": user.must_change_password,
        },
    )
    db.commit()
    return {
        "staff_profile_id": staff.id,
        "user_id": user.id,
        "email": user.email,
        "role": role_enum.value,
        "department_id": dept.id if dept else None,
        "department_name": staff.department_name,
        "verification_status": ver_status.value,
        "must_change_password": user.must_change_password,
        "temporary_password": temp_password,
        "provider": provider_out,
    }


@router.patch("/staff/{staff_profile_id}")
def update_staff_member(
    staff_profile_id: int,
    payload: StaffUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    staff = db.query(StaffProfile).filter(StaffProfile.id == staff_profile_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    enforce_same_university(current_user, staff.university_id)

    user = staff.user
    if payload.email is not None:
        email_norm = payload.email.strip().lower()
        if email_norm != user.email:
            dup = (
                db.query(User)
                .filter(
                    User.university_id == current_user.university_id,
                    User.email == email_norm,
                    User.id != user.id,
                )
                .first()
            )
            if dup:
                raise HTTPException(status_code=409, detail="Email already registered in this university")
            user.email = email_norm

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    if payload.role is not None:
        try:
            new_role = UserRole(payload.role)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid role")
        if new_role == UserRole.STUDENT:
            raise HTTPException(status_code=400, detail="Cannot assign STUDENT role to staff account")
        if user.id == current_user.id and new_role != UserRole.ADMIN:
            raise HTTPException(status_code=400, detail="Administrator cannot remove own ADMIN role")
        user.role = new_role

    if payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(status_code=400, detail="Administrator cannot deactivate own account")
        user.is_active = payload.is_active

    if payload.designation is not None:
        staff.designation = payload.designation.strip()
    if payload.qualification is not None:
        staff.qualification = payload.qualification
    if payload.office_location is not None:
        staff.office_location = payload.office_location

    if payload.verification_status is not None:
        try:
            staff.verification_status = VerificationStatus(payload.verification_status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid verification status")

    dept = None
    service = None
    if payload.department_id is not None or user.role in DEPARTMENT_STAFF_ROLES:
        dept, service = _resolve_department_and_service(
            db,
            current_user.university_id,
            user.role,
            payload.department_id if payload.department_id is not None else staff.department_id,
            None,
            None,
        )
        if dept:
            staff.department_id = dept.id
            staff.department_name = dept.name

    prov = staff.support_provider
    if user.role in DEPARTMENT_STAFF_ROLES:
        if not prov:
            prov = SupportProvider(
                university_id=current_user.university_id,
                staff_profile_id=staff.id,
                primary_category_id=dept.id if dept else staff.department_id,
                primary_service_id=service.id if service else None,
                display_title=staff.designation,
                is_verified=staff.verification_status == VerificationStatus.VERIFIED,
                is_active=user.is_active,
                accepting_referrals=user.is_active and staff.verification_status == VerificationStatus.VERIFIED,
                is_demo=staff.is_demo,
            )
            db.add(prov)
            db.flush()
            if dept:
                db.add(
                    ProviderSpecialization(
                        provider_id=prov.id,
                        university_id=current_user.university_id,
                        category_id=dept.id,
                        triage_key=dept.triage_key,
                        specialization_label=dept.name,
                    )
                )
        else:
            if dept:
                prov.primary_category_id = dept.id
                if service:
                    prov.primary_service_id = service.id
            if payload.designation is not None:
                prov.display_title = staff.designation
            if payload.verification_status is not None:
                prov.is_verified = staff.verification_status == VerificationStatus.VERIFIED
            if payload.is_active is not None:
                prov.is_active = payload.is_active
                prov.accepting_referrals = payload.is_active and prov.is_verified
            if payload.accepting_referrals is not None and user.is_active:
                prov.accepting_referrals = payload.accepting_referrals
    elif prov and payload.is_active is not None:
        prov.is_active = payload.is_active
        if not payload.is_active:
            prov.accepting_referrals = False

    record_audit_log(
        db,
        action="STAFF_ACCOUNT_UPDATED",
        resource_type="StaffProfile",
        resource_id=str(staff.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={
            "role": user.role.value,
            "department_id": staff.department_id,
            "is_active": user.is_active,
        },
    )
    db.commit()
    db.refresh(staff)
    return {
        "staff_profile_id": staff.id,
        "user_id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role.value,
        "is_user_active": user.is_active,
        "department_id": staff.department_id,
        "department_name": staff.department_name,
        "verification_status": staff.verification_status.value,
        "provider": serialize_provider(db, staff.support_provider) if staff.support_provider else None,
    }


@router.post("/staff/{staff_profile_id}/status")
def set_staff_active_status(
    staff_profile_id: int,
    payload: StaffStatusUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    staff = db.query(StaffProfile).filter(StaffProfile.id == staff_profile_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    enforce_same_university(current_user, staff.university_id)

    user = staff.user
    if user.id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Administrator cannot deactivate own account")

    user.is_active = payload.is_active
    if staff.support_provider:
        staff.support_provider.is_active = payload.is_active
        staff.support_provider.accepting_referrals = (
            payload.is_active and staff.support_provider.is_verified
        )

    record_audit_log(
        db,
        action="STAFF_ACCOUNT_REACTIVATED" if payload.is_active else "STAFF_ACCOUNT_DEACTIVATED",
        resource_type="StaffProfile",
        resource_id=str(staff.id),
        university_id=staff.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"target_user_id": user.id, "is_active": payload.is_active},
    )
    db.commit()
    return {
        "staff_profile_id": staff.id,
        "user_id": user.id,
        "is_user_active": user.is_active,
    }


@router.post("/staff/{staff_profile_id}/reset-password")
def reset_staff_password(
    staff_profile_id: int,
    payload: ResetStaffPasswordRequest = ResetStaffPasswordRequest(),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    staff = db.query(StaffProfile).filter(StaffProfile.id == staff_profile_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    enforce_same_university(current_user, staff.university_id)

    user = staff.user
    temp_password = payload.temporary_password or generate_temporary_password()
    user.password_hash = hash_password(temp_password)
    user.must_change_password = True

    record_audit_log(
        db,
        action="STAFF_PASSWORD_RESET",
        resource_type="User",
        resource_id=str(user.id),
        university_id=staff.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"staff_profile_id": staff.id, "must_change_password": True},
    )
    db.commit()
    return {
        "staff_profile_id": staff.id,
        "user_id": user.id,
        "email": user.email,
        "role": user.role.value,
        "must_change_password": True,
        "temporary_password": temp_password,
    }


@router.post("/staff/{staff_profile_id}/verify")
def verify_staff_member(
    staff_profile_id: int,
    payload: StaffVerificationActionRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    staff = db.query(StaffProfile).filter(StaffProfile.id == staff_profile_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff profile not found")
    enforce_same_university(current_user, staff.university_id)

    try:
        new_status = VerificationStatus(payload.status)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid verification status")

    staff.verification_status = new_status
    ver = StaffVerification(
        staff_profile_id=staff.id,
        university_id=staff.university_id,
        verified_by_user_id=current_user.id,
        status=new_status,
        credential_reference=payload.credential_reference,
        notes=payload.notes,
        reviewed_at=utc_now(),
    )
    db.add(ver)

    if staff.support_provider:
        staff.support_provider.is_verified = new_status == VerificationStatus.VERIFIED
        if new_status != VerificationStatus.VERIFIED:
            staff.support_provider.accepting_referrals = False

    record_audit_log(
        db,
        action="STAFF_VERIFICATION_UPDATED",
        resource_type="StaffProfile",
        resource_id=str(staff.id),
        university_id=staff.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"status": new_status.value},
    )
    db.commit()
    return {"staff_profile_id": staff.id, "verification_status": new_status.value}


@router.patch("/providers/{provider_id}", response_model=SupportProviderOut)
def update_provider_config(
    provider_id: int,
    payload: ProviderUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    provider = db.query(SupportProvider).filter(SupportProvider.id == provider_id).first()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    enforce_same_university(current_user, provider.university_id)

    for field in [
        "is_verified",
        "is_active",
        "accepting_referrals",
        "display_title",
        "primary_category_id",
        "primary_service_id",
        "supported_modes",
        "languages",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(provider, field, val)

    if payload.is_verified is not None and provider.staff_profile:
        provider.staff_profile.verification_status = (
            VerificationStatus.VERIFIED if payload.is_verified else VerificationStatus.SUSPENDED
        )

    if payload.specializations is not None:
        db.query(ProviderSpecialization).filter(
            ProviderSpecialization.provider_id == provider.id
        ).delete()
        for spec in payload.specializations:
            db.add(
                ProviderSpecialization(
                    provider_id=provider.id,
                    university_id=provider.university_id,
                    category_id=spec.get("category_id"),
                    triage_key=spec["triage_key"],
                    specialization_label=spec["specialization_label"],
                )
            )

    record_audit_log(
        db,
        action="PROVIDER_UPDATED",
        resource_type="SupportProvider",
        resource_id=str(provider.id),
        university_id=provider.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
    )
    db.commit()
    db.refresh(provider)
    return serialize_provider(db, provider)


@router.patch("/users/{user_id}/role")
def update_staff_role(
    user_id: int,
    payload: UserRoleUpdateRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    enforce_same_university(current_user, user.university_id)

    try:
        user.role = UserRole(payload.role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role")
    if payload.is_active is not None:
        user.is_active = payload.is_active

    record_audit_log(
        db,
        action="USER_ROLE_UPDATED",
        resource_type="User",
        resource_id=str(user.id),
        university_id=user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"new_role": user.role.value, "is_active": user.is_active},
    )
    db.commit()
    return {"user_id": user.id, "role": user.role.value, "is_active": user.is_active}


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return (
        db.query(AuditLog)
        .filter(AuditLog.university_id == current_user.university_id)
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )
