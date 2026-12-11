from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.ai import chatbot_engine, triage_engine
from app.database import get_db
from app.middleware.auth import get_current_user, require_roles
from app.models import (
    ChatbotConversation,
    ConsentRecord,
    RequestSource,
    StaffProfile,
    SupportCategory,
    SupportProvider,
    SupportRequest,
    TriageResult,
    University,
    UrgencyLevel,
    User,
    UserRole,
    VerificationStatus,
)
from app.routers.directory import serialize_provider
from app.schemas.triage import (
    ChatbotConvertRequest,
    ChatbotMessageRequest,
    ChatbotSessionOut,
    QuestionnaireSubmitRequest,
    SupportRequestOut,
    TriageClassifyPreviewRequest,
    TriageResultOut,
)
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification
from app.utils.security import utc_now

router = APIRouter(prefix="/api/triage", tags=["AI Triage & Chatbot"])


def _find_matching_providers_and_contacts(
    db: Session, university_id: int, recommended_categories: List[Dict[str, Any]]
) -> Dict[str, Any]:
    triage_keys = [c["category_key"] for c in recommended_categories]
    cats = (
        db.query(SupportCategory)
        .filter(
            SupportCategory.university_id == university_id,
            SupportCategory.is_active == True,
            SupportCategory.triage_key.in_(triage_keys) if triage_keys else True,
        )
        .all()
    )
    cat_ids = [c.id for c in cats]

    providers_q = (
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
        )
    )
    if cat_ids:
        providers_q = providers_q.filter(SupportProvider.primary_category_id.in_(cat_ids))

    providers = [serialize_provider(db, p) for p in providers_q.all()]
    alternative_contacts = [
        {
            "category_id": c.id,
            "name": c.name,
            "contact_email": c.contact_email,
            "contact_location": c.contact_location,
            "triage_key": c.triage_key,
        }
        for c in cats
    ]
    return {
        "matching_providers": providers,
        "alternative_contacts": alternative_contacts,
    }


def _alert_safety_escalation(db: Session, university: University, student: User, req_id: int):
    staff_responders = (
        db.query(User)
        .filter(
            User.university_id == university.id,
            User.is_active == True,
            User.role.in_([UserRole.WELFARE_OFFICER, UserRole.ADMIN]),
        )
        .all()
    )
    for staff in staff_responders:
        create_notification(
            db,
            university_id=university.id,
            user_id=staff.id,
            title="URGENT SAFETY ESCALATION: Student Support Request",
            message=(
                f"Support Request #{req_id} from {student.full_name} triggered safety escalation. "
                "Immediate human review and outreach is required."
            ),
            notification_type="SAFETY_ALERT",
            related_entity_type="SupportRequest",
            related_entity_id=req_id,
            send_email=True,
        )


