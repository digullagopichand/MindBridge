from typing import Any, Dict, List, Optional
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models.engagement import RewardTransaction

POINT_RULES: Dict[str, int] = {
    "SESSION_ATTENDED": 50,
    "FOLLOW_UP_COMPLETED": 30,
    "WELLBEING_ACTIVITY": 10,
    "LEARNING_MODULE": 15,
    "WEEKLY_GOAL_COMPLETED": 20,
}

WELLBEING_ACTIVITIES: List[Dict[str, Any]] = [
    {
        "key": "box-breathing",
        "title": "4-4-4-4 Box Breathing",
        "category": "Stress Relief",
        "duration_minutes": 2,
        "min_duration_seconds": 30,
        "points": POINT_RULES["WELLBEING_ACTIVITY"],
        "summary": "Slow, steady breathing to calm your nervous system before exams or meetings.",
        "steps": [
            "Breathe in gently through your nose for 4 seconds.",
            "Hold your breath comfortably for 4 seconds.",
            "Breathe out slowly through your mouth for 4 seconds.",
            "Rest empty for 4 seconds and repeat for 4 rounds.",
        ],
    },
    {
        "key": "grounding-54321",
        "title": "5-4-3-2-1 Grounding Reset",
        "category": "Calm & Focus",
        "duration_minutes": 3,
        "min_duration_seconds": 30,
        "points": POINT_RULES["WELLBEING_ACTIVITY"],
        "summary": "Bring your attention back to the present moment when thoughts feel overwhelming.",
        "steps": [
            "Notice 5 things you can see around you.",
            "Notice 4 things you can physically feel.",
            "Listen for 3 distinct sounds nearby.",
            "Notice 2 scents and 1 thing you appreciate right now.",
        ],
    },
    {
        "key": "study-focus-block",
        "title": "25-Minute Focus Sprint",
        "category": "Study Management",
        "duration_minutes": 25,
        "min_duration_seconds": 60,
        "points": POINT_RULES["WELLBEING_ACTIVITY"],
        "summary": "Work on one small study task with distractions muted, followed by a 5-minute break.",
        "steps": [
            "Pick one clear task (e.g., 1 chapter summary or 3 practice problems).",
            "Silence notifications and set a 25-minute timer.",
            "Pause when the timer ends and stretch or drink water.",
        ],
    },
    {
        "key": "tension-release",
        "title": "Shoulder & Neck Reset",
        "category": "Physical Wellbeing",
        "duration_minutes": 3,
        "min_duration_seconds": 30,
        "points": POINT_RULES["WELLBEING_ACTIVITY"],
        "summary": "Release posture tension built up from long desk and laptop study sessions.",
        "steps": [
            "Roll your shoulders back slowly 5 times.",
            "Gently tilt your ear toward each shoulder for 15 seconds.",
            "Unclench your jaw and take 3 slow exhales.",
        ],
    },
    {
        "key": "evening-wind-down",
        "title": "Screen-Free Wind-Down",
        "category": "Sleep Routine",
        "duration_minutes": 10,
        "min_duration_seconds": 30,
        "points": POINT_RULES["WELLBEING_ACTIVITY"],
        "summary": "Prepare your mind for restful sleep by stepping away from screens before bed.",
        "steps": [
            "Write tomorrow's top 2 priorities on paper so your mind can let go.",
            "Dim bright lights and put your phone on Do Not Disturb.",
            "Take 5 slow breaths or listen to calm audio.",
        ],
    },
]

LEARNING_MODULES: List[Dict[str, Any]] = [
    {
        "key": "exam-stress-toolkit",
        "title": "Managing Exam Stress & Test Anxiety",
        "category": "Stress Management",
        "read_minutes": 4,
        "points": POINT_RULES["LEARNING_MODULE"],
        "summary": "Practical ways to break exam overwhelm into manageable daily steps.",
        "key_points": [
            "Replace all-night cramming with 45-minute spaced review blocks.",
            "Focus on the next single topic instead of the entire syllabus at once.",
            "Use slow exhalations before entering an exam hall to steady heart rate.",
        ],
        "check_question": "Which habit helps reduce exam panic and improve retention most reliably?",
        "check_options": [
            "Studying without breaks for 8 hours straight",
            "Breaking revision into short spaced blocks with brief rest",
            "Skipping sleep the night before the exam",
        ],
        "check_answer_index": 1,
    },
    {
        "key": "breaking-procrastination",
        "title": "Breaking the Procrastination Cycle",
        "category": "Study Management",
        "read_minutes": 4,
        "points": POINT_RULES["LEARNING_MODULE"],
        "summary": "Start hard assignments smoothly using the 5-minute entry rule.",
        "key_points": [
            "Procrastination is often caused by task vagueness or fear of imperfection, not laziness.",
            "Shrink the first step to something taking 5 minutes (e.g., create the document and outline 3 bullets).",
            "Track progress by effort blocks completed, not only finished grades.",
        ],
        "check_question": "What is an effective first step when an assignment feels too big to start?",
        "check_options": [
            "Wait until you feel 100% motivated",
            "Commit to just 5 minutes on a tiny concrete sub-task",
            "Rewrite the whole timetable for the semester",
        ],
        "check_answer_index": 1,
    },
    {
        "key": "sleep-and-energy",
        "title": "Sleep Habits for Focus & Emotional Balance",
        "category": "Self-Care",
        "read_minutes": 3,
        "points": POINT_RULES["LEARNING_MODULE"],
        "summary": "Understand how consistent wake times and wind-down habits protect mood and memory.",
        "key_points": [
            "A consistent wake time anchors your body clock more than a strict bedtime.",
            "Bright phone screens right before sleep delay melatonin release.",
            "Short 15-20 minute afternoon naps beat late-evening caffeine.",
        ],
        "check_question": "Which habit best supports your body clock during busy university weeks?",
        "check_options": [
            "Keeping a steady wake-up time and dimming screens before bed",
            "Drinking strong coffee after 8 PM",
            "Sleeping 4 hours on weekdays and 14 hours on Sunday",
        ],
        "check_answer_index": 0,
    },
    {
        "key": "healthy-boundaries",
        "title": "Healthy Boundaries & Asking for Help Early",
        "category": "Campus Wellbeing",
        "read_minutes": 4,
        "points": POINT_RULES["LEARNING_MODULE"],
        "summary": "Learn when to say no to overload and how to reach campus mentors early.",
        "key_points": [
            "Asking for guidance early prevents small academic or personal hurdles from compounding.",
            "Clear, polite boundaries protect study time and friendships.",
            "MindBridge connects you with academic mentors, counsellors, and welfare staff confidentially.",
        ],
        "check_question": "When is the best time to reach out to a campus mentor or counsellor?",
        "check_options": [
            "Only after things reach an emergency",
            "Early, as soon as you notice ongoing strain or need clarity",
            "Never, unless someone else tells you to",
        ],
        "check_answer_index": 1,
    },
]

