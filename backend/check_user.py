from app.database import SessionLocal
from app.models import User, StaffProfile

db = SessionLocal()

user = db.query(User).filter(
    User.email == "counsellor.demo@mindbridge.edu"
).first()

if user:
    print("Email:", user.email)
    print("Role:", repr(user.role))
    print("Role value:", user.role.value if hasattr(user.role, "value") else user.role)
    print("User ID:", user.id)

    staff = db.query(StaffProfile).filter(
        StaffProfile.user_id == user.id
    ).first()

    print("Staff profile exists:", staff is not None)
    print("Provider linked:", bool(staff and staff.support_provider))
else:
    print("User not found")

db.close()