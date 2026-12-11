from typing import Dict, Optional, Set, Tuple
from fastapi import HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Query, Session
from app.models import (
    DEPARTMENT_STAFF_ROLES,
    Referral,
    ReferralStatus,
    StaffProfile,
    SupportCategory,
    SupportProvider,
    User,
    UserRole,
)

DEPARTMENT_ROLE_CATALOG: Dict[str, Dict[str, str]] = {
    "counselling-mental-wellbeing": {
        "role": UserRole.COUNSELLOR.value,
        "triage_key": "emotional_wellbeing",
        "department_name": "Counselling & Mental Wellbeing Cell",
        "default_designation": "Wellbeing Counsellor",
    },
    "academic-mentoring": {
        "role": UserRole.ACADEMIC_COORDINATOR.value,
        "triage_key": "academic_support",
        "department_name": "Academic Mentoring Cell",
        "default_designation": "Academic Coordinator",
    },
    "student-welfare": {
        "role": UserRole.WELFARE_OFFICER.value,
        "triage_key": "general_welfare",
        "department_name": "Student Welfare Department",
        "default_designation": "Student Welfare Officer",
    },
    "career-guidance": {
        "role": UserRole.CAREER_ADVISOR.value,
        "triage_key": "career_guidance",
        "department_name": "Career Guidance & Placement Cell",
        "default_designation": "Career Advisor",
    },
    "financial-assistance": {
        "role": UserRole.FINANCIAL_ASSISTANCE_OFFICER.value,
        "triage_key": "financial_assistance",
        "department_name": "Financial Assistance Cell",
        "default_designation": "Financial Assistance Officer",
    },
    "hostel-accommodation": {
        "role": UserRole.HOSTEL_WARDEN.value,
        "triage_key": "accommodation_support",
        "department_name": "Hostel & Accommodation Office",
        "default_designation": "Hostel Warden",
    },
    "anti-ragging-cell": {
        "role": UserRole.ANTI_RAGGING_OFFICER.value,
        "triage_key": "safety_protection",
        "department_name": "Anti-Ragging Cell",
        "default_designation": "Anti-Ragging Officer",
    },
    "internal-complaints-committee": {
        "role": UserRole.COMMITTEE_OFFICER.value,
        "triage_key": "safety_protection",
        "department_name": "Internal Complaints Committee",
        "default_designation": "ICC Committee Officer",
    },
    "accessibility-cell": {
        "role": UserRole.ACCESSIBILITY_COORDINATOR.value,
        "triage_key": "accessibility_support",
        "department_name": "Equal Opportunity & Accessibility Cell",
        "default_designation": "Accessibility Coordinator",
    },
    "campus-health-centre": {
        "role": UserRole.HEALTH_CENTRE_STAFF.value,
        "triage_key": "health_support",
        "department_name": "Campus Health Centre",
        "default_designation": "Campus Medical & Health Staff",
    },
    "peer-support-network": {
        "role": UserRole.PEER_SUPPORT_COORDINATOR.value,
        "triage_key": "social_peer_support",
        "department_name": "Peer Support & Mentoring Network",
        "default_designation": "Peer Support Coordinator",
    },
}

ROLE_TO_DEPARTMENT_SLUG: Dict[str, str] = {
    meta["role"]: slug for slug, meta in DEPARTMENT_ROLE_CATALOG.items()
}

STRICT_CONFIDENTIAL_SLUGS: Set[str] = {
    "anti-ragging-cell",
    "internal-complaints-committee",
}

SAFETY_ESCALATION_HANDLERS: Set[UserRole] = {
    UserRole.COUNSELLOR,
    UserRole.WELFARE_OFFICER,
    UserRole.ANTI_RAGGING_OFFICER,
    UserRole.COMMITTEE_OFFICER,
    UserRole.HEALTH_CENTRE_STAFF,
    UserRole.ADMIN,
}

CONFIDENTIAL_NOTES_ROLES: Set[UserRole] = {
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
}


def normalize_role(role: UserRole | str) -> UserRole:
    if isinstance(role, UserRole):
        return role
    raw = str(role).strip().upper()
    if raw.startswith("USERROLE."):
        raw = raw.split(".", 1)[1]
    return UserRole(raw)


def is_department_staff(user: User) -> bool:
    return normalize_role(user.role) in DEPARTMENT_STAFF_ROLES


def get_role_permissions(role: UserRole | str) -> Dict[str, bool]:
    r = normalize_role(role)
    is_staff = r in DEPARTMENT_STAFF_ROLES
    return {
        "is_staff": is_staff,
        "can_accept_decline": is_staff,
        "can_schedule_appointments": is_staff,
        "can_update_status": is_staff or r == UserRole.ADMIN,
        "can_record_completion": is_staff,
        "can_manage_follow_ups": is_staff,
        "can_record_confidential_notes": r in CONFIDENTIAL_NOTES_ROLES,
        "can_handle_safety_escalation": r in SAFETY_ESCALATION_HANDLERS,
        "can_coordinate_routing": r in {UserRole.WELFARE_OFFICER, UserRole.ADMIN},
        "can_manage_staff": r == UserRole.ADMIN,
        "strict_confidentiality": r
        in {UserRole.COUNSELLOR, UserRole.ANTI_RAGGING_OFFICER, UserRole.COMMITTEE_OFFICER},
    }


