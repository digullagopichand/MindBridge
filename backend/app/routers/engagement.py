from datetime import timedelta
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.middleware.auth import enforce_same_university, require_roles
from app.models import (
    Referral,
    RewardTransaction,
    SelfCareCompletion,
    StudentGoal,
    University,
    User,
    UserRole,
    WellbeingCheckIn,
)
from app.schemas.engagement import (
    ActivityCompleteRequest,
    ActivityHistoryItemOut,
    CheckInCreateRequest,
    CheckInOut,
    GoalCreateRequest,
    GoalOut,
    ModuleCompleteRequest,
    RewardTransactionOut,
)
from app.services.reward_service import (
    ACTIVITY_MAP,
    LEARNING_MODULES,
    MODULE_MAP,
    POINT_RULES,
    WELLBEING_ACTIVITIES,
    award_points,
    evaluate_badges,
)
from app.utils.security import utc_now

router = APIRouter(prefix="/api/engagement", tags=["Student Wellbeing & Rewards"])

ALLOWED_MOODS = {"CALM", "BALANCED", "TIRED", "STRESSED", "OVERWHELMED"}


def _today_str() -> str:
    return utc_now().strftime("%Y-%m-%d")


def _week_start_str() -> str:
    now = utc_now()
    monday = now - timedelta(days=now.weekday())
    return monday.strftime("%Y-%m-%d")


