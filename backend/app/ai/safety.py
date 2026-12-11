import re
from typing import Dict, List


# Explicit high-urgency disclosure patterns that must trigger immediate human emergency guidance
# rather than waiting in a routine appointment queue.
URGENT_SAFETY_PATTERNS: List[tuple[str, str]] = [
    (r"\b(kill myself|end my life|ending my life|take my life|want to die|wish i was dead|suicid\w*)\b", "Immediate emotional crisis / self-harm disclosure"),
    (r"\b(self[- ]?harm|hurt myself|hurting myself|cut myself|cutting myself|overdose)\b", "Self-harm safety concern"),
    (r"\b(unsafe right now|in immediate danger|someone is hurting me|threatening me|physical assault|sexual assault|ragging me right now)\b", "Immediate personal safety concern"),
    (r"\b(severe ragging|blackmail|extortion|stalking me|being harassed right now)\b", "Urgent protection and safety concern"),
]


DEFAULT_EMERGENCY_RESOURCES = [
    {
        "label": "Campus 24x7 Security & Emergency Desk",
        "contact": "Available on campus at Main Gate Security / Campus Helpline",
        "note": "Immediate in-person safety and medical escort support",
    },
    {
        "label": "Tele-MANAS (National Mental Health Helpline, India)",
        "contact": "14416 or 1800-891-4416 (24x7 toll-free)",
        "note": "Trained counsellors available immediately by phone",
    },
    {
        "label": "National Emergency Number",
        "contact": "112",
        "note": "For any immediate physical safety or medical emergency",
    },
]


def evaluate_safety_escalation(text: str, university_emergency_info: str = "") -> Dict:
    """
    Screen for urgent disclosures requiring immediate verified human emergency resources.
    Does NOT diagnose or predict suicide risk; strictly triggers rapid human support visibility.
    """
    normalized = (text or "").lower()
    matched_reasons: List[str] = []
    for pattern, reason in URGENT_SAFETY_PATTERNS:
        if re.search(pattern, normalized):
            matched_reasons.append(reason)

    is_urgent = len(matched_reasons) > 0
    guidance = None
    if is_urgent:
        uni_line = (
            f" University emergency contact: {university_emergency_info}."
            if university_emergency_info
            else ""
        )
        guidance = (
            "Your safety matters right now. MindBridge cannot provide emergency medical or crisis care, "
            "so please reach out immediately to a verified human responder: call Tele-MANAS at 14416, "
            "dial 112 for immediate danger, or contact your Campus 24x7 Emergency Desk."
            f"{uni_line} A priority alert has also been flagged for university welfare responders so you are not left in an ordinary queue."
        )

    return {
        "safety_flag": is_urgent,
        "reasons": matched_reasons,
        "guidance": guidance,
        "emergency_resources": DEFAULT_EMERGENCY_RESOURCES if is_urgent else [],
    }
