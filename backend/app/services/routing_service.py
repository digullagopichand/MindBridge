from typing import Optional, Tuple
from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models import (
    Referral,
    ReferralStatus,
    StaffProfile,
    SupportCategory,
    SupportProvider,
    SupportRequest,
    SupportService,
    User,
    VerificationStatus,
)

ACTIVE_REFERRAL_STATUSES = {
    ReferralStatus.SUBMITTED,
    ReferralStatus.TRIAGE_COMPLETED,
    ReferralStatus.AWAITING_PROVIDER,
    ReferralStatus.PROVIDER_ASSIGNED,
    ReferralStatus.ACCEPTED,
    ReferralStatus.APPOINTMENT_PENDING,
    ReferralStatus.APPOINTMENT_SCHEDULED,
    ReferralStatus.SUPPORT_IN_PROGRESS,
    ReferralStatus.FOLLOW_UP_REQUIRED,
    ReferralStatus.FOLLOW_UP_SCHEDULED,
    ReferralStatus.REASSIGNMENT_REQUIRED,
}

ICC_SIGNALS = (
    "icc",
    "internal complaints",
    "sexual harassment",
    "harassment",
    "discrimination",
    "stalking",
    "assault",
    "misconduct",
    "unwelcome",
    "posh",
    "committee",
)

ANTI_RAGGING_SIGNALS = (
    "ragging",
    "anti-ragging",
    "anti ragging",
    "hazing",
    "seniors",
    "bully",
    "bullying",
    "intimidation",
    "hostel ragging",
)


def _select_safety_category(
    cats: list[SupportCategory], support_request: SupportRequest
) -> SupportCategory:
    by_slug = {c.slug: c for c in cats}
    text_parts = [support_request.concern_summary or ""]
    if support_request.preferred_support_type:
        text_parts.append(support_request.preferred_support_type)
    combined = " ".join(text_parts).lower()

    icc_hits = sum(1 for sig in ICC_SIGNALS if sig in combined)
    ragging_hits = sum(1 for sig in ANTI_RAGGING_SIGNALS if sig in combined)

    if icc_hits > ragging_hits and "internal-complaints-committee" in by_slug:
        return by_slug["internal-complaints-committee"]
    if "anti-ragging-cell" in by_slug:
        return by_slug["anti-ragging-cell"]
    return cats[0]


