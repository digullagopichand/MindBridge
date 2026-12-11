from datetime import timedelta
import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.migrations import run_safe_migrations
from app.models import SupportCategory, SupportProvider, SupportService, User, UserRole
from app.utils.security import utc_now
from seed import seed_database


def _login_raw(client, email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _login(client, email: str, password: str) -> dict:
    resp = _login_raw(client, email, password)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _activate_seeded_staff(client, seed_info: dict) -> dict[str, dict]:
    """
    Log in every one of the 11 department staff accounts.
    For the 9 newly seeded DEMO accounts, verify first-login temporary password
    enforcement and complete the required password change.
    Returns mapping of role -> auth session payload.
    """
    sessions: dict[str, dict] = {}

    # Existing preserved accounts (no forced password change)
    counsellor = _login(client, "counsellor.demo@mindbridge.edu", "DemoStaff123!")
    assert counsellor["user"]["must_change_password"] is False
    assert counsellor["department_id"] is not None
    assert counsellor["provider_id"] is not None
    sessions["COUNSELLOR"] = counsellor

    welfare = _login(client, "welfare.demo@mindbridge.edu", "DemoStaff123!")
    assert welfare["user"]["must_change_password"] is False
    assert welfare["department_id"] is not None
    assert welfare["provider_id"] is not None
    sessions["WELFARE_OFFICER"] = welfare

    creds = seed_info["created_staff_credentials"]
    assert len(creds) == 9
    # Every newly generated temporary password must be unique
    assert len({c["temporary_password"] for c in creds}) == 9

    for idx, cred in enumerate(creds, start=1):
        first_login = _login(client, cred["email"], cred["temporary_password"])
        assert first_login["user"]["role"] == cred["role"]
        assert first_login["user"]["is_demo"] is True
        assert first_login["user"]["must_change_password"] is True
        assert first_login["department_id"] is not None
        assert first_login["provider_id"] is not None

        # Must be blocked from Staff Portal resources until temporary password is changed
        blocked = client.get("/api/referrals", headers=_headers(first_login["access_token"]))
        assert blocked.status_code == 403

        new_pw = f"UpdatedStaff#{idx}2026!"
        changed = client.post(
            "/api/auth/change-password",
            headers=_headers(first_login["access_token"]),
            json={
                "current_password": cred["temporary_password"],
                "new_password": new_pw,
            },
        )
        assert changed.status_code == 200, changed.text
        updated_auth = changed.json()
        assert updated_auth["user"]["must_change_password"] is False

        # Can now access Staff Portal endpoints
        ok = client.get("/api/referrals", headers=_headers(updated_auth["access_token"]))
        assert ok.status_code == 200
        sessions[cred["role"]] = updated_auth

    assert len(sessions) == 11
    return sessions


def test_all_11_staff_roles_login_first_login_password_change_and_no_duplicates(client, test_db, seed_info):
    assert test_db.query(SupportCategory).count() == 11
    assert test_db.query(SupportService).count() == 11

    sessions = _activate_seeded_staff(client, seed_info)
    expected_roles = {
        "COUNSELLOR",
        "ACADEMIC_COORDINATOR",
        "WELFARE_OFFICER",
        "CAREER_ADVISOR",
        "FINANCIAL_ASSISTANCE_OFFICER",
        "HOSTEL_WARDEN",
        "ANTI_RAGGING_OFFICER",
        "COMMITTEE_OFFICER",
        "ACCESSIBILITY_COORDINATOR",
        "HEALTH_CENTRE_STAFF",
        "PEER_SUPPORT_COORDINATOR",
    }
    assert set(sessions.keys()) == expected_roles

    # Idempotency: running seed_database again must not duplicate departments, services, or staff
    second = seed_database(test_db)
    assert second["created_staff_credentials"] == []
    assert test_db.query(SupportCategory).count() == 11
    assert test_db.query(SupportService).count() == 11


def test_department_wise_auto_routing_and_strict_isolation(client, test_db, seed_info):
    sessions = _activate_seeded_staff(client, seed_info)
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")

    # Auto-route using triage keys & explicit service IDs across departments
    routing_cases = [
        {
            "concern": "Need help planning my study schedule and recovering exam backlogs.",
            "expected_role": "ACADEMIC_COORDINATOR",
            "expected_slug": "academic-mentoring",
        },
        {
            "concern": "Looking for internship resume review and placement interview coaching.",
            "expected_role": "CAREER_ADVISOR",
            "expected_slug": "career-guidance",
        },
        {
            "concern": "Urgent trouble paying semester tuition fees and need scholarship aid.",
            "expected_role": "FINANCIAL_ASSISTANCE_OFFICER",
            "expected_slug": "financial-assistance",
        },
        {
            "concern": "Need hostel room change and warden assistance with mess accommodation.",
            "expected_role": "HOSTEL_WARDEN",
            "expected_slug": "hostel-accommodation",
        },
        {
            "concern": "I have dyslexia and need extra exam time and assistive learning accommodations.",
            "expected_role": "ACCESSIBILITY_COORDINATOR",
            "expected_slug": "accessibility-cell",
        },
        {
            "concern": "High fever and migraine, need campus clinic doctor appointment and medical leave.",
            "expected_role": "HEALTH_CENTRE_STAFF",
            "expected_slug": "campus-health-centre",
        },
        {
            "concern": "Feeling homesick as a fresher and looking for a peer buddy to make friends.",
            "expected_role": "PEER_SUPPORT_COORDINATOR",
            "expected_slug": "peer-support-network",
        },
        {
            "concern": "Feeling anxious and overwhelmed with emotional stress and insomnia.",
            "expected_role": "COUNSELLOR",
            "expected_slug": "counselling-mental-wellbeing",
        },
        {
            "concern": "I need bonafide certificate guidance and general student welfare coordination.",
            "expected_role": "WELFARE_OFFICER",
            "expected_slug": "student-welfare",
        },
    ]

    created_referrals = {}
    for case in routing_cases:
        q = client.post(
            "/api/triage/questionnaire",
            headers=_headers(student["access_token"]),
            json={"concern_summary": case["concern"], "privacy_consent": True},
        )
        assert q.status_code == 201, q.text
        req_id = q.json()["support_request"]["id"]

        # Submit referral WITHOUT provider_id -> must auto-route to the matching department staff
        ref = client.post(
            "/api/referrals",
            headers=_headers(student["access_token"]),
            json={"support_request_id": req_id, "consent_granted": True},
        )
        assert ref.status_code == 201, ref.text
        ref_data = ref.json()
        assert ref_data["status"] == "PROVIDER_ASSIGNED"
        assert ref_data["provider_id"] == sessions[case["expected_role"]]["provider_id"]
        assert ref_data["category_id"] == sessions[case["expected_role"]]["department_id"]
        assert ref_data["service_id"] is not None
        created_referrals[case["expected_role"]] = ref_data["id"]

    # Verify strict cross-department isolation: Hostel Warden cannot see Financial Aid or Academic referrals
    hostel_list = client.get(
        "/api/referrals", headers=_headers(sessions["HOSTEL_WARDEN"]["access_token"])
    ).json()
    hostel_ids = {r["id"] for r in hostel_list}
    assert created_referrals["HOSTEL_WARDEN"] in hostel_ids
    assert created_referrals["FINANCIAL_ASSISTANCE_OFFICER"] not in hostel_ids
    assert created_referrals["ACADEMIC_COORDINATOR"] not in hostel_ids

    cross_detail = client.get(
        f"/api/referrals/{created_referrals['FINANCIAL_ASSISTANCE_OFFICER']}",
        headers=_headers(sessions["HOSTEL_WARDEN"]["access_token"]),
    )
    assert cross_detail.status_code == 403

    cross_respond = client.post(
        f"/api/referrals/{created_referrals['CAREER_ADVISOR']}/respond",
        headers=_headers(sessions["HOSTEL_WARDEN"]["access_token"]),
        json={"accept": True},
    )
    assert cross_respond.status_code == 403


def test_anti_ragging_and_icc_strict_separation_and_confidentiality(client, test_db, seed_info):
    sessions = _activate_seeded_staff(client, seed_info)
    student = _login(client, "student2.demo@mindbridge.edu", "DemoStudent123!")

    # 1. Ragging disclosure -> routes to Anti-Ragging Cell ONLY
    q_rag = client.post(
        "/api/triage/questionnaire",
        headers=_headers(student["access_token"]),
        json={
            "concern_summary": "Seniors are doing hostel ragging and intimidation against freshers.",
            "privacy_consent": True,
        },
    ).json()
    ref_rag = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={"support_request_id": q_rag["support_request"]["id"], "consent_granted": True},
    )
    assert ref_rag.status_code == 201, ref_rag.text
    rag_id = ref_rag.json()["id"]
    assert ref_rag.json()["provider_id"] == sessions["ANTI_RAGGING_OFFICER"]["provider_id"]

    # 2. Harassment / ICC disclosure -> routes to Internal Complaints Committee ONLY
    q_icc = client.post(
        "/api/triage/questionnaire",
        headers=_headers(student["access_token"]),
        json={
            "concern_summary": "I want to file an Internal Complaints Committee report for sexual harassment.",
            "privacy_consent": True,
        },
    ).json()
    ref_icc = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={"support_request_id": q_icc["support_request"]["id"], "consent_granted": True},
    )
    assert ref_icc.status_code == 201, ref_icc.text
    icc_id = ref_icc.json()["id"]
    assert ref_icc.json()["provider_id"] == sessions["COMMITTEE_OFFICER"]["provider_id"]

    # Cross-cell access MUST be denied (403) between Anti-Ragging and ICC, and hidden from Welfare Officer
    assert (
        client.get(
            f"/api/referrals/{icc_id}",
            headers=_headers(sessions["ANTI_RAGGING_OFFICER"]["access_token"]),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/referrals/{rag_id}",
            headers=_headers(sessions["COMMITTEE_OFFICER"]["access_token"]),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/referrals/{icc_id}",
            headers=_headers(sessions["WELFARE_OFFICER"]["access_token"]),
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/referrals/{rag_id}",
            headers=_headers(sessions["WELFARE_OFFICER"]["access_token"]),
        ).status_code
        == 403
    )

    # Cross-cell explicit provider_id mismatch must be rejected
    icc_cat = test_db.query(SupportCategory).filter_by(slug="internal-complaints-committee").first()
    mismatch = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={
            "support_request_id": q_icc["support_request"]["id"],
            "category_id": icc_cat.id,
            "provider_id": sessions["ANTI_RAGGING_OFFICER"]["provider_id"],
            "consent_granted": True,
        },
    )
    assert mismatch.status_code == 400


