import math
from typing import Any, Dict, List, Optional
from app.ai.preprocessing import preprocess_text
from app.ai.safety import evaluate_safety_escalation
from app.config import get_settings


CATEGORY_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "academic_support": {
        "label": "Academic support",
        "description": "Coursework difficulty, exam stress, study planning, attendance concerns, or faculty mentoring.",
        "keywords": {
            "exam": 2.2, "exams": 2.2, "study": 1.8, "studying": 1.8, "grades": 2.2,
            "grade": 2.0, "backlog": 2.5, "backlogs": 2.5, "assignment": 2.0, "assignments": 2.0,
            "attendance": 2.3, "academic": 2.4, "syllabus": 2.0, "fail": 2.1, "failing": 2.2,
            "professor": 1.6, "mentor": 1.7, "lab": 1.5, "semester": 1.8, "deadline": 1.7,
            "course": 1.6, "focus": 1.4, "concentration": 1.5, "cgpa": 2.4, "gpa": 2.4,
        },
        "phrases": {
            "academic pressure": 3.5, "falling behind": 2.8, "failing classes": 3.2,
            "exam stress": 3.0, "time management": 2.4, "study plan": 2.5,
        },
    },
    "emotional_wellbeing": {
        "label": "Emotional wellbeing",
        "description": "Stress, anxiety, sadness, overwhelm, sleep struggles, burnout, or personal emotional support.",
        "keywords": {
            "anxious": 2.5, "anxiety": 2.6, "stress": 2.2, "stressed": 2.3, "sad": 2.2,
            "sadness": 2.3, "depressed": 2.5, "overwhelmed": 2.5, "burnout": 2.5,
            "sleep": 1.8, "insomnia": 2.3, "panic": 2.6, "crying": 2.4, "lonely": 2.0,
            "hopeless": 2.6, "counsellor": 2.2, "counselor": 2.2, "therapy": 2.2,
            "emotional": 2.3, "mental": 2.2, "worried": 1.8, "fear": 1.7, "mood": 2.0,
            "exhausted": 1.9, "pressure": 1.6, "overthinking": 2.3,
        },
        "phrases": {
            "mental health": 3.5, "panic attack": 3.5, "cant sleep": 2.8,
            "feeling down": 2.8, "hard to cope": 3.0, "emotional support": 3.2,
        },
    },
    "social_peer_support": {
        "label": "Social and peer support",
        "description": "Loneliness, adjusting to campus life, homesickness, roommate or peer conflicts, belonging.",
        "keywords": {
            "friends": 2.2, "friend": 2.0, "homesick": 2.7, "homesickness": 2.7,
            "lonely": 2.3, "loneliness": 2.5, "isolated": 2.4, "isolation": 2.4,
            "peer": 2.3, "peers": 2.3, "roommate": 2.2, "social": 2.0, "club": 1.6,
            "adjusting": 2.1, "transition": 1.8, "freshman": 1.8, "fresher": 1.9,
            "belong": 2.0, "conflict": 1.8, "relationship": 1.8,
        },
        "phrases": {
            "make friends": 3.0, "dont fit in": 3.0, "feeling isolated": 3.2,
            "peer mentor": 3.2, "new to campus": 2.8,
        },
    },
    "financial_assistance": {
        "label": "Financial assistance",
        "description": "Tuition fee difficulty, scholarships, emergency student aid, stipend or living expense concerns.",
        "keywords": {
            "fee": 2.5, "fees": 2.6, "tuition": 2.8, "scholarship": 2.8, "scholarships": 2.8,
            "financial": 2.7, "money": 2.4, "loan": 2.5, "stipend": 2.4, "aid": 2.1,
            "afford": 2.3, "expense": 2.1, "expenses": 2.1, "rent": 1.7, "bursary": 2.5,
            "dues": 2.4, "payment": 2.0, "parttime": 1.9, "emergency": 1.2,
        },
        "phrases": {
            "financial aid": 3.5, "pay fees": 3.2, "fee waiver": 3.4,
            "education loan": 3.2, "cant afford": 3.0, "tuition fee": 3.3,
        },
    },
    "career_guidance": {
        "label": "Career guidance",
        "description": "Placements, internships, resume review, career clarity, higher studies, interview readiness.",
        "keywords": {
            "career": 2.8, "placement": 2.8, "placements": 2.8, "internship": 2.7,
            "internships": 2.7, "job": 2.4, "jobs": 2.4, "resume": 2.6, "cv": 2.4,
            "interview": 2.5, "interviews": 2.5, "skill": 1.8, "portfolio": 2.1,
            "higher": 1.5, "masters": 2.0, "future": 1.6, "industry": 1.8, "alumni": 1.9,
        },
        "phrases": {
            "career advice": 3.4, "job search": 3.2, "higher studies": 3.0,
            "placement cell": 3.4, "mock interview": 3.0,
        },
    },
    "accommodation_support": {
        "label": "Accommodation support",
        "description": "Hostel allotment, room change, mess/food issues, maintenance, or off-campus housing concerns.",
        "keywords": {
            "hostel": 3.0, "dorm": 2.7, "room": 2.1, "roommate": 2.1, "mess": 2.6,
            "warden": 2.8, "accommodation": 2.9, "housing": 2.7, "allotment": 2.5,
            "maintenance": 2.0, "laundry": 2.0, "curfew": 2.1, "pg": 2.0, "water": 1.5,
        },
        "phrases": {
            "hostel room": 3.5, "room change": 3.4, "hostel warden": 3.4,
            "mess food": 3.0, "off campus": 2.6,
        },
    },
    "health_support": {
        "label": "Health support",
        "description": "Physical illness, medical checkup, fatigue, injury, nutrition, or campus clinic access.",
        "keywords": {
            "sick": 2.5, "fever": 2.8, "illness": 2.7, "doctor": 2.7, "clinic": 2.8,
            "medical": 2.7, "health": 2.3, "pain": 2.3, "headache": 2.4, "migraine": 2.6,
            "injury": 2.6, "medicine": 2.5, "hospital": 2.6, "fatigue": 2.2, "nutrition": 2.2,
            "dizzy": 2.4, "cough": 2.4, "infection": 2.6,
        },
        "phrases": {
            "health centre": 3.4, "medical leave": 3.2, "feeling unwell": 3.0,
            "campus clinic": 3.4, "physical health": 3.0,
        },
    },
    "accessibility_support": {
        "label": "Accessibility support",
        "description": "Learning accommodations, assistive technology, disability support, extra exam time, mobility access.",
        "keywords": {
            "disability": 3.0, "accessibility": 3.0, "accessible": 2.6, "dyslexia": 2.9,
            "adhd": 2.7, "autism": 2.7, "wheelchair": 2.9, "ramp": 2.4, "scribe": 2.9,
            "accommodation": 1.8, "accommodations": 2.6, "assistive": 2.8, "hearing": 2.4,
            "visual": 2.2, "braille": 2.8, "learning": 1.6,
        },
        "phrases": {
            "extra time": 3.2, "exam accommodations": 3.5, "learning disability": 3.5,
            "equal opportunity": 3.2, "assistive tech": 3.2,
        },
    },
    "general_welfare": {
        "label": "General student welfare",
        "description": "Multi-department coordination, leave permissions, campus grievance, or general student guidance.",
        "keywords": {
            "welfare": 2.7, "grievance": 2.5, "leave": 2.0, "certificate": 2.1,
            "bonafide": 2.4, "document": 2.0, "documents": 2.0, "admin": 1.7,
            "coordination": 2.2, "guidance": 1.9, "unsure": 2.0, "confused": 1.8,
            "help": 1.2, "department": 1.5, "policy": 1.8,
        },
        "phrases": {
            "student welfare": 3.4, "dont know where": 2.8, "medical leave": 2.0,
            "general support": 2.8,
        },
    },
    "safety_protection": {
        "label": "Safety and protection",
        "description": "Ragging, bullying, harassment, discrimination, threats, or urgent campus safety complaints.",
        "keywords": {
            "ragging": 3.4, "bully": 2.9, "bullying": 3.0, "harass": 3.0,
            "harassment": 3.2, "threat": 2.9, "threaten": 2.9, "unsafe": 2.8,
            "abuse": 3.0, "discrimination": 2.8, "stalking": 3.0, "assault": 3.2,
            "icc": 2.8, "complaint": 2.0, "blackmail": 3.1, "safety": 2.5,
            "seniors": 1.8, "violence": 3.0,
        },
        "phrases": {
            "anti ragging": 3.6, "sexual harassment": 3.6, "feel unsafe": 3.3,
            "internal complaints": 3.4, "being bullied": 3.3,
        },
    },
}