def get_staff_context(db: Session, user: User) -> Tuple[Optional[StaffProfile], Optional[SupportProvider], Optional[int]]:
    staff = db.query(StaffProfile).filter(StaffProfile.user_id == user.id).first()
    if not staff:
        return None, None, None
    provider = db.query(SupportProvider).filter(SupportProvider.staff_profile_id == staff.id).first()
    dept_id = staff.department_id or (provider.primary_category_id if provider else None)
    return staff, provider, dept_id


def _restricted_safety_category_ids(db: Session, university_id: int) -> Set[int]:
    rows = (
        db.query(SupportCategory.id)
        .filter(
            SupportCategory.university_id == university_id,
            SupportCategory.slug.in_(list(STRICT_CONFIDENTIAL_SLUGS)),
        )
        .all()
    )
    return {r[0] for r in rows}


def apply_referral_visibility_filter(db: Session, query: Query, user: User) -> Query:
    role = normalize_role(user.role)
    if role == UserRole.STUDENT:
        return query.filter(Referral.student_user_id == user.id)
    if role == UserRole.ADMIN:
        return query

    _, provider, dept_id = get_staff_context(db, user)
    provider_id = provider.id if provider else None

    if role == UserRole.WELFARE_OFFICER:
        restricted_cat_ids = _restricted_safety_category_ids(db, user.university_id)
        coordination_statuses = [
            ReferralStatus.SUBMITTED,
            ReferralStatus.TRIAGE_COMPLETED,
            ReferralStatus.AWAITING_PROVIDER,
            ReferralStatus.REASSIGNMENT_REQUIRED,
        ]
        conds = [
            Referral.status.in_(coordination_statuses),
            Referral.needs_human_coordination == True,
        ]
        if dept_id is not None:
            conds.append(Referral.category_id == dept_id)
        if provider_id is not None:
            conds.append(Referral.provider_id == provider_id)
        if restricted_cat_ids:
            conds.append(
                or_(
                    Referral.category_id.is_(None),
                    ~Referral.category_id.in_(list(restricted_cat_ids)),
                )
            )
        else:
            conds.append(True)
        return query.filter(or_(*conds))

    # All other 10 department staff roles: strictly their department OR explicitly assigned to them
    conds = []
    if provider_id is not None:
        conds.append(Referral.provider_id == provider_id)
    if dept_id is not None:
        conds.append(Referral.category_id == dept_id)
    if not conds:
        return query.filter(Referral.id == -1)
    return query.filter(or_(*conds))


def can_user_access_referral(db: Session, user: User, referral: Referral) -> bool:
    if user.university_id != referral.university_id:
        return False
    role = normalize_role(user.role)
    if role == UserRole.STUDENT:
        return referral.student_user_id == user.id
    if role == UserRole.ADMIN:
        return True

    _, provider, dept_id = get_staff_context(db, user)
    provider_id = provider.id if provider else None

    if role == UserRole.WELFARE_OFFICER:
        if provider_id is not None and referral.provider_id == provider_id:
            return True
        if dept_id is not None and referral.category_id == dept_id:
            return True
        if referral.status in {
            ReferralStatus.SUBMITTED,
            ReferralStatus.TRIAGE_COMPLETED,
            ReferralStatus.AWAITING_PROVIDER,
            ReferralStatus.REASSIGNMENT_REQUIRED,
        } or referral.needs_human_coordination:
            return True
        restricted_cat_ids = _restricted_safety_category_ids(db, user.university_id)
        return referral.category_id not in restricted_cat_ids

    if provider_id is not None and referral.provider_id == provider_id:
        return True
    if dept_id is not None and referral.category_id == dept_id:
        return True
    return False


def ensure_staff_can_act_on_referral(
    db: Session, user: User, referral: Referral, allow_unassigned_in_dept: bool = False
) -> SupportProvider:
    role = normalize_role(user.role)
    if role not in DEPARTMENT_STAFF_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only department staff members can perform this action",
        )
    if not can_user_access_referral(db, user, referral):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this department's referral",
        )
    staff, provider, dept_id = get_staff_context(db, user)
    if not staff or not provider:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No verified provider profile linked to this staff account",
        )
    if not provider.is_verified or not provider.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff provider account must be verified and active",
        )

    if referral.provider_id == provider.id:
        return provider
    if (
        allow_unassigned_in_dept
        and referral.provider_id is None
        and dept_id is not None
        and referral.category_id == dept_id
    ):
        return provider

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only the assigned staff member can act on this referral",
    )