ACTIVITY_MAP: Dict[str, Dict[str, Any]] = {a["key"]: a for a in WELLBEING_ACTIVITIES}
MODULE_MAP: Dict[str, Dict[str, Any]] = {m["key"]: m for m in LEARNING_MODULES}


def award_points(
    db: Session,
    *,
    university_id: int,
    student_user_id: int,
    activity_type: str,
    title: str,
    unique_event_key: str,
    description: Optional[str] = None,
    reference_type: Optional[str] = None,
    reference_id: Optional[int] = None,
) -> Optional[RewardTransaction]:
    """
    Award verified positive-engagement points with backend validation and
    database-level duplicate-award prevention.
    """
    points = POINT_RULES.get(activity_type)
    if not points or points <= 0:
        raise ValueError(f"Unsupported reward activity_type: {activity_type}")

    existing = (
        db.query(RewardTransaction)
        .filter(
            RewardTransaction.student_user_id == student_user_id,
            RewardTransaction.unique_event_key == unique_event_key,
        )
        .first()
    )
    if existing:
        return None

    tx = RewardTransaction(
        university_id=university_id,
        student_user_id=student_user_id,
        activity_type=activity_type,
        points=points,
        title=title,
        description=description,
        reference_type=reference_type,
        reference_id=reference_id,
        unique_event_key=unique_event_key,
    )
    try:
        with db.begin_nested():
            db.add(tx)
            db.flush()
    except IntegrityError:
        return None
    return tx


def evaluate_badges(transactions: List[RewardTransaction]) -> List[Dict[str, Any]]:
    """Compute real achievement badges strictly from verified reward transactions."""
    total_points = sum(t.points for t in transactions)
    counts: Dict[str, int] = {}
    for t in transactions:
        counts[t.activity_type] = counts.get(t.activity_type, 0) + 1

    sessions = counts.get("SESSION_ATTENDED", 0)
    followups = counts.get("FOLLOW_UP_COMPLETED", 0)
    activities = counts.get("WELLBEING_ACTIVITY", 0)
    modules = counts.get("LEARNING_MODULE", 0)
    goals = counts.get("WEEKLY_GOAL_COMPLETED", 0)

    badge_specs = [
        {
            "key": "first_step",
            "title": "First Positive Step",
            "description": "Earned your first wellbeing engagement points.",
            "earned": total_points >= 10,
            "progress": f"{min(total_points, 10)}/10 pts",
        },
        {
            "key": "support_seeker",
            "title": "Support Connection",
            "description": "Attended a completed support meeting.",
            "earned": sessions >= 1,
            "progress": f"{min(sessions, 1)}/1 meeting",
        },
        {
            "key": "follow_through",
            "title": "Follow-Through Champion",
            "description": "Completed an agreed follow-up meeting.",
            "earned": followups >= 1,
            "progress": f"{min(followups, 1)}/1 follow-up",
        },
        {
            "key": "self_care_builder",
            "title": "Self-Care Builder",
            "description": "Completed 3 guided wellbeing activities.",
            "earned": activities >= 3,
            "progress": f"{min(activities, 3)}/3 activities",
        },
        {
            "key": "mindful_learner",
            "title": "Steady Learner",
            "description": "Completed 2 self-care learning modules.",
            "earned": modules >= 2,
            "progress": f"{min(modules, 2)}/2 modules",
        },
        {
            "key": "goal_achiever",
            "title": "Goal Achiever",
            "description": "Completed a weekly personal goal.",
            "earned": goals >= 1,
            "progress": f"{min(goals, 1)}/1 goal",
        },
    ]
    return badge_specs