@router.post("/classify")
def preview_classification(
    payload: TriageClassifyPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    res = triage_engine.classify(
        payload.text,
        preferred_category_hint=payload.preferred_category_hint,
        impact_level=payload.impact_level,
        university_emergency_info=uni.emergency_contact_info if uni else "",
    )
    matches = _find_matching_providers_and_contacts(
        db, current_user.university_id, res["recommended_categories"]
    )
    return {**res, **matches}


@router.post("/questionnaire", status_code=status.HTTP_201_CREATED)
def submit_questionnaire(
    payload: QuestionnaireSubmitRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    combined_text = payload.concern_summary
    if payload.additional_notes:
        combined_text = f"{combined_text}. {payload.additional_notes}"

    triage_out = triage_engine.classify(
        combined_text,
        preferred_category_hint=payload.primary_concern_category,
        impact_level=payload.impact_level,
        university_emergency_info=uni.emergency_contact_info if uni else "",
    )

    urgency = UrgencyLevel.MODERATE
    if triage_out["safety_flag"]:
        urgency = UrgencyLevel.URGENT_SAFETY
    elif payload.impact_level and payload.impact_level.lower() in {"high", "severe"}:
        urgency = UrgencyLevel.HIGH
    elif payload.impact_level and payload.impact_level.lower() == "low":
        urgency = UrgencyLevel.LOW

    support_req = SupportRequest(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        source=RequestSource.QUESTIONNAIRE,
        primary_concern_category=payload.primary_concern_category,
        concern_summary=payload.concern_summary.strip(),
        impact_level=payload.impact_level,
        preferred_support_type=payload.preferred_support_type,
        preferred_mode=payload.preferred_mode,
        questionnaire_answers=payload.model_dump(),
        urgency_level=urgency,
        is_safety_escalated=triage_out["safety_flag"],
        is_demo=current_user.is_demo,
    )
    db.add(support_req)
    db.flush()

    triage_row = TriageResult(
        support_request_id=support_req.id,
        university_id=current_user.university_id,
        primary_category_key=triage_out["primary_category_key"],
        primary_category_label=triage_out["primary_category_label"],
        recommended_categories=triage_out["recommended_categories"],
        confidence_score=triage_out["confidence_score"],
        needs_human_review=triage_out["needs_human_review"],
        safety_flag=triage_out["safety_flag"],
        safety_guidance=triage_out["safety_guidance"],
        explanation=triage_out["explanation"],
        clarification_prompt=triage_out["clarification_prompt"],
        engine_version=triage_out["engine_version"],
    )
    db.add(triage_row)

    consent = ConsentRecord(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        support_request_id=support_req.id,
        consent_type="TRIAGE_PRIVACY_CONSENT",
        consented=payload.privacy_consent,
        scope_description="Consent to process support questionnaire for wellbeing triage and provider matching",
    )
    db.add(consent)

    if triage_out["safety_flag"] and uni:
        _alert_safety_escalation(db, uni, current_user, support_req.id)

    record_audit_log(
        db,
        action="QUESTIONNAIRE_SUBMITTED",
        resource_type="SupportRequest",
        resource_id=str(support_req.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        metadata={"safety_escalated": triage_out["safety_flag"]},
    )
    db.commit()
    db.refresh(support_req)

    matches = _find_matching_providers_and_contacts(
        db, current_user.university_id, triage_out["recommended_categories"]
    )
    return {
        "support_request": SupportRequestOut.model_validate(support_req),
        "triage": TriageResultOut.model_validate(triage_row),
        "emergency_resources": triage_out["emergency_resources"],
        **matches,
    }


@router.get("/chatbot/sessions", response_model=List[ChatbotSessionOut])
def list_chatbot_sessions(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    return (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.university_id == current_user.university_id,
            ChatbotConversation.student_user_id == current_user.id,
        )
        .order_by(ChatbotConversation.updated_at.desc())
        .all()
    )


@router.post("/chatbot/sessions", response_model=ChatbotSessionOut, status_code=status.HTTP_201_CREATED)
def create_chatbot_session(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    greeting = {
        "role": "assistant",
        "content": (
            "Hello! I'm MindBridge's support navigation assistant. I don't diagnose or replace "
            "a qualified professional, but I can help you figure out which university support service "
            "fits your needs and connect you with a real person. What has been on your mind lately?"
        ),
        "timestamp": utc_now().isoformat(),
    }
    session = ChatbotConversation(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        title="Wellbeing Support Chat",
        messages=[greeting],
        detected_categories=[],
        current_stage="GREETING",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.post("/chatbot/sessions/{session_id}/message")
def send_chatbot_message(
    session_id: int,
    payload: ChatbotMessageRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    session = (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.id == session_id,
            ChatbotConversation.student_user_id == current_user.id,
            ChatbotConversation.university_id == current_user.university_id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    uni = db.query(University).filter(University.id == current_user.university_id).first()
    cats = (
        db.query(SupportCategory)
        .filter(SupportCategory.university_id == current_user.university_id, SupportCategory.is_active == True)
        .all()
    )
    cat_dicts = [{"name": c.name, "description": c.description, "triage_key": c.triage_key} for c in cats]

    history = list(session.messages or [])
    result = chatbot_engine.process_turn(
        history=history,
        user_message=payload.message.strip(),
        university_emergency_info=uni.emergency_contact_info if uni else "",
        available_categories=cat_dicts,
    )

    now_iso = utc_now().isoformat()
    history.append({"role": "user", "content": payload.message.strip(), "timestamp": now_iso})
    history.append({"role": "assistant", "content": result["reply"], "timestamp": now_iso})

    session.messages = history
    session.detected_categories = result["triage"]["recommended_categories"]
    session.current_stage = result["stage"]
    if result["triage"]["safety_flag"]:
        session.safety_triggered = True
    session.updated_at = utc_now()

    db.commit()
    db.refresh(session)

    matches = _find_matching_providers_and_contacts(
        db, current_user.university_id, result["triage"]["recommended_categories"]
    )
    return {
        "session": ChatbotSessionOut.model_validate(session),
        "triage": result["triage"],
        "quick_replies": result["quick_replies"],
        "ready_for_referral": result["ready_for_referral"],
        **matches,
    }


@router.post("/chatbot/sessions/{session_id}/convert", status_code=status.HTTP_201_CREATED)
def convert_chatbot_to_support_request(
    session_id: int,
    payload: ChatbotConvertRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    session = (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.id == session_id,
            ChatbotConversation.student_user_id == current_user.id,
            ChatbotConversation.university_id == current_user.university_id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    user_messages = [m["content"] for m in (session.messages or []) if m.get("role") == "user"]
    if not user_messages:
        raise HTTPException(status_code=400, detail="Please share a brief message before creating a request")

    summary = " | ".join(user_messages)[:2500]
    uni = db.query(University).filter(University.id == current_user.university_id).first()
    triage_out = triage_engine.classify(
        summary,
        impact_level=payload.impact_level,
        university_emergency_info=uni.emergency_contact_info if uni else "",
    )

    support_req = SupportRequest(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        source=RequestSource.CHATBOT,
        primary_concern_category=triage_out["primary_category_key"],
        concern_summary=summary,
        impact_level=payload.impact_level,
        preferred_mode=payload.preferred_mode,
        chatbot_conversation_id=session.id,
        urgency_level=UrgencyLevel.URGENT_SAFETY if triage_out["safety_flag"] else UrgencyLevel.MODERATE,
        is_safety_escalated=triage_out["safety_flag"],
        is_demo=current_user.is_demo,
    )
    db.add(support_req)
    db.flush()

    triage_row = TriageResult(
        support_request_id=support_req.id,
        university_id=current_user.university_id,
        primary_category_key=triage_out["primary_category_key"],
        primary_category_label=triage_out["primary_category_label"],
        recommended_categories=triage_out["recommended_categories"],
        confidence_score=triage_out["confidence_score"],
        needs_human_review=triage_out["needs_human_review"],
        safety_flag=triage_out["safety_flag"],
        safety_guidance=triage_out["safety_guidance"],
        explanation=triage_out["explanation"],
        clarification_prompt=triage_out["clarification_prompt"],
        engine_version=triage_out["engine_version"],
    )
    db.add(triage_row)

    consent = ConsentRecord(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        support_request_id=support_req.id,
        consent_type="CHATBOT_REFERRAL_CONSENT",
        consented=payload.privacy_consent,
        scope_description="Consent to convert wellbeing navigation summary into a support request",
    )
    db.add(consent)

    session.is_closed = True
    if triage_out["safety_flag"] and uni:
        _alert_safety_escalation(db, uni, current_user, support_req.id)

    db.commit()
    db.refresh(support_req)

    matches = _find_matching_providers_and_contacts(
        db, current_user.university_id, triage_out["recommended_categories"]
    )
    return {
        "support_request": SupportRequestOut.model_validate(support_req),
        "triage": TriageResultOut.model_validate(triage_row),
        "emergency_resources": triage_out["emergency_resources"],
        **matches,
    }


@router.delete("/chatbot/sessions/{session_id}")
def delete_chatbot_session(
    session_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    session = (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.id == session_id,
            ChatbotConversation.student_user_id == current_user.id,
            ChatbotConversation.university_id == current_user.university_id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    db.delete(session)
    db.commit()
    return {"message": "Conversation deleted"}
