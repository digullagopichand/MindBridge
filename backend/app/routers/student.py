from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.middleware.auth import require_roles
from app.models import (
    ChatbotConversation,
    ConsentRecord,
    StudentProfile,
    SupportRequest,
    University,
    User,
    UserRole,
)
from app.schemas.auth import StudentProfileUpdate
from app.schemas.triage import SupportRequestOut
from app.services.audit_service import record_audit_log
from app.utils.security import utc_now

router = APIRouter(prefix="/api/student", tags=["Student Profile & Privacy"])


@router.get("/requests", response_model=List[SupportRequestOut])
def list_my_support_requests(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    return (
        db.query(SupportRequest)
        .filter(
            SupportRequest.university_id == current_user.university_id,
            SupportRequest.student_user_id == current_user.id,
        )
        .order_by(SupportRequest.created_at.desc())
        .all()
    )


@router.get("/profile")
def get_student_profile(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    consents = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.student_user_id == current_user.id)
        .order_by(ConsentRecord.consented_at.desc())
        .limit(20)
        .all()
    )
    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "university_id": current_user.university_id,
            "is_demo": current_user.is_demo,
        },
        "profile": {
            "student_identifier": profile.student_identifier if profile else None,
            "department": profile.department if profile else None,
            "year_of_study": profile.year_of_study if profile else None,
            "preferred_contact_mode": profile.preferred_contact_mode if profile else "IN_PERSON",
            "preferred_language": profile.preferred_language if profile else "English",
            "phone": profile.phone if profile else None,
            "emergency_contact_name": profile.emergency_contact_name if profile else None,
            "emergency_contact_phone": profile.emergency_contact_phone if profile else None,
            "data_retention_consent": profile.data_retention_consent if profile else True,
            "deletion_requested_at": profile.deletion_requested_at if profile else None,
        },
        "privacy_policy": {
            "data_retention_days": uni.data_retention_days if uni else 365,
            "policy_text": uni.privacy_policy_text if uni else "",
        },
        "consent_records": [
            {
                "id": c.id,
                "consent_type": c.consent_type,
                "consented": c.consented,
                "scope_description": c.scope_description,
                "consented_at": c.consented_at,
            }
            for c in consents
        ],
    }


@router.patch("/profile")
def update_student_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id, university_id=current_user.university_id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    for field in [
        "department",
        "year_of_study",
        "preferred_contact_mode",
        "preferred_language",
        "phone",
        "emergency_contact_name",
        "emergency_contact_phone",
        "data_retention_consent",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    return {"message": "Profile and privacy preferences updated"}


@router.post("/privacy/request-deletion")
def request_account_data_deletion(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    profile.deletion_requested_at = utc_now()
    # Immediately clear stored chatbot conversation logs upon student privacy deletion request
    db.query(ChatbotConversation).filter(
        ChatbotConversation.student_user_id == current_user.id
    ).delete()

    record_audit_log(
        db,
        action="STUDENT_DATA_DELETION_REQUESTED",
        resource_type="StudentProfile",
        resource_id=str(profile.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
    )
    db.commit()
    return {
        "message": "Your chatbot history has been cleared and your data deletion request has been logged for institutional compliance review."
    }