def resolve_routing_targets(
    db: Session,
    university_id: int,
    support_request: SupportRequest,
    requested_category_id: Optional[int] = None,
    requested_service_id: Optional[int] = None,
    requested_provider_id: Optional[int] = None,
    request_human_coordination: bool = False,
) -> Tuple[Optional[SupportCategory], Optional[SupportService], Optional[SupportProvider]]:
    category: Optional[SupportCategory] = None
    service: Optional[SupportService] = None

    if requested_service_id:
        service = (
            db.query(SupportService)
            .filter(
                SupportService.id == requested_service_id,
                SupportService.university_id == university_id,
                SupportService.is_active == True,
            )
            .first()
        )
        if not service:
            raise HTTPException(status_code=404, detail="Selected support service not found")
        category = (
            db.query(SupportCategory)
            .filter(
                SupportCategory.id == service.category_id,
                SupportCategory.university_id == university_id,
                SupportCategory.is_active == True,
            )
            .first()
        )
        if not category:
            raise HTTPException(status_code=404, detail="Department for selected service is inactive")
        if requested_category_id and requested_category_id != category.id:
            raise HTTPException(
                status_code=400,
                detail="Selected service does not belong to the specified department",
            )
    elif requested_category_id:
        category = (
            db.query(SupportCategory)
            .filter(
                SupportCategory.id == requested_category_id,
                SupportCategory.university_id == university_id,
                SupportCategory.is_active == True,
            )
            .first()
        )
        if not category:
            raise HTTPException(status_code=404, detail="Selected support department not found")
    else:
        triage_key = None
        if support_request.triage_result:
            triage_key = support_request.triage_result.primary_category_key
        elif support_request.primary_concern_category:
            triage_key = support_request.primary_concern_category
        else:
            triage_key = "general_welfare"

        matching_cats = (
            db.query(SupportCategory)
            .filter(
                SupportCategory.university_id == university_id,
                SupportCategory.is_active == True,
                SupportCategory.triage_key == triage_key,
            )
            .order_by(SupportCategory.display_order.asc(), SupportCategory.id.asc())
            .all()
        )
        if len(matching_cats) == 1:
            category = matching_cats[0]
        elif len(matching_cats) > 1:
            if triage_key == "safety_protection":
                category = _select_safety_category(matching_cats, support_request)
            else:
                category = matching_cats[0]

    if category and not service:
        service = (
            db.query(SupportService)
            .filter(
                SupportService.university_id == university_id,
                SupportService.category_id == category.id,
                SupportService.is_active == True,
            )
            .order_by(SupportService.id.asc())
            .first()
        )

    provider: Optional[SupportProvider] = None
    if requested_provider_id:
        provider = (
            db.query(SupportProvider)
            .join(StaffProfile, SupportProvider.staff_profile_id == StaffProfile.id)
            .join(User, StaffProfile.user_id == User.id)
            .filter(
                SupportProvider.id == requested_provider_id,
                SupportProvider.university_id == university_id,
            )
            .first()
        )
        if not provider:
            raise HTTPException(status_code=404, detail="Selected provider not found")
        if (
            not provider.is_verified
            or not provider.is_active
            or not provider.accepting_referrals
            or provider.staff_profile.verification_status != VerificationStatus.VERIFIED
            or not provider.staff_profile.user.is_active
        ):
            raise HTTPException(
                status_code=400,
                detail="Selected provider is not currently active, verified, or accepting referrals",
            )
        if category and category.slug in {"anti-ragging-cell", "internal-complaints-committee"}:
            prov_dept = provider.staff_profile.department_id or provider.primary_category_id
            if prov_dept != category.id:
                raise HTTPException(
                    status_code=400,
                    detail="Selected provider does not belong to this confidential support cell",
                )
        if not category and (provider.primary_category_id or provider.staff_profile.department_id):
            cat_id = provider.primary_category_id or provider.staff_profile.department_id
            category = db.query(SupportCategory).filter(SupportCategory.id == cat_id).first()
            if category and not service:
                service = (
                    db.query(SupportService)
                    .filter(
                        SupportService.university_id == university_id,
                        SupportService.category_id == category.id,
                        SupportService.is_active == True,
                    )
                    .order_by(SupportService.id.asc())
                    .first()
                )
    elif category and not request_human_coordination:
        candidates = (
            db.query(SupportProvider)
            .join(StaffProfile, SupportProvider.staff_profile_id == StaffProfile.id)
            .join(User, StaffProfile.user_id == User.id)
            .filter(
                SupportProvider.university_id == university_id,
                SupportProvider.is_verified == True,
                SupportProvider.is_active == True,
                SupportProvider.accepting_referrals == True,
                StaffProfile.verification_status == VerificationStatus.VERIFIED,
                User.is_active == True,
                or_(
                    SupportProvider.primary_category_id == category.id,
                    StaffProfile.department_id == category.id,
                ),
            )
            .order_by(SupportProvider.id.asc())
            .all()
        )
        best_provider: Optional[SupportProvider] = None
        best_load = 10**9
        for cand in candidates:
            active_load = (
                db.query(Referral)
                .filter(
                    Referral.provider_id == cand.id,
                    Referral.status.in_(list(ACTIVE_REFERRAL_STATUSES)),
                )
                .count()
            )
            if active_load < cand.max_active_referrals and active_load < best_load:
                best_load = active_load
                best_provider = cand
        provider = best_provider

    return category, service, provider