@router.get("/summary")
def get_engagement_summary(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    today = _today_str()
    transactions = (
        db.query(RewardTransaction)
        .filter(
            RewardTransaction.university_id == current_user.university_id,
            RewardTransaction.student_user_id == current_user.id,
        )
        .order_by(RewardTransaction.created_at.desc())
        .all()
    )
    total_points = sum(t.points for t in transactions)
    badges = evaluate_badges(transactions)

    checkins = (
        db.query(WellbeingCheckIn)
        .filter(
            WellbeingCheckIn.university_id == current_user.university_id,
            WellbeingCheckIn.student_user_id == current_user.id,
        )
        .order_by(WellbeingCheckIn.created_at.desc())
        .limit(14)
        .all()
    )
    today_checkin = next((c for c in checkins if c.check_in_date == today), None)

    goals = (
        db.query(StudentGoal)
        .filter(
            StudentGoal.university_id == current_user.university_id,
            StudentGoal.student_user_id == current_user.id,
        )
        .order_by(StudentGoal.created_at.desc())
        .all()
    )

    completions = (
        db.query(SelfCareCompletion)
        .filter(
            SelfCareCompletion.university_id == current_user.university_id,
            SelfCareCompletion.student_user_id == current_user.id,
        )
        .order_by(SelfCareCompletion.created_at.desc())
        .limit(30)
        .all()
    )

    referrals = (
        db.query(Referral)
        .filter(
            Referral.university_id == current_user.university_id,
            Referral.student_user_id == current_user.id,
        )
        .order_by(Referral.updated_at.desc())
        .limit(10)
        .all()
    )

    history: List[ActivityHistoryItemOut] = []
    for t in transactions[:15]:
        history.append(
            ActivityHistoryItemOut(
                kind="REWARD",
                title=t.title,
                detail=t.description or t.activity_type.replace("_", " ").title(),
                points_earned=t.points,
                created_at=t.created_at,
            )
        )
    for c in checkins[:7]:
        history.append(
            ActivityHistoryItemOut(
                kind="CHECK_IN",
                title=f"Daily Check-in: {c.mood.title()}",
                detail=f"Energy {c.energy_level}/5 • Stress {c.stress_level}/5",
                points_earned=None,
                created_at=c.created_at,
            )
        )
    for r in referrals[:5]:
        history.append(
            ActivityHistoryItemOut(
                kind="SUPPORT_REQUEST",
                title=f"Support Request #{r.id}",
                detail=f"Status: {r.status.replace('_', ' ').title()}",
                points_earned=None,
                created_at=r.updated_at,
            )
        )
    history.sort(key=lambda item: item.created_at, reverse=True)

    return {
        "total_points": total_points,
        "point_rules": POINT_RULES,
        "recent_transactions": [RewardTransactionOut.model_validate(t) for t in transactions[:5]],
        "transactions": [RewardTransactionOut.model_validate(t) for t in transactions],
        "badges": badges,
        "today_checkin": CheckInOut.model_validate(today_checkin) if today_checkin else None,
        "recent_checkins": [CheckInOut.model_validate(c) for c in checkins],
        "goals": [GoalOut.model_validate(g) for g in goals],
        "recent_completions_count": len(completions),
        "activity_history": [h.model_dump() for h in history[:20]],
    }


@router.get("/check-ins", response_model=List[CheckInOut])
def list_my_checkins(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    return (
        db.query(WellbeingCheckIn)
        .filter(
            WellbeingCheckIn.university_id == current_user.university_id,
            WellbeingCheckIn.student_user_id == current_user.id,
        )
        .order_by(WellbeingCheckIn.created_at.desc())
        .limit(30)
        .all()
    )


@router.get("/check-ins/{checkin_id}", response_model=CheckInOut)
def get_checkin_detail(
    checkin_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    row = db.query(WellbeingCheckIn).filter(WellbeingCheckIn.id == checkin_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Check-in not found")
    enforce_same_university(current_user, row.university_id)
    if row.student_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own wellbeing check-ins",
        )
    return row


@router.post("/check-ins", response_model=CheckInOut, status_code=status.HTTP_201_CREATED)
def submit_daily_checkin(
    payload: CheckInCreateRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    uni = (
        db.query(University)
        .filter(University.id == current_user.university_id, University.is_active == True)
        .first()
    )
    if not uni:
        raise HTTPException(status_code=403, detail="University account is inactive")

    mood_norm = payload.mood.strip().upper()
    if mood_norm not in ALLOWED_MOODS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported mood value. Choose one of: {', '.join(sorted(ALLOWED_MOODS))}",
        )

    today = _today_str()
    existing = (
        db.query(WellbeingCheckIn)
        .filter(
            WellbeingCheckIn.university_id == current_user.university_id,
            WellbeingCheckIn.student_user_id == current_user.id,
            WellbeingCheckIn.check_in_date == today,
        )
        .first()
    )
    if existing:
        enforce_same_university(current_user, existing.university_id)
        existing.mood = mood_norm
        existing.energy_level = payload.energy_level
        existing.stress_level = payload.stress_level
        existing.note = payload.note.strip() if payload.note else None
        db.commit()
        db.refresh(existing)
        return existing

    # Daily check-ins never award points so students are never rewarded for distress disclosures.
    row = WellbeingCheckIn(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        mood=mood_norm,
        energy_level=payload.energy_level,
        stress_level=payload.stress_level,
        note=payload.note.strip() if payload.note else None,
        check_in_date=today,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("/goals", response_model=List[GoalOut])
def list_goals(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    return (
        db.query(StudentGoal)
        .filter(
            StudentGoal.university_id == current_user.university_id,
            StudentGoal.student_user_id == current_user.id,
        )
        .order_by(StudentGoal.created_at.desc())
        .all()
    )


@router.post("/goals", response_model=GoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: GoalCreateRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    active_count = (
        db.query(StudentGoal)
        .filter(
            StudentGoal.university_id == current_user.university_id,
            StudentGoal.student_user_id == current_user.id,
            StudentGoal.status == "ACTIVE",
        )
        .count()
    )
    if active_count >= 10:
        raise HTTPException(
            status_code=400,
            detail="You can keep up to 10 active goals at once. Complete or remove one first.",
        )

    goal = StudentGoal(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        title=payload.title.strip(),
        category=payload.category.strip().upper(),
        target_count=payload.target_count,
        completed_count=0,
        week_start=_week_start_str(),
        status="ACTIVE",
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.post("/goals/{goal_id}/progress")
def log_goal_progress(
    goal_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(StudentGoal)
        .filter(
            StudentGoal.id == goal_id,
            StudentGoal.university_id == current_user.university_id,
            StudentGoal.student_user_id == current_user.id,
        )
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    if goal.status == "COMPLETED":
        return {"goal": GoalOut.model_validate(goal), "points_awarded": 0}

    goal.completed_count = min(goal.target_count, goal.completed_count + 1)
    points_awarded = 0

    if goal.completed_count >= goal.target_count:
        goal.status = "COMPLETED"
        goal.completed_at = utc_now()

        # Limit rewarded goal completions per week to prevent gaming
        weekly_goal_rewards = (
            db.query(RewardTransaction)
            .filter(
                RewardTransaction.student_user_id == current_user.id,
                RewardTransaction.activity_type == "WEEKLY_GOAL_COMPLETED",
                RewardTransaction.description.like(f"%week:{goal.week_start}%"),
            )
            .count()
        )
        if weekly_goal_rewards < 3:
            tx = award_points(
                db,
                university_id=current_user.university_id,
                student_user_id=current_user.id,
                activity_type="WEEKLY_GOAL_COMPLETED",
                title=f"Completed weekly goal: {goal.title}",
                description=f"Verified goal completion (week:{goal.week_start})",
                reference_type="StudentGoal",
                reference_id=goal.id,
                unique_event_key=f"goal:{goal.id}",
            )
            if tx:
                points_awarded = tx.points

    db.commit()
    db.refresh(goal)
    return {"goal": GoalOut.model_validate(goal), "points_awarded": points_awarded}


@router.delete("/goals/{goal_id}")
def delete_goal(
    goal_id: int,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(StudentGoal)
        .filter(
            StudentGoal.id == goal_id,
            StudentGoal.university_id == current_user.university_id,
            StudentGoal.student_user_id == current_user.id,
        )
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    db.delete(goal)
    db.commit()
    return {"message": "Goal removed"}


@router.get("/library")
def get_wellbeing_library(
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    today = _today_str()
    completions = (
        db.query(SelfCareCompletion)
        .filter(
            SelfCareCompletion.university_id == current_user.university_id,
            SelfCareCompletion.student_user_id == current_user.id,
        )
        .all()
    )
    activities_today = {
        c.item_key for c in completions if c.item_kind == "ACTIVITY" and c.completed_date == today
    }
    completed_modules = {c.item_key for c in completions if c.item_kind == "MODULE"}

    activities_out = [
        {**a, "completed_today": a["key"] in activities_today} for a in WELLBEING_ACTIVITIES
    ]
    modules_out: List[Dict[str, Any]] = []
    for m in LEARNING_MODULES:
        modules_out.append(
            {
                "key": m["key"],
                "title": m["title"],
                "category": m["category"],
                "read_minutes": m["read_minutes"],
                "points": m["points"],
                "summary": m["summary"],
                "key_points": m["key_points"],
                "check_question": m["check_question"],
                "check_options": m["check_options"],
                "completed": m["key"] in completed_modules,
            }
        )
    return {"activities": activities_out, "modules": modules_out}


@router.post("/activities/complete")
def complete_wellbeing_activity(
    payload: ActivityCompleteRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    activity = ACTIVITY_MAP.get(payload.activity_key)
    if not activity:
        raise HTTPException(status_code=404, detail="Wellbeing activity not found")
    if payload.duration_seconds < activity["min_duration_seconds"]:
        raise HTTPException(
            status_code=400,
            detail=f"Please spend at least {activity['min_duration_seconds']} seconds on this activity before completing it.",
        )

    today = _today_str()
    completion = SelfCareCompletion(
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        item_kind="ACTIVITY",
        item_key=activity["key"],
        item_title=activity["title"],
        duration_seconds=payload.duration_seconds,
        reflection_note=payload.reflection_note.strip() if payload.reflection_note else None,
        completed_date=today,
    )
    db.add(completion)
    db.flush()

    tx = award_points(
        db,
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        activity_type="WELLBEING_ACTIVITY",
        title=f"Completed activity: {activity['title']}",
        description=f"{activity['category']} • {today}",
        reference_type="SelfCareCompletion",
        reference_id=completion.id,
        unique_event_key=f"activity:{activity['key']}:{today}",
    )
    db.commit()
    return {
        "completed": True,
        "points_awarded": tx.points if tx else 0,
        "already_awarded_today": tx is None,
    }


@router.post("/modules/complete")
def complete_learning_module(
    payload: ModuleCompleteRequest,
    current_user: User = Depends(require_roles(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    module = MODULE_MAP.get(payload.module_key)
    if not module:
        raise HTTPException(status_code=404, detail="Learning module not found")
    if payload.selected_answer_index != module["check_answer_index"]:
        raise HTTPException(
            status_code=400,
            detail="Not quite — review the key takeaways above and try the quick check again.",
        )

    today = _today_str()
    existing = (
        db.query(SelfCareCompletion)
        .filter(
            SelfCareCompletion.university_id == current_user.university_id,
            SelfCareCompletion.student_user_id == current_user.id,
            SelfCareCompletion.item_kind == "MODULE",
            SelfCareCompletion.item_key == module["key"],
        )
        .first()
    )
    if not existing:
        existing = SelfCareCompletion(
            university_id=current_user.university_id,
            student_user_id=current_user.id,
            item_kind="MODULE",
            item_key=module["key"],
            item_title=module["title"],
            duration_seconds=module["read_minutes"] * 60,
            reflection_note=payload.reflection_note.strip() if payload.reflection_note else None,
            completed_date=today,
        )
        db.add(existing)
        db.flush()

    tx = award_points(
        db,
        university_id=current_user.university_id,
        student_user_id=current_user.id,
        activity_type="LEARNING_MODULE",
        title=f"Completed module: {module['title']}",
        description=module["category"],
        reference_type="SelfCareCompletion",
        reference_id=existing.id,
        unique_event_key=f"module:{module['key']}",
    )
    db.commit()
    return {
        "completed": True,
        "points_awarded": tx.points if tx else 0,
        "already_completed": tx is None,
    }
