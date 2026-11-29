from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi import HTTPException
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hash = PasswordHash.recommended()


def unauthorized():
    return HTTPException(401, "Invalid or expired credentials", headers={"WWW-Authenticate": "Bearer"})


def encode_token(user_id: int, kind: str, lifetime: timedelta, jti: str | None = None):
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "type": kind, "jti": jti or str(uuid4()), "iat": now, "exp": now + lifetime},
        get_settings().jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def decode_token(token: str, kind: str):
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            options={"require": ["sub", "type", "jti", "iat", "exp"]},
        )
        if claims["type"] != kind or not claims["sub"].isdigit():
            raise unauthorized()
        return claims
    except jwt.InvalidTokenError:
        raise unauthorized() from None
