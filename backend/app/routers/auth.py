from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.middleware.auth import get_current_user
from app.models import StaffProfile, StudentProfile, SupportProvider, University, User, UserRole
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    RegisterStudentRequest,
    UniversityPublicOut,
    UserOut,
)
from app.services.audit_service import record_audit_log
from app.services.rbac_service import get_role_permissions
from app.utils.security import create_access_token, hash_password, utc_now, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _build_auth_response(db: Session, user: User, university: University) -> AuthResponse:
    provider_id: Optional[int] = None
    staff_status: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    if user.staff_profile:
        staff_status = user.staff_profile.verification_status.value
        department_id = user.staff_profile.department_id
        department_name = user.staff_profile.department_name
        if user.staff_profile.support_provider:
            provider_id = user.staff_profile.support_provider.id
            if not department_id:
                department_id = user.staff_profile.support_provider.primary_category_id

    token = create_access_token(
        {
            "sub": str(user.id),
            "role": user.role.value,
            "university_id": user.university_id,
        }
    )
    return AuthResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        university=UniversityPublicOut.model_validate(university),
        provider_id=provider_id,
        staff_verification_status=staff_status,
        department_id=department_id,
        department_name=department_name,
        permissions=get_role_permissions(user.role),
    )


@router.get("/universities", response_model=List[UniversityPublicOut])
def list_public_universities(db: Session = Depends(get_db)):
    return (
        db.query(University)
        .filter(University.is_active == True)
        .order_by(University.id.asc())
        .all()
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_student(
    payload: RegisterStudentRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    university: Optional[University] = None
    if payload.university_id:
        university = (
            db.query(University)
            .filter(University.id == payload.university_id, University.is_active == True)
            .first()
        )
    elif payload.university_code:
        university = (
            db.query(University)
            .filter(University.code == payload.university_code, University.is_active == True)
            .first()
        )
    else:
        university = (
            db.query(University)
            .filter(University.is_active == True)
            .order_by(University.id.asc())
            .first()
        )

    if not university:
        raise HTTPException(status_code=404, detail="Selected university was not found")

    email_norm = payload.email.strip().lower()
    existing = (
        db.query(User)
        .filter(User.university_id == university.id, User.email == email_norm)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists for this university",
        )

    user = User(
        university_id=university.id,
        email=email_norm,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=UserRole.STUDENT,
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.flush()

    profile = StudentProfile(
        user_id=user.id,
        university_id=university.id,
        student_identifier=payload.student_identifier,
        department=payload.department,
        year_of_study=payload.year_of_study,
        preferred_contact_mode=payload.preferred_contact_mode,
        data_retention_consent=True,
    )
    db.add(profile)
    record_audit_log(
        db,
        action="STUDENT_REGISTERED",
        resource_type="User",
        resource_id=str(user.id),
        university_id=university.id,
        actor_user_id=user.id,
        actor_role=UserRole.STUDENT.value,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return _build_auth_response(db, user, university)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    query = db.query(User).filter(User.email == email_norm)
    if payload.university_code:
        uni = db.query(University).filter(University.code == payload.university_code).first()
        if not uni:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        query = query.filter(User.university_id == uni.id)

    user = query.first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is deactivated. Contact your university administrator.",
        )

    university = db.query(University).filter(University.id == user.university_id).first()
    if not university or not university.is_active:
        raise HTTPException(status_code=403, detail="University account is inactive")

    user.last_login_at = utc_now()
    record_audit_log(
        db,
        action="USER_LOGIN",
        resource_type="User",
        resource_id=str(user.id),
        university_id=user.university_id,
        actor_user_id=user.id,
        actor_role=user.role.value,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return _build_auth_response(db, user, university)


@router.get("/me", response_model=AuthResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    university = db.query(University).filter(University.id == current_user.university_id).first()
    return _build_auth_response(db, current_user, university)


@router.post("/change-password", response_model=AuthResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the temporary or current password",
        )
    current_user.password_hash = hash_password(payload.new_password)
    current_user.must_change_password = False
    record_audit_log(
        db,
        action="USER_PASSWORD_CHANGED",
        resource_type="User",
        resource_id=str(current_user.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(current_user)
    university = db.query(University).filter(University.id == current_user.university_id).first()
    return _build_auth_response(db, current_user, university)


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record_audit_log(
        db,
        action="USER_LOGOUT",
        resource_type="User",
        resource_id=str(current_user.id),
        university_id=current_user.university_id,
        actor_user_id=current_user.id,
        actor_role=current_user.role.value,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {"message": "Logged out securely"}
