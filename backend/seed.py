from datetime import timedelta
from sqlalchemy.orm import Session
from app.database import Base, SessionLocal, engine
from app.migrations import run_safe_migrations
from app.models import (
    AppointmentMode,
    ProviderAvailability,
    ProviderSpecialization,
    StaffProfile,
    StaffVerification,
    StudentProfile,
    SupportCategory,
    SupportProvider,
    SupportService,
    University,
    User,
    UserRole,
    VerificationStatus,
)
from app.utils.security import generate_temporary_password, hash_password, utc_now


INITIAL_SAMPLE_CATEGORIES = [
    {
        "name": "Counselling & Mental Wellbeing Cell",
        "slug": "counselling-mental-wellbeing",
        "triage_key": "emotional_wellbeing",
        "description": "Confidential emotional support, stress management, and counselling connections with qualified staff.",
        "contact_email": "counselling.demo@mindbridge.edu",
        "contact_location": "Student Wellbeing Block, Room 102 (DEMO)",
        "is_emergency_capable": True,
        "service_name": "Individual Wellbeing Counselling (DEMO)",
        "service_desc": "1-on-1 confidential sessions for stress, anxiety, sleep, or emotional overwhelm.",
    },
    {
        "name": "Academic Mentoring Cell",
        "slug": "academic-mentoring",
        "triage_key": "academic_support",
        "description": "Guidance for coursework load, exam preparation, attendance recovery, and academic mentoring.",
        "contact_email": "academics.demo@mindbridge.edu",
        "contact_location": "Academic Block A, Mentoring Desk (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Academic Advising & Study Planning (DEMO)",
        "service_desc": "Structured study plans, backlog recovery mentoring, and faculty liaison.",
    },
    {
        "name": "Student Welfare Department",
        "slug": "student-welfare",
        "triage_key": "general_welfare",
        "description": "Central student coordination desk for multi-department support, leave guidance, and welfare routing.",
        "contact_email": "welfare.demo@mindbridge.edu",
        "contact_location": "Main Admin Wing, Ground Floor (DEMO)",
        "is_emergency_capable": True,
        "service_name": "Student Welfare Coordination (DEMO)",
        "service_desc": "Human coordination across campus support offices when you aren't sure where to start.",
    },
    {
        "name": "Career Guidance & Placement Cell",
        "slug": "career-guidance",
        "triage_key": "career_guidance",
        "description": "Internship readiness, resume feedback, interview preparation, and higher-studies guidance.",
        "contact_email": "careers.demo@mindbridge.edu",
        "contact_location": "Training & Placement Wing, 2nd Floor (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Career & Internship Mentoring (DEMO)",
        "service_desc": "Career pathway guidance, resume reviews, and placement preparation.",
    },
    {
        "name": "Financial Assistance Cell",
        "slug": "financial-assistance",
        "triage_key": "financial_assistance",
        "description": "Support for tuition fee instalments, scholarships, emergency student aid, and education loan letters.",
        "contact_email": "finaid.demo@mindbridge.edu",
        "contact_location": "Accounts & Scholarship Desk (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Scholarship & Emergency Fee Support (DEMO)",
        "service_desc": "Confidential guidance on fee waivers, bursaries, and installment plans.",
    },
    {
        "name": "Hostel & Accommodation Office",
        "slug": "hostel-accommodation",
        "triage_key": "accommodation_support",
        "description": "Hostel room allotments, roommate mediation, mess support, and safe off-campus housing guidance.",
        "contact_email": "hostel.demo@mindbridge.edu",
        "contact_location": "Campus Hostel Warden Office (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Residential & Hostel Support (DEMO)",
        "service_desc": "Assistance with campus accommodation requests and living environment issues.",
    },
    {
        "name": "Anti-Ragging Cell",
        "slug": "anti-ragging-cell",
        "triage_key": "safety_protection",
        "description": "Immediate protection, confidential reporting, and action against ragging, bullying, or intimidation.",
        "contact_email": "antiragging.demo@mindbridge.edu",
        "contact_location": "24x7 Campus Safety Desk (DEMO)",
        "is_emergency_capable": True,
        "service_name": "Confidential Safety & Anti-Ragging Response (DEMO)",
        "service_desc": "Urgent intervention and protection for safety, bullying, or ragging disclosures.",
    },
    {
        "name": "Internal Complaints Committee",
        "slug": "internal-complaints-committee",
        "triage_key": "safety_protection",
        "description": "Confidential statutory committee addressing harassment, discrimination, and campus safety complaints.",
        "contact_email": "icc.demo@mindbridge.edu",
        "contact_location": "ICC Confidential Office (DEMO)",
        "is_emergency_capable": True,
        "service_name": "ICC Confidential Support & Redressal (DEMO)",
        "service_desc": "Safe, confidential intake and protection support.",
    },
    {
        "name": "Equal Opportunity & Accessibility Cell",
        "slug": "accessibility-cell",
        "triage_key": "accessibility_support",
        "description": "Learning accommodations, assistive resources, exam scribe coordination, and disability access.",
        "contact_email": "accessibility.demo@mindbridge.edu",
        "contact_location": "Inclusive Support Centre (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Academic Accommodations & Assistive Support (DEMO)",
        "service_desc": "Tailored classroom and exam accommodations for students with disabilities or learning differences.",
    },
    {
        "name": "Campus Health Centre",
        "slug": "campus-health-centre",
        "triage_key": "health_support",
        "description": "Primary medical consultation, illness care, first aid, and medical leave verification.",
        "contact_email": "health.demo@mindbridge.edu",
        "contact_location": "Campus Medical Block (DEMO)",
        "is_emergency_capable": True,
        "service_name": "Primary Campus Medical Care (DEMO)",
        "service_desc": "Consultations with campus medical staff and health referrals.",
    },
    {
        "name": "Peer Support & Mentoring Network",
        "slug": "peer-support-network",
        "triage_key": "social_peer_support",
        "description": "Trained senior student peer mentors helping with campus transition, loneliness, and belonging.",
        "contact_email": "peers.demo@mindbridge.edu",
        "contact_location": "Student Activity Centre (DEMO)",
        "is_emergency_capable": False,
        "service_name": "Peer Buddy & Campus Transition Support (DEMO)",
        "service_desc": "Friendly peer check-ins for homesickness, social connection, and settling in.",
    },
]


