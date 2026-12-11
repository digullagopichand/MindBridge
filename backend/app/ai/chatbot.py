from typing import Any, Dict, List
from app.ai.classifier import CATEGORY_DEFINITIONS, triage_engine


CATEGORY_EXPLANATIONS: Dict[str, str] = {
    "academic_support": "Academic Mentoring Cell can help with study plans, exam backlog strategies, and faculty coordination.",
    "emotional_wellbeing": "Counselling & Mental Wellbeing Cell connects you with a qualified counsellor in a confidential setting.",
    "social_peer_support": "Peer Support & Mentoring Network pairs you with trained student mentors for campus adjustment.",
    "financial_assistance": "Financial Assistance Cell assists with scholarships, fee extensions, and emergency student aid.",
    "career_guidance": "Career Guidance & Placement Cell supports internships, resumes, and career planning.",
    "accommodation_support": "Hostel & Accommodation Office handles room allotments, hostel concerns, and facility support.",
    "health_support": "Campus Health Centre provides medical consultations, first aid, and health guidance.",
    "accessibility_support": "Equal Opportunity & Accessibility Cell arranges academic accommodations and assistive support.",
    "general_welfare": "Student Welfare Department helps coordinate across multiple university offices.",
    "safety_protection": "Anti-Ragging Cell / Internal Complaints Committee provides confidential safety and protection action.",
}


class ControlledWellbeingChatbot:
    """
    Controlled, non-diagnostic conversational wellbeing navigator.
    Works reliably without external LLMs, asks empathetic follow-up questions,
    offers service explanations, triggers immediate safety escalation when needed,
    and prepares a structured referral summary.
    """

    def process_turn(
        self,
        history: List[Dict[str, Any]],
        user_message: str,
        university_emergency_info: str = "",
        available_categories: List[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        combined_student_text = " ".join(
            [m["content"] for m in history if m.get("role") == "user"] + [user_message]
        )

        triage = triage_engine.classify(
            combined_student_text,
            university_emergency_info=university_emergency_info,
        )

        user_turns = sum(1 for m in history if m.get("role") == "user") + 1

        if triage["safety_flag"]:
            reply = (
                "Thank you for telling me what you are going through. Your safety is the highest priority right now. "
                "Please connect immediately with a human responder using the emergency contacts shown on screen "
                "(Tele-MANAS: 14416, Emergency: 112, or Campus 24x7 Security Desk). "
                "I cannot provide clinical diagnosis or emergency crisis treatment, but you can also submit a priority "
                "support request right away so a Student Welfare Officer is alerted immediately."
            )
            return {
                "reply": reply,
                "stage": "SAFETY_ESCALATED",
                "triage": triage,
                "quick_replies": [
                    "Submit priority support request now",
                    "Show emergency contacts",
                ],
                "ready_for_referral": True,
            }

        primary_key = triage["primary_category_key"]
        primary_label = triage["primary_category_label"]
        confidence = triage["confidence_score"]
        service_note = CATEGORY_EXPLANATIONS.get(primary_key, "")

        # Special empathetic handling matching multi-concern or academic + stress
        lower_msg = user_message.lower()
        has_academic_and_stress = (
            any(k in lower_msg for k in ("academic", "exam", "study", "grades", "backlog"))
            and any(k in lower_msg for k in ("pressure", "stress", "anxious", "overwhelmed", "cope"))
        )

        if user_turns == 1:
            if confidence < 0.55:
                reply = (
                    "I'm here to help you find the right person on campus. "
                    "Could you tell me a little more about what has been weighing on you—for instance, "
                    "is it related to academics, emotional stress, hostel/housing, finances, health, or safety?"
                )
                stage = "CLARIFYING"
                quick_replies = [
                    "Academic pressure & exams",
                    "Stress or emotional wellbeing",
                    "Hostel or financial issue",
                    "Unsure — connect me with Student Welfare",
                ]
                ready = False
            elif has_academic_and_stress:
                reply = (
                    "I'm sorry things have been difficult. Academic pressure can feel really heavy. "
                    "Would you like help finding an academic advisor, a qualified counsellor, or both? "
                    "You can also tell me if you prefer an in-person or online appointment."
                )
                stage = "EXPLORING"
                quick_replies = [
                    "Connect with a qualified counsellor",
                    "Connect with an academic advisor",
                    "Both — I need coordinated support",
                ]
                ready = True
            else:
                reply = (
                    f"Thank you for sharing that with me. Based on what you described, "
                    f"**{primary_label}** seems like a helpful place to start. {service_note} "
                    "How is this affecting your daily routine or studies, and would you prefer an in-person or online session?"
                )
                stage = "EXPLORING"
                quick_replies = [
                    "Prefer an online session",
                    "Prefer an in-person session",
                    "Tell me more about available services",
                ]
                ready = True
        else:
            if "tell me more" in lower_msg or "services" in lower_msg or "available" in lower_msg:
                cat_lines = []
                if available_categories:
                    for c in available_categories[:5]:
                        cat_lines.append(f"- {c['name']}: {c['description']}")
                services_text = "\n".join(cat_lines) if cat_lines else service_note
                reply = (
                    f"Here are relevant university support options for you:\n{services_text}\n\n"
                    "Whenever you're ready, you can review the recommended providers and submit a confidential referral request."
                )
                stage = "READY_FOR_REFERRAL"
                quick_replies = [
                    "Create referral from this chat",
                    "Browse verified providers",
                ]
                ready = True
            else:
                other_recs = [
                    r["label"]
                    for r in triage["recommended_categories"]
                    if r["category_key"] != primary_key
                ]
                also_text = (
                    f" We can also coordinate with {', '.join(other_recs)}."
                    if other_recs
                    else ""
                )
                reply = (
                    f"Got it — thank you for clarifying. I recommend connecting with **{primary_label}**."
                    f"{also_text} {service_note} "
                    "Note that I don't diagnose or replace a qualified professional, and nothing is shared with a provider "
                    "until you review and consent. Would you like to proceed to choose a verified provider and request an appointment?"
                )
                stage = "READY_FOR_REFERRAL"
                quick_replies = [
                    "Proceed to recommendations & referral",
                    "I have another question",
                ]
                ready = True

        return {
            "reply": reply,
            "stage": stage,
            "triage": triage,
            "quick_replies": quick_replies,
            "ready_for_referral": ready,
        }


chatbot_engine = ControlledWellbeingChatbot()
