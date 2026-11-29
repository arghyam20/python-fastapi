from sqlalchemy import select

from app.modules.role.role_entity import Role


class RoleRepository:
    def __init__(self, db):
        self.db = db

    def list(self, offset, limit):
        return self.db.scalars(
            select(Role).where(Role.is_deleted.is_(False)).order_by(Role.id).offset(offset).limit(limit)
        ).all()
