from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.middleware.auth import get_optional_user
from app.models import (
    ProviderAvailability,
    ProviderSpecialization,
    StaffProfile,
    SupportCategory,
    SupportProvider,
    SupportService,
    University,
    User,
    VerificationStatus,
)
from app.schemas.directory import (
    AvailabilitySlotOut,
    SpecializationOut,
    SupportCategoryOut,
    SupportProviderOut,
    SupportServiceOut,
)
from app.utils.security import utc_now

router = APIRouter(prefix="/api/directory", tags=["Support Directory"])


def _resolve_university_id(
    db: Session,
    university_id: Optional[int],
    current_user: Optional[User],
) -> int:
    if current_user:
        if university_id and university_id != current_user.university_id:
            raise HTTPException(status_code=403, detail="Cross-university directory access is forbidden")
        return current_user.university_id
    if university_id:
        return university_id
    uni = db.query(University).filter(University.is_active == True).order_by(University.id.asc()).first()
    if not uni:
        raise HTTPException(status_code=404, detail="No active university configured")
    return uni.id


def serialize_provider(db: Session, provider: SupportProvider) -> SupportProviderOut:
    now = utc_now()
    available_count = (
        db.query(ProviderAvailability)
        .filter(
            ProviderAvailability.provider_id == provider.id,
            ProviderAvailability.is_active == True,
            ProviderAvailability.is_booked == False,
            ProviderAvailability.start_time >= now,
        )
        .count()
    )
    staff = provider.staff_profile
    user = staff.user if staff else None
    return SupportProviderOut(
        id=provider.id,
        university_id=provider.university_id,
        staff_profile_id=provider.staff_profile_id,
        user_id=user.id if user else 0,
        full_name=user.full_name if user else "Verified Staff",
        designation=staff.designation if staff else "",
        department_name=staff.department_name if staff else None,
        qualification=staff.qualification if staff else None,
        bio=staff.bio if staff else None,
        office_location=staff.office_location if staff else None,
        display_title=provider.display_title,
        languages=provider.languages,
        supported_modes=provider.supported_modes,
        primary_category_id=provider.primary_category_id,
        primary_category_name=provider.primary_category.name if provider.primary_category else None,
        primary_service_id=provider.primary_service_id,
        is_verified=provider.is_verified,
        is_active=provider.is_active,
        accepting_referrals=provider.accepting_referrals,
        is_demo=provider.is_demo,
        specializations=[SpecializationOut.model_validate(s) for s in provider.specializations],
        available_slots_count=available_count,
    )


@router.get("/categories", response_model=List[SupportCategoryOut])
def list_categories(
    university_id: Optional[int] = Query(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    uni_id = _resolve_university_id(db, university_id, current_user)
    categories = (
        db.query(SupportCategory)
        .options(joinedload(SupportCategory.services))
        .filter(SupportCategory.university_id == uni_id, SupportCategory.is_active == True)
        .order_by(SupportCategory.display_order.asc(), SupportCategory.id.asc())
        .all()
    )
    result = []
    for cat in categories:
        active_services = [
            SupportServiceOut.model_validate(s) for s in cat.services if s.is_active
        ]
        result.append(
            SupportCategoryOut(
                id=cat.id,
                university_id=cat.university_id,
                name=cat.name,
                slug=cat.slug,
                triage_key=cat.triage_key,
                description=cat.description,
                contact_email=cat.contact_email,
                contact_location=cat.contact_location,
                is_emergency_capable=cat.is_emergency_capable,
                is_active=cat.is_active,
                is_demo=cat.is_demo,
                display_order=cat.display_order,
                services=active_services,
            )
        )
    return result


@router.get("/providers", response_model=List[SupportProviderOut])
def list_verified_providers(
    university_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    triage_key: Optional[str] = Query(default=None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    uni_id = _resolve_university_id(db, university_id, current_user)
    query = (
        db.query(SupportProvider)
        .join(StaffProfile, SupportProvider.staff_profile_id == StaffProfile.id)
        .join(User, StaffProfile.user_id == User.id)
        .filter(
            SupportProvider.university_id == uni_id,
            SupportProvider.is_verified == True,
            SupportProvider.is_active == True,
            StaffProfile.verification_status == VerificationStatus.VERIFIED,
            User.is_active == True,
        )
    )
    if category_id:
        query = query.filter(SupportProvider.primary_category_id == category_id)
    if triage_key:
        spec_provider_ids = [
            row[0]
            for row in db.query(ProviderSpecialization.provider_id)
            .filter(
                ProviderSpecialization.university_id == uni_id,
                ProviderSpecialization.triage_key == triage_key,
            )
            .all()
        ]
        cat_ids = [
            row[0]
            for row in db.query(SupportCategory.id)
            .filter(
                SupportCategory.university_id == uni_id,
                SupportCategory.triage_key == triage_key,
            )
            .all()
        ]
        if spec_provider_ids or cat_ids:
            from sqlalchemy import or_

            conditions = []
            if spec_provider_ids:
                conditions.append(SupportProvider.id.in_(spec_provider_ids))
            if cat_ids:
                conditions.append(SupportProvider.primary_category_id.in_(cat_ids))
            query = query.filter(or_(*conditions))
        else:
            return []

    providers = query.order_by(SupportProvider.id.asc()).all()
    return [serialize_provider(db, p) for p in providers]


@router.get("/providers/{provider_id}/slots", response_model=List[AvailabilitySlotOut])
def list_provider_available_slots(
    provider_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    provider = db.query(SupportProvider).filter(SupportProvider.id == provider_id).first()
    if not provider or not provider.is_verified or not provider.is_active:
        raise HTTPException(status_code=404, detail="Verified active provider not found")
    if current_user and provider.university_id != current_user.university_id:
        raise HTTPException(status_code=403, detail="Cross-university access is forbidden")

    now = utc_now()
    slots = (
        db.query(ProviderAvailability)
        .filter(
            ProviderAvailability.provider_id == provider_id,
            ProviderAvailability.is_active == True,
            ProviderAvailability.is_booked == False,
            ProviderAvailability.start_time >= now,
        )
        .order_by(ProviderAvailability.start_time.asc())
        .all()
    )
    return [AvailabilitySlotOut.model_validate(s) for s in slots]