def test_staff_workflow_and_role_permissions_across_departments(client, test_db, seed_info):
    sessions = _activate_seeded_staff(client, seed_info)
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")

    # Hostel Warden full workflow: accept -> book slot -> confirm -> start -> complete session
    hostel_svc = (
        test_db.query(SupportService)
        .join(SupportCategory)
        .filter(SupportCategory.slug == "hostel-accommodation")
        .first()
    )
    q = client.post(
        "/api/triage/questionnaire",
        headers=_headers(student["access_token"]),
        json={"concern_summary": "Hostel room leak and accommodation issue.", "privacy_consent": True},
    ).json()
    ref = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={
            "support_request_id": q["support_request"]["id"],
            "service_id": hostel_svc.id,
            "consent_granted": True,
        },
    ).json()
    ref_id = ref["id"]
    warden_token = sessions["HOSTEL_WARDEN"]["access_token"]
    warden_prov_id = sessions["HOSTEL_WARDEN"]["provider_id"]

    # Non-welfare staff cannot reassign referrals to other staff
    forbidden_assign = client.post(
        f"/api/referrals/{ref_id}/assign",
        headers=_headers(warden_token),
        json={"provider_id": sessions["COUNSELLOR"]["provider_id"]},
    )
    assert forbidden_assign.status_code == 403

    acc = client.post(
        f"/api/referrals/{ref_id}/respond",
        headers=_headers(warden_token),
        json={"accept": True},
    )
    assert acc.status_code == 200
    assert acc.json()["status"] == "ACCEPTED"

    slots = client.get(
        f"/api/directory/providers/{warden_prov_id}/slots",
        headers=_headers(student["access_token"]),
    ).json()
    assert len(slots) > 0

    appt = client.post(
        "/api/appointments/request",
        headers=_headers(student["access_token"]),
        json={"referral_id": ref_id, "availability_slot_id": slots[0]["id"], "mode": "IN_PERSON"},
    ).json()
    assert client.post(f"/api/appointments/{appt['id']}/accept", headers=_headers(warden_token)).status_code == 200

    assert (
        client.post(
            f"/api/referrals/{ref_id}/status",
            headers=_headers(warden_token),
            json={"new_status": "SUPPORT_IN_PROGRESS"},
        ).status_code
        == 200
    )
    sess = client.post(
        f"/api/appointments/{appt['id']}/session",
        headers=_headers(warden_token),
        json={
            "attendance_status": "ATTENDED",
            "support_delivered": True,
            "session_summary_for_student": "Room maintenance scheduled.",
            "confidential_notes": "Warden private inspection note.",
            "recommended_next_step": "CLOSED",
        },
    )
    assert sess.status_code == 201

    # Peer Support Coordinator permission restriction: cannot record confidential clinical notes
    peer_token = sessions["PEER_SUPPORT_COORDINATOR"]["access_token"]
    peer_prov_id = sessions["PEER_SUPPORT_COORDINATOR"]["provider_id"]
    q_peer = client.post(
        "/api/triage/questionnaire",
        headers=_headers(student["access_token"]),
        json={"concern_summary": "Looking for a peer mentor buddy.", "privacy_consent": True},
    ).json()
    ref_peer = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={"support_request_id": q_peer["support_request"]["id"], "consent_granted": True},
    ).json()
    client.post(f"/api/referrals/{ref_peer['id']}/respond", headers=_headers(peer_token), json={"accept": True})
    p_slots = client.get(
        f"/api/directory/providers/{peer_prov_id}/slots",
        headers=_headers(student["access_token"]),
    ).json()
    p_appt = client.post(
        "/api/appointments/request",
        headers=_headers(student["access_token"]),
        json={"referral_id": ref_peer["id"], "availability_slot_id": p_slots[0]["id"], "mode": "ONLINE"},
    ).json()
    client.post(f"/api/appointments/{p_appt['id']}/accept", headers=_headers(peer_token))

    denied_notes = client.post(
        f"/api/appointments/{p_appt['id']}/session",
        headers=_headers(peer_token),
        json={
            "attendance_status": "ATTENDED",
            "support_delivered": True,
            "session_summary_for_student": "Had a friendly peer check-in.",
            "confidential_notes": "Should be rejected for peer role",
            "recommended_next_step": "SUPPORT_COMPLETED",
        },
    )
    assert denied_notes.status_code == 403


