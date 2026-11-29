from datetime import timedelta

from app.core.config import get_settings
from app.core.security import decode_token, encode_token, password_hash, unauthorized
from app.database.base import utcnow
from app.modules.auth.auth_repository import AuthRepository
from app.modules.user.user_entity import User
from app.modules.user.user_repository import UserRepository

DUMMY_HASH = password_hash.hash("unused-password-for-timing")


class AuthService:
    def __init__(self, db):
        self.db = db
        self.repository = AuthRepository(db)

    def issue(self, user):
        settings = get_settings()
        access = encode_token(user.id, "access", timedelta(minutes=settings.access_token_minutes))
        refresh = encode_token(user.id, "refresh", timedelta(days=settings.refresh_token_days))
        self.repository.add(user.id, refresh, utcnow() + timedelta(days=settings.refresh_token_days))
        self.db.commit()
        return {
            "access_token": access,
            "refresh_token": refresh,
            "expires_in": settings.access_token_minutes * 60,
            "token_type": "bearer",
            "user": user,
        }

    def login(self, email, password):
        user = UserRepository(self.db).by_email(email.strip().lower())
        valid = password_hash.verify(password, user.password if user else DUMMY_HASH)
        if not user or not valid or user.status != "active" or user.is_deleted:
            raise unauthorized()
        return self.issue(user)

    def refresh(self, token):
        claims = decode_token(token, "refresh")
        user = self.db.get(User, int(claims["sub"]))
        if (
            not user
            or user.status != "active"
            or user.is_deleted
            or not self.repository.consume(token, user.id)
        ):
            self.db.rollback()
            raise unauthorized()
        return self.issue(user)

    def logout(self, token):
        claims = decode_token(token, "refresh")
        self.repository.consume(token, int(claims["sub"]))
        self.db.commit()
