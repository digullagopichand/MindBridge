from datetime import datetime, timedelta, timezone
import secrets
import string
from typing import Optional
import bcrypt
import jwt
from app.config import get_settings


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_temporary_password(length: int = 14) -> str:
    """Generate a cryptographically random temporary password meeting complexity rules."""
    length = max(12, length)
    upper = string.ascii_uppercase
    lower = string.ascii_lowercase
    digits = string.digits
    symbols = "!@#$%^&*"
    all_chars = upper + lower + digits + symbols
    chars = (
        [secrets.choice(upper) for _ in range(2)]
        + [secrets.choice(lower) for _ in range(2)]
        + [secrets.choice(digits) for _ in range(2)]
        + [secrets.choice(symbols) for _ in range(2)]
        + [secrets.choice(all_chars) for _ in range(length - 8)]
    )
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    settings = get_settings()
    to_encode = data.copy()
    expire = utc_now() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "iat": utc_now()})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except jwt.PyJWTError:
        return None