class TriageEngine:
    """
    Modular AI Triage Engine.
    - Performs local NLP preprocessing, keyword+phrase scoring, confidence estimation,
      multi-category routing, low-confidence human review flagging, and safety escalation.
    - Keeps an optional hook for Hugging Face / external LLM classification when configured.
    """

    VERSION = "mindbridge-local-nlp-v1"

    def __init__(self):
        self.settings = get_settings()

    def classify(
        self,
        text: str,
        preferred_category_hint: Optional[str] = None,
        impact_level: Optional[str] = None,
        university_emergency_info: str = "",
    ) -> Dict[str, Any]:
        safety = evaluate_safety_escalation(text, university_emergency_info)
        prep = preprocess_text(text)
        tokens = prep["tokens"]
        bigrams = prep["bigrams"]
        normalized = prep["normalized"]

        scores: Dict[str, float] = {}
        matched_signals: Dict[str, List[str]] = {}

        for cat_key, cfg in CATEGORY_DEFINITIONS.items():
            score = 0.0
            signals: List[str] = []

            for token in tokens:
                if token in cfg["keywords"]:
                    score += cfg["keywords"][token]
                    signals.append(token)

            for phrase, weight in cfg["phrases"].items():
                if phrase in normalized or phrase in bigrams:
                    score += weight
                    signals.append(phrase)

            if preferred_category_hint and preferred_category_hint == cat_key:
                score += 1.6
                signals.append("student_selected_hint")

            if safety["safety_flag"] and cat_key in ("safety_protection", "emotional_wellbeing"):
                score += 3.5

            scores[cat_key] = score
            matched_signals[cat_key] = list(dict.fromkeys(signals))

        # Optional HuggingFace pipeline hook if explicitly configured and installed locally
        hf_used = False
        if self.settings.AI_PROVIDER == "huggingface":
            hf_scores = self._try_huggingface_zero_shot(text)
            if hf_scores:
                hf_used = True
                for cat_key, hf_val in hf_scores.items():
                    scores[cat_key] = scores.get(cat_key, 0.0) + hf_val * 5.0

        total_score = sum(scores.values())
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        if total_score <= 0.0:
            primary_key = preferred_category_hint if preferred_category_hint in CATEGORY_DEFINITIONS else "general_welfare"
            confidence = 0.35
            recommended = [
                {
                    "category_key": primary_key,
                    "label": CATEGORY_DEFINITIONS[primary_key]["label"],
                    "score": 0.35,
                    "reason": "General routing selected due to brief description; human coordinator review recommended.",
                }
            ]
        else:
            top_key, top_score = ranked[0]
            second_score = ranked[1][1] if len(ranked) > 1 else 0.0
            # Calibrate confidence based on signal strength and separation
            strength = 1.0 - math.exp(-top_score / 4.2)
            margin = (top_score - second_score) / max(top_score, 1.0)
            confidence = round(min(0.96, max(0.30, 0.65 * strength + 0.35 * (0.5 + 0.5 * margin))), 2)
            primary_key = top_key

            recommended = []
            for key, val in ranked[:3]:
                if val > 0 and (key == primary_key or val >= top_score * 0.45):
                    rel = round(min(0.98, val / max(top_score, 1.0)), 2)
                    sigs = matched_signals.get(key, [])[:4]
                    reason = (
                        f"Matched support indicators: {', '.join(sigs)}"
                        if sigs
                        else CATEGORY_DEFINITIONS[key]["description"]
                    )
                    recommended.append(
                        {
                            "category_key": key,
                            "label": CATEGORY_DEFINITIONS[key]["label"],
                            "score": rel,
                            "reason": reason,
                        }
                    )

        needs_human_review = bool(
            safety["safety_flag"]
            or confidence < 0.55
            or (impact_level and impact_level.lower() in {"high", "severe", "unable to manage"})
            or len(recommended) > 1
        )

        clarification_prompt = None
        if confidence < 0.55 and not safety["safety_flag"]:
            clarification_prompt = (
                "Could you share a little more detail about what feels most pressing right now "
                "(for example: academic coursework, emotional stress, hostel/housing, financial fees, or safety)? "
                "A Student Welfare Coordinator can also review your request directly."
            )

        primary_label = CATEGORY_DEFINITIONS[primary_key]["label"]
        if safety["safety_flag"]:
            explanation = (
                "Urgent safety or crisis indicators were detected. Immediate verified human emergency "
                "support options are displayed, and this request is marked for priority welfare attention."
            )
        elif len(recommended) > 1:
            others = ", ".join(r["label"] for r in recommended[1:])
            explanation = (
                f"Your concern aligns primarily with {primary_label} (confidence {int(confidence * 100)}%), "
                f"and may also benefit from {others}."
            )
        else:
            explanation = (
                f"Based on your description, {primary_label} appears to be the most relevant university "
                f"support pathway (confidence {int(confidence * 100)}%)."
            )

        return {
            "primary_category_key": primary_key,
            "primary_category_label": primary_label,
            "recommended_categories": recommended,
            "confidence_score": confidence,
            "needs_human_review": needs_human_review,
            "safety_flag": safety["safety_flag"],
            "safety_guidance": safety["guidance"],
            "emergency_resources": safety["emergency_resources"],
            "explanation": explanation,
            "clarification_prompt": clarification_prompt,
            "engine_version": f"{self.VERSION}+hf" if hf_used else self.VERSION,
        }

    def _try_huggingface_zero_shot(self, text: str) -> Optional[Dict[str, float]]:
        """Optional Hugging Face zero-shot hook when AI_PROVIDER=huggingface and model is cached locally."""
        try:
            from transformers import pipeline  # type: ignore

            labels = [cfg["label"] for cfg in CATEGORY_DEFINITIONS.values()]
            label_to_key = {cfg["label"]: key for key, cfg in CATEGORY_DEFINITIONS.items()}
            clf = pipeline("zero-shot-classification", model=self.settings.HUGGINGFACE_MODEL, local_files_only=True)
            res = clf(text, candidate_labels=labels, multi_label=True)
            return {
                label_to_key[lbl]: float(scr)
                for lbl, scr in zip(res["labels"], res["scores"])
                if lbl in label_to_key
            }
        except Exception:
            return None


triage_engine = TriageEngine()
