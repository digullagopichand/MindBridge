from datetime import timedelta
from app.models import (
    StaffProfile,
    SupportCategory,
    SupportProvider,
    University,
    User,
    UserRole,
    VerificationStatus,
)
from app.utils.security import hash_password, utc_now


def _login(client, email: str, password: str, university_code: str | None = None):
    payload = {"email": email, "password": password}
    if university_code:
        payload["university_code"] = university_code
    resp = client.post("/api/auth/login", json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _auth_header(token: str):
    return {"Authorization": f"Bearer {token}"}


def test_01_student_registration_and_login(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "university_code": "CMR-DEMO",
            "email": "new.student@mindbridge.edu",
            "password": "StrongPassword123!",
            "full_name": "New Student",
            "department": "CSE",
            "year_of_study": "2nd Year",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["role"] == "STUDENT"
    assert "access_token" in data

    login = _login(client, "new.student@mindbridge.edu", "StrongPassword123!", "CMR-DEMO")
    assert login["user"]["email"] == "new.student@mindbridge.edu"


def test_02_staff_login_and_03_unauthorized_access_prevention(client):
    counsellor = _login(client, "counsellor.demo@mindbridge.edu", "DemoStaff123!")
    assert counsellor["user"]["role"] == "COUNSELLOR"
    assert counsellor["provider_id"] is not None

    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")
    # Student cannot access admin analytics or staff verification
    r1 = client.get("/api/admin/analytics", headers=_auth_header(student["access_token"]))
    assert r1.status_code == 403
    r2 = client.get("/api/referrals", headers={})
    assert r2.status_code == 401


def test_04_to_14_full_end_to_end_wellbeing_journey(client, test_db):
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")
    counsellor = _login(client, "counsellor.demo@mindbridge.edu", "DemoStaff123!")
    welfare = _login(client, "welfare.demo@mindbridge.edu", "DemoStaff123!")
    admin = _login(client, "admin.demo@mindbridge.edu", "DemoAdmin123!")

    # 5. AI classification & 4. Questionnaire submission
    q_resp = client.post(
        "/api/triage/questionnaire",
        headers=_auth_header(student["access_token"]),
        json={
            "concern_summary": "I am experiencing severe exam stress, anxiety, and trouble sleeping before finals.",
            "impact_level": "HIGH",
            "preferred_mode": "ONLINE",
            "privacy_consent": True,
        },
    )
    assert q_resp.status_code == 201, q_resp.text
    q_data = q_resp.json()
    assert q_data["triage"]["primary_category_key"] in {"emotional_wellbeing", "academic_support"}
    assert q_data["triage"]["confidence_score"] > 0.4
    req_id = q_data["support_request"]["id"]

    # 6. Provider search
    provs = client.get(
        "/api/directory/providers",
        headers=_auth_header(student["access_token"]),
    )
    assert provs.status_code == 200
    assert len(provs.json()) >= 1
    provider_id = provs.json()[0]["id"]

    # Consent must be required to share referral
    no_consent = client.post(
        "/api/referrals",
        headers=_auth_header(student["access_token"]),
        json={
            "support_request_id": req_id,
            "provider_id": provider_id,
            "consent_granted": False,
        },
    )
    assert no_consent.status_code == 400

    # 8. Referral submission & assignment
    ref_resp = client.post(
        "/api/referrals",
        headers=_auth_header(student["access_token"]),
        json={
            "support_request_id": req_id,
            "provider_id": provider_id,
            "consent_granted": True,
        },
    )
    assert ref_resp.status_code == 201, ref_resp.text
    referral = ref_resp.json()
    referral_id = referral["id"]
    assert referral["status"] == "PROVIDER_ASSIGNED"
    assert len(referral["history"]) >= 3

    # 9. Provider acceptance
    acc_resp = client.post(
        f"/api/referrals/{referral_id}/respond",
        headers=_auth_header(counsellor["access_token"]),
        json={"accept": True, "student_visible_update": "I will be glad to meet with you."},
    )
    assert acc_resp.status_code == 200, acc_resp.text
    assert acc_resp.json()["status"] == "ACCEPTED"

    # 10. Appointment booking from available slots
    slots_resp = client.get(
        f"/api/directory/providers/{provider_id}/slots",
        headers=_auth_header(student["access_token"]),
    )
    assert slots_resp.status_code == 200
    slot_id = slots_resp.json()[0]["id"]

    appt_req = client.post(
        "/api/appointments/request",
        headers=_auth_header(student["access_token"]),
        json={"referral_id": referral_id, "availability_slot_id": slot_id, "mode": "ONLINE"},
    )
    assert appt_req.status_code == 201, appt_req.text
    appt_id = appt_req.json()["id"]
    assert appt_req.json()["status"] == "REQUESTED"

    # 11. Double-booking prevention on the same slot by Student 2
    student2 = _login(client, "student2.demo@mindbridge.edu", "DemoStudent123!")
    q2 = client.post(
        "/api/triage/questionnaire",
        headers=_auth_header(student2["access_token"]),
        json={
            "concern_summary": "Feeling overwhelmed with academic pressure.",
            "privacy_consent": True,
        },
    ).json()
    ref2 = client.post(
        "/api/referrals",
        headers=_auth_header(student2["access_token"]),
        json={
            "support_request_id": q2["support_request"]["id"],
            "provider_id": provider_id,
            "consent_granted": True,
        },
    ).json()
    double_book = client.post(
        "/api/appointments/request",
        headers=_auth_header(student2["access_token"]),
        json={"referral_id": ref2["id"], "availability_slot_id": slot_id, "mode": "ONLINE"},
    )
    assert double_book.status_code == 409

    # Provider accepts appointment -> confirmed & APPOINTMENT_SCHEDULED
    appt_acc = client.post(
        f"/api/appointments/{appt_id}/accept",
        headers=_auth_header(counsellor["access_token"]),
    )
    assert appt_acc.status_code == 200
    assert appt_acc.json()["status"] == "CONFIRMED"

    # 12. Referral timeline updated
    timeline = client.get(
        f"/api/referrals/{referral_id}",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert timeline["status"] == "APPOINTMENT_SCHEDULED"
    assert any(h["new_status"] == "APPOINTMENT_SCHEDULED" for h in timeline["history"])

    # 13. Session completion with confidential notes
    sess_resp = client.post(
        f"/api/appointments/{appt_id}/session",
        headers=_auth_header(counsellor["access_token"]),
        json={
            "attendance_status": "ATTENDED",
            "support_delivered": True,
            "session_summary_for_student": "Discussed sleep hygiene and exam coping plan.",
            "confidential_notes": "STRICTLY CONFIDENTIAL CLINICAL NOTE: student reported panic episodes.",
            "recommended_next_step": "FOLLOW_UP_REQUIRED",
        },
    )
    assert sess_resp.status_code == 201, sess_resp.text

    # 16. Privacy check: Student and Welfare Officer MUST NOT see confidential_notes, Counsellor DOES
    stu_view = client.get(
        f"/api/referrals/{referral_id}",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert stu_view["sessions"][0]["confidential_notes"] is None
    assert stu_view["sessions"][0]["session_summary_for_student"] is not None

    welfare_view = client.get(
        f"/api/referrals/{referral_id}",
        headers=_auth_header(welfare["access_token"]),
    ).json()
    assert welfare_view["sessions"][0]["confidential_notes"] is None

    counsellor_view = client.get(
        f"/api/referrals/{referral_id}",
        headers=_auth_header(counsellor["access_token"]),
    ).json()
    assert "STRICTLY CONFIDENTIAL CLINICAL NOTE" in counsellor_view["sessions"][0]["confidential_notes"]

    # 14. Follow-up creation
    fu_resp = client.post(
        "/api/appointments/follow-ups",
        headers=_auth_header(student["access_token"]),
        json={"referral_id": referral_id, "reason": "Check-in next week after midterms"},
    )
    assert fu_resp.status_code == 201

    # Analytics reflects live DB records
    analytics = client.get(
        "/api/admin/analytics",
        headers=_auth_header(admin["access_token"]),
    ).json()
    assert analytics["total_submitted_requests"] >= 2
    assert analytics["completed_support_connections"] >= 1
    assert analytics["confirmed_appointments"] >= 1


def test_07_provider_verification_restrictions(client, test_db):
    admin = _login(client, "admin.demo@mindbridge.edu", "DemoAdmin123!")
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")

    # Admin creates an unverified counsellor
    created = client.post(
        "/api/admin/staff",
        headers=_auth_header(admin["access_token"]),
        json={
            "email": "pending.counsellor@mindbridge.edu",
            "password": "PendingPassword123!",
            "full_name": "Pending Counsellor",
            "role": "COUNSELLOR",
            "designation": "Trainee Counsellor",
            "auto_verify": False,
        },
    )
    assert created.status_code == 201, created.text
    pending_provider_id = created.json()["provider"]["id"]
    staff_profile_id = created.json()["staff_profile_id"]

    # Must NOT appear in public/student verified directory
    directory = client.get(
        "/api/directory/providers",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert all(p["id"] != pending_provider_id for p in directory)

    # Student cannot submit referral to unverified provider
    q = client.post(
        "/api/triage/questionnaire",
        headers=_auth_header(student["access_token"]),
        json={"concern_summary": "Need counselling support", "privacy_consent": True},
    ).json()
    ref = client.post(
        "/api/referrals",
        headers=_auth_header(student["access_token"]),
        json={
            "support_request_id": q["support_request"]["id"],
            "provider_id": pending_provider_id,
            "consent_granted": True,
        },
    )
    assert ref.status_code == 400

    # Admin verifies the staff member -> now appears in directory
    ver = client.post(
        f"/api/admin/staff/{staff_profile_id}/verify",
        headers=_auth_header(admin["access_token"]),
        json={"status": "VERIFIED", "credential_reference": "REG-9988"},
    )
    assert ver.status_code == 200
    directory_after = client.get(
        "/api/directory/providers",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert any(p["id"] == pending_provider_id for p in directory_after)


def test_15_cross_university_data_isolation(client, test_db):
    # Create a second university and a student inside it
    uni2 = University(name="Other University", code="OTHER-UNI", is_active=True, is_demo=False)
    test_db.add(uni2)
    test_db.flush()
    other_student = User(
        university_id=uni2.id,
        email="other@otheruni.edu",
        password_hash=hash_password("OtherPass123!"),
        full_name="Other Student",
        role=UserRole.STUDENT,
        is_active=True,
        is_demo=False,
    )
    test_db.add(other_student)
    test_db.commit()

    # Demo student creates a support request and referral in CMR-DEMO
    demo_student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!", "CMR-DEMO")
    q = client.post(
        "/api/triage/questionnaire",
        headers=_auth_header(demo_student["access_token"]),
        json={"concern_summary": "Financial fee trouble", "privacy_consent": True},
    ).json()
    ref = client.post(
        "/api/referrals",
        headers=_auth_header(demo_student["access_token"]),
        json={"support_request_id": q["support_request"]["id"], "consent_granted": True},
    ).json()

    # Other university student logs in -> cannot see CMR-DEMO referral or directory
    other_login = _login(client, "other@otheruni.edu", "OtherPass123!", "OTHER-UNI")
    cross_get = client.get(
        f"/api/referrals/{ref['id']}",
        headers=_auth_header(other_login["access_token"]),
    )
    assert cross_get.status_code == 403

    cross_list = client.get(
        "/api/referrals",
        headers=_auth_header(other_login["access_token"]),
    ).json()
    assert len(cross_list) == 0


def test_chatbot_and_safety_escalation(client):
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")
    sess = client.post(
        "/api/triage/chatbot/sessions",
        headers=_auth_header(student["access_token"]),
    ).json()
    sid = sess["id"]

    msg1 = client.post(
        f"/api/triage/chatbot/sessions/{sid}/message",
        headers=_auth_header(student["access_token"]),
        json={"message": "I'm struggling to manage academic pressure and I don't know whom to approach."},
    )
    assert msg1.status_code == 200
    assert "counsellor" in msg1.json()["session"]["messages"][-1]["content"].lower()

    # Safety escalation pathway
    msg_urgent = client.post(
        f"/api/triage/chatbot/sessions/{sid}/message",
        headers=_auth_header(student["access_token"]),
        json={"message": "I feel like I might hurt myself tonight."},
    )
    assert msg_urgent.status_code == 200
    assert msg_urgent.json()["triage"]["safety_flag"] is True
    assert len(msg_urgent.json()["triage"]["emergency_resources"]) >= 2


def test_reward_points_verified_engagement_and_duplicate_prevention(client):
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")
    counsellor = _login(client, "counsellor.demo@mindbridge.edu", "DemoStaff123!")

    # 1. Sensitive disclosure / questionnaire / check-in must award 0 points
    q_resp = client.post(
        "/api/triage/questionnaire",
        headers=_auth_header(student["access_token"]),
        json={
            "concern_summary": "Feeling stressed about upcoming semester exams.",
            "impact_level": "HIGH",
            "privacy_consent": True,
        },
    )
    assert q_resp.status_code == 201

    checkin_resp = client.post(
        "/api/engagement/check-ins",
        headers=_auth_header(student["access_token"]),
        json={"mood": "STRESSED", "energy_level": 2, "stress_level": 5, "note": "Exam week"},
    )
    assert checkin_resp.status_code == 201

    summary0 = client.get(
        "/api/engagement/summary",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert summary0["total_points"] == 0

    # 2. Wellbeing activity: reject too-short duration, award +10 once per day
    short_act = client.post(
        "/api/engagement/activities/complete",
        headers=_auth_header(student["access_token"]),
        json={"activity_key": "box-breathing", "duration_seconds": 5},
    )
    assert short_act.status_code == 400

    ok_act = client.post(
        "/api/engagement/activities/complete",
        headers=_auth_header(student["access_token"]),
        json={"activity_key": "box-breathing", "duration_seconds": 45},
    )
    assert ok_act.status_code == 200
    assert ok_act.json()["points_awarded"] == 10

    dup_act = client.post(
        "/api/engagement/activities/complete",
        headers=_auth_header(student["access_token"]),
        json={"activity_key": "box-breathing", "duration_seconds": 45},
    )
    assert dup_act.status_code == 200
    assert dup_act.json()["points_awarded"] == 0
    assert dup_act.json()["already_awarded_today"] is True

    # 3. Learning module: reject wrong check answer, award +15 once
    wrong_mod = client.post(
        "/api/engagement/modules/complete",
        headers=_auth_header(student["access_token"]),
        json={"module_key": "exam-stress-toolkit", "selected_answer_index": 0},
    )
    assert wrong_mod.status_code == 400

    ok_mod = client.post(
        "/api/engagement/modules/complete",
        headers=_auth_header(student["access_token"]),
        json={"module_key": "exam-stress-toolkit", "selected_answer_index": 1},
    )
    assert ok_mod.status_code == 200
    assert ok_mod.json()["points_awarded"] == 15

    dup_mod = client.post(
        "/api/engagement/modules/complete",
        headers=_auth_header(student["access_token"]),
        json={"module_key": "exam-stress-toolkit", "selected_answer_index": 1},
    )
    assert dup_mod.status_code == 200
    assert dup_mod.json()["points_awarded"] == 0

    # 4. Personal weekly goal: award +20 only on target completion, no duplicates
    goal = client.post(
        "/api/engagement/goals",
        headers=_auth_header(student["access_token"]),
        json={"title": "Review DSA notes", "category": "STUDY", "target_count": 2},
    ).json()
    p1 = client.post(
        f"/api/engagement/goals/{goal['id']}/progress",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert p1["points_awarded"] == 0

    p2 = client.post(
        f"/api/engagement/goals/{goal['id']}/progress",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert p2["goal"]["status"] == "COMPLETED"
    assert p2["points_awarded"] == 20

    p3 = client.post(
        f"/api/engagement/goals/{goal['id']}/progress",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert p3["points_awarded"] == 0

    # 5. Completed support session (+50) & follow-up meeting (+30) via counsellor workflow
    provs = client.get("/api/directory/providers", headers=_auth_header(student["access_token"])).json()
    provider_id = provs[0]["id"]
    ref = client.post(
        "/api/referrals",
        headers=_auth_header(student["access_token"]),
        json={
            "support_request_id": q_resp.json()["support_request"]["id"],
            "provider_id": provider_id,
            "consent_granted": True,
        },
    ).json()
    client.post(
        f"/api/referrals/{ref['id']}/respond",
        headers=_auth_header(counsellor["access_token"]),
        json={"accept": True},
    )
    slots = client.get(
        f"/api/directory/providers/{provider_id}/slots",
        headers=_auth_header(student["access_token"]),
    ).json()
    appt = client.post(
        "/api/appointments/request",
        headers=_auth_header(student["access_token"]),
        json={"referral_id": ref["id"], "availability_slot_id": slots[0]["id"], "mode": "ONLINE"},
    ).json()
    client.post(
        f"/api/appointments/{appt['id']}/accept",
        headers=_auth_header(counsellor["access_token"]),
    )
    sess = client.post(
        f"/api/appointments/{appt['id']}/session",
        headers=_auth_header(counsellor["access_token"]),
        json={
            "attendance_status": "ATTENDED",
            "support_delivered": True,
            "session_summary_for_student": "Created study pacing plan.",
            "confidential_notes": "Private clinical observation.",
            "recommended_next_step": "FOLLOW_UP_REQUIRED",
        },
    )
    assert sess.status_code == 201

    # Complete the recommended follow-up
    fus = client.get("/api/appointments/follow-ups", headers=_auth_header(counsellor["access_token"])).json()
    assert len(fus) >= 1
    fu_id = fus[0]["id"]
    fu_done = client.post(
        f"/api/appointments/follow-ups/{fu_id}/complete",
        headers=_auth_header(counsellor["access_token"]),
    )
    assert fu_done.status_code == 200
    assert fu_done.json()["status"] == "COMPLETED"

    # Repeat follow-up complete -> must not award duplicate points
    fu_dup = client.post(
        f"/api/appointments/follow-ups/{fu_id}/complete",
        headers=_auth_header(counsellor["access_token"]),
    )
    assert fu_dup.status_code == 200

    # Total expected: 10 (activity) + 15 (module) + 20 (goal) + 50 (session) + 30 (follow-up) = 125
    summary_final = client.get(
        "/api/engagement/summary",
        headers=_auth_header(student["access_token"]),
    ).json()
    assert summary_final["total_points"] == 125
    earned_badges = {b["key"] for b in summary_final["badges"] if b["earned"]}
    assert {"first_step", "support_seeker", "follow_through", "goal_achiever"}.issubset(earned_badges)

    # Role protection: counsellor cannot call student engagement endpoint
    forbidden = client.get("/api/engagement/summary", headers=_auth_header(counsellor["access_token"]))
    assert forbidden.status_code == 403


def test_wellbeing_checkin_authorization_and_privacy(client, test_db):
    student1 = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")
    student2 = _login(client, "student2.demo@mindbridge.edu", "DemoStudent123!")
    counsellor = _login(client, "counsellor.demo@mindbridge.edu", "DemoStaff123!")
    welfare = _login(client, "welfare.demo@mindbridge.edu", "DemoStaff123!")
    admin = _login(client, "admin.demo@mindbridge.edu", "DemoAdmin123!")

    # 3. Unauthenticated users receive 401
    unauth_post = client.post(
        "/api/engagement/check-ins",
        json={"mood": "BALANCED", "energy_level": 3, "stress_level": 2},
    )
    assert unauth_post.status_code == 401
    unauth_get = client.get("/api/engagement/check-ins")
    assert unauth_get.status_code == 401

    # 4. Unauthorized roles receive 403
    for staff in (counsellor, welfare, admin):
        staff_post = client.post(
            "/api/engagement/check-ins",
            headers=_auth_header(staff["access_token"]),
            json={"mood": "CALM", "energy_level": 4, "stress_level": 1},
        )
        assert staff_post.status_code == 403
        staff_get = client.get(
            "/api/engagement/check-ins",
            headers=_auth_header(staff["access_token"]),
        )
        assert staff_get.status_code == 403

    # 1. Authenticated student can submit a wellbeing check-in
    create_resp = client.post(
        "/api/engagement/check-ins",
        headers=_auth_header(student1["access_token"]),
        json={"mood": "OVERWHELMED", "energy_level": 2, "stress_level": 5, "note": "Finals week"},
    )
    assert create_resp.status_code == 201, create_resp.text
    checkin = create_resp.json()
    assert checkin["mood"] == "OVERWHELMED"
    assert checkin["energy_level"] == 2
    assert checkin["stress_level"] == 5

    # Invalid mood or out-of-range values return useful 400/422 validation errors
    bad_mood = client.post(
        "/api/engagement/check-ins",
        headers=_auth_header(student1["access_token"]),
        json={"mood": "INVALID_MOOD", "energy_level": 3, "stress_level": 3},
    )
    assert bad_mood.status_code == 400
    bad_range = client.post(
        "/api/engagement/check-ins",
        headers=_auth_header(student1["access_token"]),
        json={"mood": "CALM", "energy_level": 9, "stress_level": 2},
    )
    assert bad_range.status_code == 422

    # 2. Student can view their own check-in history
    list_s1 = client.get(
        "/api/engagement/check-ins",
        headers=_auth_header(student1["access_token"]),
    )
    assert list_s1.status_code == 200
    assert len(list_s1.json()) == 1
    assert list_s1.json()[0]["id"] == checkin["id"]

    # 5. Another student cannot see or access student1's check-in
    list_s2 = client.get(
        "/api/engagement/check-ins",
        headers=_auth_header(student2["access_token"]),
    )
    assert list_s2.status_code == 200
    assert len(list_s2.json()) == 0

    cross_detail = client.get(
        f"/api/engagement/check-ins/{checkin['id']}",
        headers=_auth_header(student2["access_token"]),
    )
    assert cross_detail.status_code == 403

    # 6. Check-ins award zero reward points regardless of mood/distress
    summary = client.get(
        "/api/engagement/summary",
        headers=_auth_header(student1["access_token"]),
    ).json()
    assert summary["total_points"] == 0
    assert len(summary["transactions"]) == 0
    assert summary["today_checkin"]["id"] == checkin["id"]
