from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.user.user_entity import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def by_email(self, email: str):
        return self.db.scalar(select(User).where(User.email == email.lower(), User.is_deleted.is_(False)))

    def add(self, **values):
        user = User(**values)
        self.db.add(user)
        self.db.flush()
        return user

    def get(self, user_id):
        return self.db.scalar(select(User).where(User.id == user_id, User.is_deleted.is_(False)))

    def list(self, offset, limit, role_id=None):
        query = select(User).where(User.is_deleted.is_(False)).order_by(User.id)
        if role_id is not None:
            query = query.where(User.role_id == role_id)
        return self.db.scalars(query.offset(offset).limit(limit)).all()