def test_admin_staff_crud_deactivate_reset_and_inactive_routing_guard(client, test_db, seed_info):
    sessions = _activate_seeded_staff(client, seed_info)
    admin = _login(client, "admin.demo@mindbridge.edu", "DemoAdmin123!")
    student = _login(client, "student1.demo@mindbridge.edu", "DemoStudent123!")

    career_dept_id = sessions["CAREER_ADVISOR"]["department_id"]

    # 1. Admin creates a new staff account with auto-generated temporary password
    created = client.post(
        "/api/admin/staff",
        headers=_headers(admin["access_token"]),
        json={
            "full_name": "Dr. Priya Career Mentor",
            "email": "priya.career@mindbridge.edu",
            "role": "CAREER_ADVISOR",
            "department_id": career_dept_id,
            "designation": "Senior Placement Advisor",
            "auto_verify": True,
        },
    )
    assert created.status_code == 201, created.text
    c_data = created.json()
    temp_pw = c_data["temporary_password"]
    assert temp_pw and len(temp_pw) >= 12
    assert c_data["must_change_password"] is True
    staff_id = c_data["staff_profile_id"]

    # Temporary password must NOT be exposed in GET /api/admin/staff
    staff_list = client.get("/api/admin/staff", headers=_headers(admin["access_token"])).json()
    priya_row = next(s for s in staff_list if s["staff_profile_id"] == staff_id)
    assert "temporary_password" not in priya_row
    assert "password_hash" not in priya_row

    # 2. Admin edits staff department & role (reassign to Academic Mentoring Cell)
    academic_dept_id = sessions["ACADEMIC_COORDINATOR"]["department_id"]
    edited = client.patch(
        f"/api/admin/staff/{staff_id}",
        headers=_headers(admin["access_token"]),
        json={
            "full_name": "Dr. Priya Academic Lead",
            "role": "ACADEMIC_COORDINATOR",
            "department_id": academic_dept_id,
            "designation": "Lead Academic Coordinator",
        },
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["role"] == "ACADEMIC_COORDINATOR"
    assert edited.json()["department_id"] == academic_dept_id
    assert edited.json()["provider"]["primary_category_id"] == academic_dept_id

    # 3. Admin resets password -> old temp password fails, new temp password logs in and requires change
    reset = client.post(
        f"/api/admin/staff/{staff_id}/reset-password",
        headers=_headers(admin["access_token"]),
        json={},
    )
    assert reset.status_code == 200, reset.text
    new_temp_pw = reset.json()["temporary_password"]
    assert new_temp_pw != temp_pw
    assert _login_raw(client, "priya.career@mindbridge.edu", temp_pw).status_code == 401
    assert _login_raw(client, "priya.career@mindbridge.edu", new_temp_pw).status_code == 200

    # 4. Deactivate the ONLY Hostel Warden -> deactivated user cannot log in AND routing must NOT assign to them
    hostel_staff_row = next(
        s for s in staff_list if s["email"] == "hostel.demo@mindbridge.edu"
    )
    deact = client.post(
        f"/api/admin/staff/{hostel_staff_row['staff_profile_id']}/status",
        headers=_headers(admin["access_token"]),
        json={"is_active": False},
    )
    assert deact.status_code == 200
    assert _login_raw(client, "hostel.demo@mindbridge.edu", "UpdatedStaff#42026!").status_code == 403

    q_hostel = client.post(
        "/api/triage/questionnaire",
        headers=_headers(student["access_token"]),
        json={"concern_summary": "Need hostel room maintenance.", "privacy_consent": True},
    ).json()
    ref_unassigned = client.post(
        "/api/referrals",
        headers=_headers(student["access_token"]),
        json={"support_request_id": q_hostel["support_request"]["id"], "consent_granted": True},
    )
    assert ref_unassigned.status_code == 201
    assert ref_unassigned.json()["provider_id"] is None
    assert ref_unassigned.json()["status"] == "AWAITING_PROVIDER"

    # Reactivate -> login works again
    react = client.post(
        f"/api/admin/staff/{hostel_staff_row['staff_profile_id']}/status",
        headers=_headers(admin["access_token"]),
        json={"is_active": True},
    )
    assert react.status_code == 200
    assert _login_raw(client, "hostel.demo@mindbridge.edu", "UpdatedStaff#42026!").status_code == 200


def test_legacy_sqlite_varchar15_migration_preserves_data_and_supports_long_roles(tmp_path):
    db_file = tmp_path / "legacy_mindbridge.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})

    # Simulate pre-upgrade SQLite schema with VARCHAR(15) on users.role and no must_change_password / department_id
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE universities (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(200) NOT NULL,
                    code VARCHAR(50) NOT NULL UNIQUE,
                    domain VARCHAR(120),
                    country VARCHAR(100) NOT NULL DEFAULT 'India',
                    timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata',
                    emergency_contact_info TEXT NOT NULL DEFAULT '112',
                    data_retention_days INTEGER NOT NULL DEFAULT 365,
                    privacy_policy_text TEXT NOT NULL DEFAULT 'Policy',
                    is_active BOOLEAN NOT NULL DEFAULT 1,
                    is_demo BOOLEAN NOT NULL DEFAULT 1,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY,
                    university_id INTEGER NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(150) NOT NULL,
                    role VARCHAR(15) NOT NULL,
                    is_active BOOLEAN NOT NULL,
                    is_demo BOOLEAN NOT NULL,
                    last_login_at DATETIME,
                    created_at DATETIME NOT NULL,
                    updated_at DATETIME NOT NULL,
                    CONSTRAINT uq_user_university_email UNIQUE (university_id, email),
                    FOREIGN KEY(university_id) REFERENCES universities (id) ON DELETE CASCADE
                )
                """
            )
        )
        now = utc_now().isoformat()
        conn.execute(
            text(
                "INSERT INTO universities (id, name, code, is_active, is_demo, created_at, updated_at) "
                "VALUES (1, 'CMR Technical Campus (DEMO)', 'CMR-DEMO', 1, 1, :now, :now)"
            ),
            {"now": now},
        )
        conn.execute(
            text(
                "INSERT INTO users (id, university_id, email, password_hash, full_name, role, is_active, is_demo, created_at, updated_at) "
                "VALUES (6, 1, 'existing.student@gmail.com', 'hash', 'Existing Student', 'STUDENT', 1, 0, :now, :now)"
            ),
            {"now": now},
        )

    Base.metadata.create_all(bind=engine)
    run_safe_migrations(engine)

    with engine.connect() as conn:
        ddl = conn.execute(
            text("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'")
        ).fetchone()[0]
        assert "VARCHAR(50)" in ddl
        preserved = conn.execute(
            text("SELECT id, email, role, is_demo FROM users WHERE id = 6")
        ).fetchone()
        assert preserved == (6, "existing.student@gmail.com", "STUDENT", 0)

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        info = seed_database(db)
        assert len(info["created_staff_credentials"]) == 9
        fin_user = db.query(User).filter(User.email == "finaid.demo@mindbridge.edu").first()
        assert fin_user is not None
        assert fin_user.role == UserRole.FINANCIAL_ASSISTANCE_OFFICER
    finally:
        db.close()
        engine.dispose()
