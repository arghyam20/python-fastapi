from hashlib import sha256

from sqlalchemy import update

from app.database.base import utcnow
from app.modules.auth.auth_entity import RefreshToken


def token_digest(token):
    return sha256(token.encode()).hexdigest()


class AuthRepository:
    def __init__(self, db):
        self.db = db

    def add(self, user_id, token, expires_at):
        self.db.add(RefreshToken(user_id=user_id, token_hash=token_digest(token), expires_at=expires_at))

    def consume(self, token, user_id):
        # Conditional UPDATE makes a refresh token usable only once, including concurrent requests.
        result = self.db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.token_hash == token_digest(token),
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.is_deleted.is_(False),
                RefreshToken.expires_at > utcnow(),
            )
            .values(revoked_at=utcnow())
        )
        return result.rowcount == 1
