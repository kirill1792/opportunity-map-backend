from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.models.user import User

passwords = PasswordHash.recommended()
dummy_hash = passwords.hash("invalid-login-placeholder")


def issue_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user.id), "ver": user.token_version, "iat": now,
         "exp": now + timedelta(minutes=settings.access_token_minutes)},
        settings.jwt_secret.get_secret_value(), algorithm="HS256",
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"],
        options={"require": ["exp", "sub", "iat", "ver"]},
    )