def seed_database(db: Session) -> dict:
    uni = db.query(University).filter(University.code == "CMR-DEMO").first()
    if not uni:
        uni = University(
            name="CMR Technical Campus (DEMO)",
            code="CMR-DEMO",
            domain="mindbridge.edu",
            country="India",
            timezone="Asia/Kolkata",
            emergency_contact_info=(
                "Campus 24x7 Security Desk (DEMO): +91-0000-000-112 | "
                "Tele-MANAS Helpline: 14416 | National Emergency: 112"
            ),
            is_active=True,
            is_demo=True,
        )
        db.add(uni)
        db.flush()

    categories_by_slug = {}
    services_by_slug = {}
    for idx, item in enumerate(INITIAL_SAMPLE_CATEGORIES):
        cat = (
            db.query(SupportCategory)
            .filter(SupportCategory.university_id == uni.id, SupportCategory.slug == item["slug"])
            .first()
        )
        if not cat:
            cat = SupportCategory(
                university_id=uni.id,
                name=item["name"],
                slug=item["slug"],
                triage_key=item["triage_key"],
                description=item["description"],
                contact_email=item["contact_email"],
                contact_location=item["contact_location"],
                is_emergency_capable=item["is_emergency_capable"],
                display_order=idx + 1,
                is_active=True,
                is_demo=True,
            )
            db.add(cat)
            db.flush()
        categories_by_slug[item["slug"]] = cat

        svc = (
            db.query(SupportService)
            .filter(
                SupportService.university_id == uni.id,
                SupportService.category_id == cat.id,
                SupportService.name == item["service_name"],
            )
            .first()
        )
        if not svc:
            svc = SupportService(
                university_id=uni.id,
                category_id=cat.id,
                name=item["service_name"],
                description=item["service_desc"],
                eligibility="All enrolled students",
                delivery_modes="IN_PERSON,ONLINE",
                typical_response_hours=12 if item["is_emergency_capable"] else 24,
                fallback_contact=item["contact_email"],
                is_active=True,
                is_demo=True,
            )
            db.add(svc)
            db.flush()
        services_by_slug[item["slug"]] = svc

    def _ensure_user(
        email: str,
        password: str,
        full_name: str,
        role: UserRole,
        must_change_password: bool = False,
    ) -> tuple[User, bool]:
        u = db.query(User).filter(User.university_id == uni.id, User.email == email).first()
        if not u:
            u = User(
                university_id=uni.id,
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role=role,
                is_active=True,
                is_demo=True,
                must_change_password=must_change_password,
            )
            db.add(u)
            db.flush()
            return u, True
        return u, False

    def _ensure_availability_slots(provider: SupportProvider, location_label: str):
        existing_slots = (
            db.query(ProviderAvailability)
            .filter(ProviderAvailability.provider_id == provider.id)
            .count()
        )
        if existing_slots > 0:
            return
        base_day = utc_now().replace(hour=5, minute=0, second=0, microsecond=0) + timedelta(days=1)
        for day_offset in range(5):
            for hour_offset in (0, 2, 5):
                start_t = base_day + timedelta(days=day_offset, hours=hour_offset)
                end_t = start_t + timedelta(minutes=45)
                db.add(
                    ProviderAvailability(
                        provider_id=provider.id,
                        university_id=uni.id,
                        start_time=start_t,
                        end_time=end_t,
                        mode=AppointmentMode.BOTH,
                        location_or_link=location_label,
                        is_booked=False,
                        is_active=True,
                        is_demo=True,
                    )
                )

    student1, _ = _ensure_user(
        "student1.demo@mindbridge.edu",
        "DemoStudent123!",
        "[DEMO] Student One",
        UserRole.STUDENT,
    )
    if not student1.student_profile:
        db.add(
            StudentProfile(
                user_id=student1.id,
                university_id=uni.id,
                student_identifier="DEMO-STU-001",
                department="Computer Science & Engineering",
                year_of_study="3rd Year",
                preferred_contact_mode="ONLINE",
            )
        )

    student2, _ = _ensure_user(
        "student2.demo@mindbridge.edu",
        "DemoStudent123!",
        "[DEMO] Student Two",
        UserRole.STUDENT,
    )
    if not student2.student_profile:
        db.add(
            StudentProfile(
                user_id=student2.id,
                university_id=uni.id,
                student_identifier="DEMO-STU-002",
                department="Electronics & Communication",
                year_of_study="1st Year",
                preferred_contact_mode="IN_PERSON",
            )
        )

    admin_user, _ = _ensure_user(
        "admin.demo@mindbridge.edu",
        "DemoAdmin123!",
        "[DEMO] University Administrator",
        UserRole.ADMIN,
    )
    if not admin_user.staff_profile:
        admin_staff = StaffProfile(
            user_id=admin_user.id,
            university_id=uni.id,
            staff_identifier="DEMO-ADM-01",
            designation="Dean of Student Systems (DEMO)",
            department_name="University Administration",
            verification_status=VerificationStatus.VERIFIED,
            is_demo=True,
        )
        db.add(admin_staff)
        db.flush()
        db.add(
            StaffVerification(
                staff_profile_id=admin_staff.id,
                university_id=uni.id,
                verified_by_user_id=admin_user.id,
                status=VerificationStatus.VERIFIED,
                credential_reference="DEMO-ADMIN-CERT",
                notes="Seeded DEMO administrator",
                reviewed_at=utc_now(),
            )
        )

    welfare_cat = categories_by_slug["student-welfare"]
    welfare_svc = services_by_slug["student-welfare"]
    welfare_user, _ = _ensure_user(
        "welfare.demo@mindbridge.edu",
        "DemoStaff123!",
        "[DEMO] Student Welfare Officer",
        UserRole.WELFARE_OFFICER,
    )
    if not welfare_user.staff_profile:
        w_staff = StaffProfile(
            user_id=welfare_user.id,
            university_id=uni.id,
            staff_identifier="DEMO-WLF-01",
            designation="Student Welfare Coordinator (DEMO)",
            department_id=welfare_cat.id,
            department_name=welfare_cat.name,
            office_location="Main Admin Wing, Room 105 (DEMO)",
            verification_status=VerificationStatus.VERIFIED,
            is_demo=True,
        )
        db.add(w_staff)
        db.flush()
        db.add(
            StaffVerification(
                staff_profile_id=w_staff.id,
                university_id=uni.id,
                verified_by_user_id=admin_user.id,
                status=VerificationStatus.VERIFIED,
                credential_reference="DEMO-WELFARE-CERT",
                notes="Seeded DEMO welfare officer",
                reviewed_at=utc_now(),
            )
        )
    else:
        w_staff = welfare_user.staff_profile
        if not w_staff.department_id:
            w_staff.department_id = welfare_cat.id
            w_staff.department_name = welfare_cat.name

    wellbeing_cat = categories_by_slug["counselling-mental-wellbeing"]
    wellbeing_svc = services_by_slug["counselling-mental-wellbeing"]
    academic_cat = categories_by_slug["academic-mentoring"]

    counsellor_user, _ = _ensure_user(
        "counsellor.demo@mindbridge.edu",
        "DemoStaff123!",
        "[DEMO] Campus Counsellor",
        UserRole.COUNSELLOR,
    )
    if not counsellor_user.staff_profile:
        c_staff = StaffProfile(
            user_id=counsellor_user.id,
            university_id=uni.id,
            staff_identifier="DEMO-CNS-01",
            designation="Wellbeing Counsellor (DEMO Account)",
            department_id=wellbeing_cat.id,
            department_name=wellbeing_cat.name,
            qualification="M.Sc. Counselling Psychology (DEMO)",
            bio="Demonstration counsellor account for evaluating MindBridge referral and appointment workflows.",
            office_location="Wellbeing Block, Room 102 (DEMO)",
            verification_status=VerificationStatus.VERIFIED,
            is_demo=True,
        )
        db.add(c_staff)
        db.flush()
        db.add(
            StaffVerification(
                staff_profile_id=c_staff.id,
                university_id=uni.id,
                verified_by_user_id=admin_user.id,
                status=VerificationStatus.VERIFIED,
                credential_reference="DEMO-COUNSELLOR-REG",
                notes="Seeded DEMO counsellor verification",
                reviewed_at=utc_now(),
            )
        )

        provider = SupportProvider(
            university_id=uni.id,
            staff_profile_id=c_staff.id,
            primary_category_id=wellbeing_cat.id,
            primary_service_id=wellbeing_svc.id,
            display_title="Wellbeing Counsellor (DEMO)",
            languages="English, Hindi, Telugu",
            supported_modes="IN_PERSON,ONLINE",
            is_verified=True,
            is_active=True,
            accepting_referrals=True,
            is_demo=True,
        )
        db.add(provider)
        db.flush()

        db.add(
            ProviderSpecialization(
                provider_id=provider.id,
                university_id=uni.id,
                category_id=wellbeing_cat.id,
                triage_key="emotional_wellbeing",
                specialization_label="Stress, Anxiety & Emotional Wellbeing",
            )
        )
        db.add(
            ProviderSpecialization(
                provider_id=provider.id,
                university_id=uni.id,
                category_id=academic_cat.id,
                triage_key="academic_support",
                specialization_label="Academic Pressure & Exam Stress",
            )
        )

        _ensure_availability_slots(provider, "Wellbeing Block Room 102 / Secure Video Link (DEMO)")
    elif not counsellor_user.staff_profile.department_id:
        counsellor_user.staff_profile.department_id = wellbeing_cat.id
        counsellor_user.staff_profile.department_name = wellbeing_cat.name

    # Ensure Welfare Officer provider is created after Counsellor provider so provider #1 remains Counsellor
    if not w_staff.support_provider:
        w_provider = SupportProvider(
            university_id=uni.id,
            staff_profile_id=w_staff.id,
            primary_category_id=welfare_cat.id,
            primary_service_id=welfare_svc.id,
            display_title="Student Welfare Coordinator (DEMO)",
            languages="English, Hindi, Telugu",
            supported_modes="IN_PERSON,ONLINE",
            is_verified=True,
            is_active=True,
            accepting_referrals=True,
            is_demo=True,
        )
        db.add(w_provider)
        db.flush()
        db.add(
            ProviderSpecialization(
                provider_id=w_provider.id,
                university_id=uni.id,
                category_id=welfare_cat.id,
                triage_key="general_welfare",
                specialization_label="General Student Welfare & Multi-Department Coordination",
            )
        )
        _ensure_availability_slots(w_provider, "Main Admin Wing Room 105 / Secure Video Link (DEMO)")

    # Provision the 9 remaining DEMO department staff accounts with unique temporary passwords
    additional_department_staff = [
        {
            "slug": "academic-mentoring",
            "role": UserRole.ACADEMIC_COORDINATOR,
            "email": "academics.demo@mindbridge.edu",
            "full_name": "[DEMO] Academic Coordinator",
            "staff_identifier": "DEMO-ACD-01",
            "designation": "Academic Mentoring Coordinator (DEMO)",
            "qualification": "M.Tech / Faculty Advisor (DEMO)",
            "office": "Academic Block A, Mentoring Desk (DEMO)",
            "spec_label": "Study Planning, Attendance & Backlog Recovery",
        },
        {
            "slug": "career-guidance",
            "role": UserRole.CAREER_ADVISOR,
            "email": "careers.demo@mindbridge.edu",
            "full_name": "[DEMO] Career Advisor",
            "staff_identifier": "DEMO-CAR-01",
            "designation": "Career Guidance Advisor (DEMO)",
            "qualification": "MBA Placement & Career Coaching (DEMO)",
            "office": "Training & Placement Wing, 2nd Floor (DEMO)",
            "spec_label": "Internships, Placements & Career Readiness",
        },
        {
            "slug": "financial-assistance",
            "role": UserRole.FINANCIAL_ASSISTANCE_OFFICER,
            "email": "finaid.demo@mindbridge.edu",
            "full_name": "[DEMO] Financial Assistance Officer",
            "staff_identifier": "DEMO-FIN-01",
            "designation": "Financial Assistance Officer (DEMO)",
            "qualification": "Student Aid & Scholarship Administration (DEMO)",
            "office": "Accounts & Scholarship Desk (DEMO)",
            "spec_label": "Scholarships, Fee Waivers & Emergency Aid",
        },
        {
            "slug": "hostel-accommodation",
            "role": UserRole.HOSTEL_WARDEN,
            "email": "hostel.demo@mindbridge.edu",
            "full_name": "[DEMO] Hostel Warden",
            "staff_identifier": "DEMO-HST-01",
            "designation": "Campus Hostel Warden (DEMO)",
            "qualification": "Residential Life & Hostel Operations (DEMO)",
            "office": "Campus Hostel Warden Office (DEMO)",
            "spec_label": "Hostel Allotment, Room Mediation & Residential Support",
        },
        {
            "slug": "anti-ragging-cell",
            "role": UserRole.ANTI_RAGGING_OFFICER,
            "email": "antiragging.demo@mindbridge.edu",
            "full_name": "[DEMO] Anti-Ragging Officer",
            "staff_identifier": "DEMO-ARG-01",
            "designation": "Anti-Ragging Cell Officer (DEMO)",
            "qualification": "Campus Safety & Anti-Ragging Compliance (DEMO)",
            "office": "24x7 Campus Safety Desk (DEMO)",
            "spec_label": "Anti-Ragging Protection & Bullying Intervention",
        },
        {
            "slug": "internal-complaints-committee",
            "role": UserRole.COMMITTEE_OFFICER,
            "email": "icc.demo@mindbridge.edu",
            "full_name": "[DEMO] ICC Committee Officer",
            "staff_identifier": "DEMO-ICC-01",
            "designation": "Internal Complaints Committee Officer (DEMO)",
            "qualification": "Statutory PoSH & ICC Redressal Officer (DEMO)",
            "office": "ICC Confidential Office (DEMO)",
            "spec_label": "ICC Harassment & Discrimination Confidential Redressal",
        },
        {
            "slug": "accessibility-cell",
            "role": UserRole.ACCESSIBILITY_COORDINATOR,
            "email": "accessibility.demo@mindbridge.edu",
            "full_name": "[DEMO] Accessibility Coordinator",
            "staff_identifier": "DEMO-ACC-01",
            "designation": "Equal Opportunity & Accessibility Coordinator (DEMO)",
            "qualification": "Inclusive Education & Assistive Support (DEMO)",
            "office": "Inclusive Support Centre (DEMO)",
            "spec_label": "Exam Accommodations & Assistive Technology",
        },
        {
            "slug": "campus-health-centre",
            "role": UserRole.HEALTH_CENTRE_STAFF,
            "email": "health.demo@mindbridge.edu",
            "full_name": "[DEMO] Campus Health Officer",
            "staff_identifier": "DEMO-HLT-01",
            "designation": "Campus Health Centre Medical Officer (DEMO)",
            "qualification": "MBBS Campus Primary Care (DEMO)",
            "office": "Campus Medical Block (DEMO)",
            "spec_label": "Primary Medical Care & Health Leave Support",
        },
        {
            "slug": "peer-support-network",
            "role": UserRole.PEER_SUPPORT_COORDINATOR,
            "email": "peers.demo@mindbridge.edu",
            "full_name": "[DEMO] Peer Support Coordinator",
            "staff_identifier": "DEMO-PER-01",
            "designation": "Peer Support Network Coordinator (DEMO)",
            "qualification": "Certified Senior Peer Mentor Lead (DEMO)",
            "office": "Student Activity Centre (DEMO)",
            "spec_label": "Peer Buddy Check-Ins & Campus Transition",
        },
    ]

    created_staff_credentials = []
    for cfg in additional_department_staff:
        dept_cat = categories_by_slug[cfg["slug"]]
        dept_svc = services_by_slug[cfg["slug"]]
        temp_pw = generate_temporary_password()
        staff_user, was_created = _ensure_user(
            cfg["email"],
            temp_pw,
            cfg["full_name"],
            cfg["role"],
            must_change_password=True,
        )
        if was_created:
            created_staff_credentials.append(
                {
                    "department": dept_cat.name,
                    "role": cfg["role"].value,
                    "email": cfg["email"],
                    "temporary_password": temp_pw,
                    "is_demo": True,
                }
            )
        if not staff_user.staff_profile:
            sp = StaffProfile(
                user_id=staff_user.id,
                university_id=uni.id,
                staff_identifier=cfg["staff_identifier"],
                designation=cfg["designation"],
                department_id=dept_cat.id,
                department_name=dept_cat.name,
                qualification=cfg["qualification"],
                bio=f"DEMO account for {dept_cat.name} staff workflow evaluation.",
                office_location=cfg["office"],
                verification_status=VerificationStatus.VERIFIED,
                is_demo=True,
            )
            db.add(sp)
            db.flush()
            db.add(
                StaffVerification(
                    staff_profile_id=sp.id,
                    university_id=uni.id,
                    verified_by_user_id=admin_user.id,
                    status=VerificationStatus.VERIFIED,
                    credential_reference=f"{cfg['staff_identifier']}-CERT",
                    notes=f"Seeded DEMO staff verification for {dept_cat.name}",
                    reviewed_at=utc_now(),
                )
            )
        else:
            sp = staff_user.staff_profile
            if not sp.department_id:
                sp.department_id = dept_cat.id
                sp.department_name = dept_cat.name

        if not sp.support_provider:
            prov = SupportProvider(
                university_id=uni.id,
                staff_profile_id=sp.id,
                primary_category_id=dept_cat.id,
                primary_service_id=dept_svc.id,
                display_title=cfg["designation"],
                languages="English, Hindi",
                supported_modes="IN_PERSON,ONLINE",
                is_verified=True,
                is_active=True,
                accepting_referrals=True,
                is_demo=True,
            )
            db.add(prov)
            db.flush()
            db.add(
                ProviderSpecialization(
                    provider_id=prov.id,
                    university_id=uni.id,
                    category_id=dept_cat.id,
                    triage_key=dept_cat.triage_key,
                    specialization_label=cfg["spec_label"],
                )
            )
            _ensure_availability_slots(prov, f"{cfg['office']} / Secure Video Link")

    db.commit()
    return {
        "university_id": uni.id,
        "university_code": uni.code,
        "created_staff_credentials": created_staff_credentials,
    }


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    run_safe_migrations(engine)
    db = SessionLocal()
    try:
        info = seed_database(db)
        print(f"Seeded MindBridge DEMO database successfully: university={info['university_code']}")
        for cred in info["created_staff_credentials"]:
            print(
                f"CREATED DEMO STAFF | {cred['department']} | {cred['role']} | {cred['email']} | TEMP_PW={cred['temporary_password']}"
            )
    finally:
        db.close()
